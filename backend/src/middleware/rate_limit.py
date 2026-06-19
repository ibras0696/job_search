"""Rate-limit middleware — pure ASGI, prod only (TZ §10).

Sprint-0 scaffold: a fixed-window in-memory limiter per client IP. Sprint 3
swaps the backend for Redis so it works across replicas. Skipped in dev.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Receive, Scope, Send


class RateLimitMiddleware:
    """Naive fixed-window limiter; replaced by a Redis-backed one in Sprint 3."""

    def __init__(self, app: ASGIApp, *, limit: int = 120, window_s: int = 60) -> None:
        self.app = app
        self.limit = limit
        self.window_s = window_s
        self._hits: dict[str, tuple[int, float]] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or self._allow(self._client_ip(scope)):
            await self.app(scope, receive, send)
            return
        await self._reject(send)

    def _client_ip(self, scope: Scope) -> str:
        client = scope.get("client")
        return client[0] if client else "unknown"

    def _allow(self, ip: str) -> bool:
        now = time.monotonic()
        count, start = self._hits.get(ip, (0, now))
        if now - start > self.window_s:
            count, start = 0, now
        count += 1
        self._hits[ip] = (count, start)
        return count <= self.limit

    @staticmethod
    async def _reject(send: Send) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": 429,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": b'{"ok":false,"data":null,"error":{"code":"rate_limited",'
                b'"message":"Too many requests"},"meta":null}',
            }
        )
