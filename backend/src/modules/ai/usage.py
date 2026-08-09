"""Record AI usage for superadmin analytics (per user / task / volume).

A small context manager wraps each LLM call site: it times the call, captures
input/output size and the resolved model, and writes one ``AiUsageEvent`` on both
success and failure. Logging runs in its own UnitOfWork so analytics never rolls
back (or blocks) the business transaction around it.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from time import perf_counter
from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.ai.limits import AiLimitService
from src.modules.ai.models import AiUsageEvent
from src.modules.monitoring.live import emit_live_event

if TYPE_CHECKING:
    import uuid
    from collections.abc import AsyncIterator

# Request-kind labels (the "вид запроса" axis of the analytics).
TASK_COVER_LETTER = "cover_letter"
TASK_RESUME_ANALYZE = "resume_analyze"
TASK_RESUME_STRUCTURE = "resume_structure"
TASK_RESUME_TAILOR = "resume_tailor"
TASK_CHAT = "chat"
TASK_AUTOPILOT_COVER = "autopilot_cover"
TASK_VACANCY_SCREENING = "vacancy_screening"
TASK_INTERVIEW = "interview"


async def _persist(event: AiUsageEvent) -> None:
    async with UnitOfWork() as uow:
        uow.session.add(event)


@asynccontextmanager
async def track_ai_usage(
    *,
    user_id: uuid.UUID | None,
    task: str,
    provider: str,
    model: str,
    input_chars: int,
    used_platform_key: bool,
) -> AsyncIterator[dict]:
    """Time and record one AI call. Mutate the yielded box to refine fields.

    The caller sets ``output_chars`` / ``model`` / ``tokens_*`` on the yielded
    dict after the call returns; an exception is recorded as a failed event and
    re-raised.
    """
    start = perf_counter()
    if user_id is not None:
        await emit_live_event(
            user_id,
            kind="ai",
            stage="llm_started",
            message=f"ИИ-запрос: {task}",
            meta={
                "task": task,
                "provider": provider,
                "model": model,
                "input_chars": input_chars,
                "used_platform_key": used_platform_key,
            },
        )
    try:
        await AiLimitService().ensure_allowed(
            user_id=user_id,
            input_chars=input_chars,
            used_platform_key=used_platform_key,
        )
    except Exception as exc:
        if user_id is not None:
            await emit_live_event(
                user_id,
                kind="ai",
                stage="llm_blocked",
                message=f"ИИ-запрос заблокирован: {task} — {getattr(exc, 'code', 'error')}",
                level="error",
                meta={
                    "task": task,
                    "provider": provider,
                    "model": model,
                    "error_code": getattr(exc, "code", "error"),
                    "input_chars": input_chars,
                    "used_platform_key": used_platform_key,
                },
            )
        raise
    box: dict = {
        "output_chars": 0,
        "model": model,
        "tokens_in": None,
        "tokens_out": None,
    }
    try:
        yield box
    except Exception as exc:
        latency_ms = int((perf_counter() - start) * 1000)
        await _persist(
            AiUsageEvent(
                user_id=user_id,
                task=task,
                provider=provider,
                model=box["model"] or provider,
                tokens_in=box["tokens_in"],
                tokens_out=box["tokens_out"],
                input_chars=input_chars,
                output_chars=box["output_chars"],
                latency_ms=latency_ms,
                ok=False,
                error_code=getattr(exc, "code", "error"),
                used_platform_key=used_platform_key,
            )
        )
        if user_id is not None:
            await emit_live_event(
                user_id,
                kind="ai",
                stage="llm_failed",
                message=f"ИИ-ошибка: {task} — {getattr(exc, 'code', 'error')}",
                level="error",
                meta={
                    "task": task,
                    "provider": provider,
                    "model": box["model"] or provider,
                    "latency_ms": latency_ms,
                    "error_code": getattr(exc, "code", "error"),
                },
            )
        raise
    else:
        latency_ms = int((perf_counter() - start) * 1000)
        await _persist(
            AiUsageEvent(
                user_id=user_id,
                task=task,
                provider=provider,
                model=box["model"] or provider,
                tokens_in=box["tokens_in"],
                tokens_out=box["tokens_out"],
                input_chars=input_chars,
                output_chars=box["output_chars"],
                latency_ms=latency_ms,
                ok=True,
                error_code=None,
                used_platform_key=used_platform_key,
            )
        )
        if user_id is not None:
            await emit_live_event(
                user_id,
                kind="ai",
                stage="llm_done",
                message=f"ИИ завершил: {task}",
                meta={
                    "task": task,
                    "provider": provider,
                    "model": box["model"] or provider,
                    "latency_ms": latency_ms,
                    "input_chars": input_chars,
                    "output_chars": box["output_chars"],
                },
            )
