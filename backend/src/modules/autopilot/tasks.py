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
from src.infrastructure.async_runner import run_async
from src.infrastructure.celery_app import celery_app
from src.modules.autopilot.lock import scan_run_lock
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


async def _sleep_jitter(bounds: tuple[float, float]) -> None:
    await asyncio.sleep(random.uniform(*bounds))


@celery_app.task(name="autopilot.scan")
def scan_autopilot() -> dict[str, int]:
    """Beat entry point. Returns a small summary stored in the result backend."""
    return run_async(_scan_once())


async def _scan_once() -> dict[str, int]:
    async with scan_run_lock() as acquired:
        if not acquired:
            logger.info("autopilot scan skipped: previous scan is still running")
            return {"owners": 0, "sent": 0, "skipped": 0, "failed": 0}
        return await _scan()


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

    # Campaign tasks: advance every owner with active tasks (each applies with its
    # per-platform resume until its target is reached, independent of the
    # continuous autopilot above).
    task_owner_ids = await service.list_active_task_owners()
    task_sent = 0
    for index, owner_id in enumerate(task_owner_ids):
        if index > 0:
            await _sleep_jitter(OWNER_JITTER)
        try:
            task_sent += await service.run_tasks(owner_id, pacer=_apply_pacer)
        except Exception:  # one owner's failure must not abort the batch
            failed += 1
            logger.exception("autopilot task scan failed for owner %s", owner_id)
    sent += task_sent

    summary = {"owners": len(owner_ids), "sent": sent, "skipped": skipped, "failed": failed}
    logger.info("autopilot scan complete: %s", summary)
    return summary
