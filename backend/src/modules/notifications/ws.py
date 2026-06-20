"""WebSocket connection manager (TZ §13, CONVENTIONS §0 SRP).

Single responsibility: track live ``owner_id -> set[WebSocket]`` connections and
fan a JSON payload out to one owner's sockets. The service depends on the
``Broadcaster`` Protocol (DIP), so it can be swapped or faked in tests without a
live socket.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from fastapi import WebSocket

logger = logging.getLogger(__name__)


@runtime_checkable
class Broadcaster(Protocol):
    """Narrow push contract the service relies on (DIP)."""

    async def send_to_owner(self, owner_id: str, payload: dict) -> None: ...


class ConnectionManager:
    """Tracks live WebSocket connections per owner and broadcasts to them."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    async def connect(self, owner_id: str, ws: WebSocket) -> None:
        """Accept the socket and register it under the owner."""
        await ws.accept()
        self._connections.setdefault(owner_id, set()).add(ws)

    def disconnect(self, owner_id: str, ws: WebSocket) -> None:
        """Drop one socket; forget the owner once they have none left."""
        conns = self._connections.get(owner_id)
        if not conns:
            return
        conns.discard(ws)
        if not conns:
            self._connections.pop(owner_id, None)

    def connection_count(self, owner_id: str) -> int:
        """Number of live sockets for an owner (used in tests/diagnostics)."""
        return len(self._connections.get(owner_id, ()))

    async def send_to_owner(self, owner_id: str, payload: dict) -> None:
        """Push a JSON payload to every live socket of an owner.

        A failed socket is dropped rather than aborting the fan-out, so one dead
        connection never blocks delivery to the owner's other tabs.
        """
        dead: list[WebSocket] = []
        for ws in tuple(self._connections.get(owner_id, ())):
            try:
                await ws.send_json(payload)
            except Exception:
                logger.warning("ws.send_failed owner=%s", owner_id)
                dead.append(ws)
        for ws in dead:
            self.disconnect(owner_id, ws)


connection_manager = ConnectionManager()
