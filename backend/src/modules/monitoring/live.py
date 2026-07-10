"""Realtime monitoring feed over Redis pub/sub.

Small, owner-scoped events for "what is the agent doing right now". This is
best-effort observability: failures are logged and never break the real work.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from src.infrastructure.redis_client import get_redis

logger = logging.getLogger(__name__)

_RECENT_LIMIT = 80


def _channel(owner_id: uuid.UUID | str) -> str:
    return f"monitoring:live:{owner_id}"


def _recent_key(owner_id: uuid.UUID | str) -> str:
    return f"monitoring:live:recent:{owner_id}"


async def emit_live_event(
    owner_id: uuid.UUID,
    *,
    kind: str,
    stage: str,
    message: str,
    level: str = "info",
    meta: dict[str, Any] | None = None,
) -> None:
    """Publish and retain one compact live monitoring event."""
    event = {
        "id": str(uuid.uuid4()),
        "ts": datetime.now(UTC).isoformat(),
        "kind": kind,
        "stage": stage,
        "level": level,
        "message": message,
        "meta": meta or {},
    }
    payload = json.dumps(event, ensure_ascii=False, default=str)
    try:
        redis = get_redis()
        key = _recent_key(owner_id)
        await redis.lpush(key, payload)
        await redis.ltrim(key, 0, _RECENT_LIMIT - 1)
        await redis.expire(key, 60 * 60 * 12)
        await redis.publish(_channel(owner_id), payload)
    except Exception:
        logger.warning("failed to emit live monitoring event owner=%s", owner_id, exc_info=True)


async def recent_live_events(owner_id: uuid.UUID, *, limit: int = 50) -> list[dict[str, Any]]:
    """Return recent retained live events, oldest first for UI rendering."""
    try:
        rows = await get_redis().lrange(_recent_key(owner_id), 0, max(limit - 1, 0))
    except Exception:
        logger.warning("failed to read live monitoring events owner=%s", owner_id, exc_info=True)
        return []
    events: list[dict[str, Any]] = []
    for row in reversed(rows):
        try:
            parsed = json.loads(row)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)
    return events


def live_channel(owner_id: uuid.UUID) -> str:
    return _channel(owner_id)
