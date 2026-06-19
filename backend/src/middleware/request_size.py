"""Request body size limit — pure ASGI (TZ §10).

Rejects oversized bodies early (Content-Length check) to protect the API. Pure
ASGI so it never buffers/corrupts the request body.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Receive, Scope, Send

_DEFAULT_MAX = 10 * 1024 * 1024  # 10 MiB


class RequestSizeLimitMiddleware:
    """Reject requests whose Content-Length exceeds ``max_bytes``."""

    def __init__(self, app: ASGIApp, max_bytes: int = _DEFAULT_MAX) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            raw_len = headers.get(b"content-length")
            if raw_len is not None and raw_len.isdigit() and int(raw_len) > self.max_bytes:
                await self._reject(send)
                return
        await self.app(scope, receive, send)

    @staticmethod
    async def _reject(send: Send) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": b'{"ok":false,"data":null,"error":{"code":"payload_too_large",'
                b'"message":"Request body too large"},"meta":null}',
            }
        )
