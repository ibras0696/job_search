"""Per-owner autopilot run lock (Redis) - serialises send runs for one owner.

A manual ``POST /autopilot/run`` (API process) and the scheduled ``autopilot.scan``
(worker process) can fire for the same owner at the same time. Each reads its own
``sent_today`` + already-applied snapshot at the start, so without a lock BOTH
send up to the daily limit - doubling applications and blowing past the cap. This
lock lets only one send run per owner proceed at a time; the other skips.

Best-effort: if Redis is unavailable the lock "opens" (yields True) rather than
blocking real sends - availability of the clicker beats the (rare) race.
"""

from __future__ import annotations

import contextlib
import logging
from typing import TYPE_CHECKING

from src.infrastructure.redis_client import get_redis

if TYPE_CHECKING:
    import uuid
    from collections.abc import AsyncIterator

logger = logging.getLogger(__name__)

# TTL longer than the slowest observed scan, so a crashed worker's lock still
# auto-expires instead of wedging an owner forever.
_LOCK_TTL_SECONDS = 20 * 60
_SCAN_LOCK_KEY = "autopilot:scan"


def _key(owner_id: uuid.UUID) -> str:
    return f"autopilot:run:{owner_id}"


@contextlib.asynccontextmanager
async def owner_run_lock(owner_id: uuid.UUID) -> AsyncIterator[bool]:
    """Acquire the owner's run lock.

    Yields ``True`` when the caller holds the lock (safe to run) and ``False``
    when another run already holds it (caller should skip). Releases on exit only
    if this call acquired it.
    """
    try:
        redis = get_redis()
        acquired = bool(await redis.set(_key(owner_id), "1", nx=True, ex=_LOCK_TTL_SECONDS))
    except Exception:
        logger.warning("autopilot run lock unavailable for owner %s - running unlocked", owner_id)
        yield True
        return
    try:
        yield acquired
    finally:
        if acquired:
            with contextlib.suppress(Exception):
                await redis.delete(_key(owner_id))


@contextlib.asynccontextmanager
async def scan_run_lock() -> AsyncIterator[bool]:
    """Allow only one scheduled full-corpus autopilot scan at a time."""
    try:
        redis = get_redis()
        acquired = bool(
            await redis.set(_SCAN_LOCK_KEY, "1", nx=True, ex=_LOCK_TTL_SECONDS)
        )
    except Exception:
        logger.warning("autopilot scan lock unavailable - running unlocked")
        yield True
        return
    try:
        yield acquired
    finally:
        if acquired:
            with contextlib.suppress(Exception):
                await redis.delete(_SCAN_LOCK_KEY)
