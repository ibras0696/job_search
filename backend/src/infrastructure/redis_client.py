"""Async Redis client accessor (cache, rate-limit counters, pub/sub)."""

from __future__ import annotations

from redis.asyncio import Redis, from_url

from src.config import settings

_client: Redis | None = None


def get_redis() -> Redis:
    """Return the lazily-initialised process-wide Redis client."""
    global _client
    if _client is None:
        _client = from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
    return _client
