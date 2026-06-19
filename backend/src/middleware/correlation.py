"""Correlation-ID middleware — pure ASGI (TZ §10, §19).

Pure ASGI (not BaseHTTPMiddleware) so it never touches the request body. Assigns
a correlation id per request and echoes it in the response header for tracing.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

_HEADER = b"x-correlation-id"


class CorrelationIdMiddleware:
    """Attach an ``X-Correlation-Id`` to every request/response."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        cid = headers.get(_HEADER, str(uuid.uuid4()).encode()).decode("latin-1")
        scope.setdefault("state", {})
        scope["state"]["correlation_id"] = cid

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                message["headers"].append((_HEADER, cid.encode("latin-1")))
            await send(message)

        await self.app(scope, receive, send_with_header)
