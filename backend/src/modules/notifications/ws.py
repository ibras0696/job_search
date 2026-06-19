"""WebSocket connection manager (TZ §13).

Maps ``user_id -> set[WebSocket]`` and pushes real-time events alongside the
in-app feed. Endpoint mounted at ``/api/v1/ws/`` in routes.py. Event payloads
are wired in Sprint 2.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import WebSocket


class ConnectionManager:
    """Tracks live WebSocket connections per user."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    async def connect(self, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.setdefault(user_id, set()).add(ws)

    def disconnect(self, user_id: str, ws: WebSocket) -> None:
        conns = self._connections.get(user_id)
        if conns:
            conns.discard(ws)
            if not conns:
                self._connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, payload: dict) -> None:
        """Push a JSON payload to every live connection of a user."""
        for ws in self._connections.get(user_id, set()):
            await ws.send_json(payload)


connection_manager = ConnectionManager()
