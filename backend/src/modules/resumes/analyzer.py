"""Resume analysis adapter - the LLM boundary (TZ §5.5, §24, CONVENTIONS §4).

The only place the resumes module touches the AI layer. It builds a provider-
agnostic ``Prompt``, resolves the model via ``AiTask.RESUME_ANALYZE`` routing,
and calls the provider through the registry abstraction - never an SDK directly.

Tests mock at this boundary (patch ``analyze_resume``) so they never hit the
network, exactly as CONVENTIONS §5 requires.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — опытный технический рекрутер. Проанализируй резюме кандидата и верни "
    "компактный JSON-объект с ключами: "
    "summary (строка — краткая оценка кандидата), "
    "strengths (массив строк — сильные стороны), "
    "gaps (массив строк — что стоит улучшить или добавить), "
    "ats_score (целое число 0-100). "
    "Все текстовые значения пиши на русском языке. "
    "Отвечай только JSON без markdown-обёртки."
)


@dataclass(slots=True)
class ResumeAnalysis:
    """Structured result of a resume analysis (TZ §5.5)."""

    fields: dict
    model: str


async def analyze_resume(
    *,
    content: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
) -> ResumeAnalysis:
    """Run an LLM analysis of resume ``content`` via the provider registry.

    Goes through ``LLMProvider.complete`` (DIP). The concrete model is resolved
    from ``AiTask.RESUME_ANALYZE`` so heavy analysis lands on a strong model,
    unless the credential pins an explicit ``model``.
    """
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.RESUME_ANALYZE, override=model)
    prompt = Prompt(system=_SYSTEM, messages=[{"role": "user", "content": content}])
    opts = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=model, **opts)
    return ResumeAnalysis(fields=_parse_fields(result.text), model=result.model)


def _parse_fields(text: str) -> dict:
    """Best-effort parse of the model's JSON reply into structured fields."""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {"summary": text}
    if not isinstance(parsed, dict):
        return {"summary": text}
    return parsed
