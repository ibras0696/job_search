"""Scheduled autopilot scan - the Celery side of auto-apply.

Beat fires ``autopilot.scan`` on an interval. For every owner with autopilot
enabled it runs the same send pipeline the manual endpoint uses
(search -> filter/limit -> ``ApplyService.apply(auto_apply=True)`` -> log), with
anti-ban pacing layered on top: a random jitter between two sends for one owner
and a shorter pause between owners. The daily limit and duplicate guard already
live in ``AutopilotService.run``, so this module only adds scheduling + pacing.
"""

from __future__ import annotations

import asyncio
import logging
import random
from collections import Counter

from src.config import settings
from src.infrastructure.celery_app import celery_app
from src.modules.autopilot.schemas import AutopilotRunRequest, RunMode
from src.modules.autopilot.service import AutopilotService

logger = logging.getLogger(__name__)

# Anti-ban pacing (seconds). Conservative so a worker never bursts a source API.
# The send jitter is config-driven (settings / .env); the small between-owners
# pause stays a constant (implementation detail, not an operator knob).
APPLY_JITTER: tuple[float, float] = (
    settings.autopilot_apply_jitter_min,  # мин. пауза между двумя отправками, сек
    settings.autopilot_apply_jitter_max,  # макс. пауза между двумя отправками, сек
)
OWNER_JITTER: tuple[float, float] = (2.0, 6.0)  # between owners in one scan

# One event loop per worker process: asyncpg connections are loop-bound, so we
# reuse a single loop across invocations instead of asyncio.run() each time
# (which would bind the pooled engine to a fresh loop and then fail).
_loop = asyncio.new_event_loop()


def _run_async(coro):
    return _loop.run_until_complete(coro)


async def _sleep_jitter(bounds: tuple[float, float]) -> None:
    await asyncio.sleep(random.uniform(*bounds))


@celery_app.task(name="autopilot.scan")
def scan_autopilot() -> dict[str, int]:
    """Beat entry point. Returns a small summary stored in the result backend."""
    return _run_async(_scan())


async def _scan(service: AutopilotService | None = None) -> dict[str, int]:
    """Run the send pipeline for every enabled owner with anti-ban pacing."""
    service = service or AutopilotService()
    owner_ids = await service.list_enabled_owners()
    sent = skipped = failed = 0

    async def _apply_pacer() -> None:
        await _sleep_jitter(APPLY_JITTER)

    for index, owner_id in enumerate(owner_ids):
        if index > 0:
            await _sleep_jitter(OWNER_JITTER)
        try:
            result = await service.run(
                owner_id,
                AutopilotRunRequest(mode=RunMode.SEND, limit=None),
                pacer=_apply_pacer,
                trigger="beat",
            )
        except Exception:  # one owner's failure must not abort the whole batch
            failed += 1
            logger.exception("autopilot scan failed for owner %s", owner_id)
            continue
        owner_sent = sum(1 for row in result.applications if row.action == "sent")
        sent += owner_sent
        skipped += len(result.skipped)
        # Log WHY vacancies were skipped (not just how many): "not_relevant" means
        # the AI screener judged it off-profile, "duplicate" already applied, etc.
        # Without this breakdown a low send count looks like a broken clicker.
        reasons = Counter(row.reason for row in result.skipped)
        logger.info(
            "autopilot owner=%s sent=%d skipped=%d reasons=%s",
            owner_id,
            owner_sent,
            len(result.skipped),
            dict(reasons),
        )

    summary = {"owners": len(owner_ids), "sent": sent, "skipped": skipped, "failed": failed}
    logger.info("autopilot scan complete: %s", summary)
    return summary
