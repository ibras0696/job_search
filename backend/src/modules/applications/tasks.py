"""Scheduled status sync - the Celery side of "did the employer respond?".

Beat fires ``applications.sync_statuses`` on an interval. For every owner who has
an hh.ru web session connected it reads their negotiation state back and advances
matching funnel stages (viewed / replied / invited / rejected), so the funnel
stops freezing at "sent". Reads only - it never sends anything - but still paces
between owners so a worker doesn't burst hh.ru's chat API.
"""

from __future__ import annotations

import asyncio
import logging
import random

from src.infrastructure.celery_app import celery_app
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.services.status_sync_service import StatusSyncService
from src.modules.credentials.repository import CredentialsRepository

logger = logging.getLogger(__name__)

_SOURCE = "hh_web"
OWNER_JITTER: tuple[float, float] = (2.0, 6.0)  # between owners in one sweep

# One event loop per worker process (asyncpg connections are loop-bound); reuse
# it across invocations instead of asyncio.run() each time, matching autopilot.
_loop = asyncio.new_event_loop()


def _run_async(coro):
    return _loop.run_until_complete(coro)


@celery_app.task(name="applications.sync_statuses")
def sync_statuses() -> dict[str, int]:
    """Beat entry point. Returns a small summary stored in the result backend."""
    return _run_async(_sync())


async def _sync(service: StatusSyncService | None = None) -> dict[str, int]:
    service = service or StatusSyncService()
    async with UnitOfWork() as uow:
        owner_ids = list(
            await CredentialsRepository(uow.session).list_owner_ids_with_source(_SOURCE)
        )

    owners = updated = 0
    for index, owner_id in enumerate(owner_ids):
        if index > 0:
            await asyncio.sleep(random.uniform(*OWNER_JITTER))
        try:
            result = await service.sync_owner(owner_id, trigger="beat")
        except Exception:  # one owner's failure must not abort the whole sweep
            logger.exception("status sync failed for owner %s", owner_id)
            continue
        owners += 1
        updated += result.updated
        if result.updated:
            logger.info("status sync owner=%s updated=%d", owner_id, result.updated)

    summary = {"owners": owners, "updated": updated}
    logger.info("status sync sweep complete: %s", summary)
    return summary
