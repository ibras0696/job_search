"""Unit tests for the WS ConnectionManager (CONVENTIONS §5).

The manager is tested at the unit level with a fake socket - no live network.
Covers register/unregister, broadcast fan-out to one owner only, and pruning of
a socket that fails to send.
"""

from __future__ import annotations

import pytest

from src.modules.notifications.ws import ConnectionManager

pytestmark = pytest.mark.asyncio


class _FakeWebSocket:
    """Minimal stand-in: records JSON sent, can be told to fail on send."""

    def __init__(self, *, fail: bool = False) -> None:
        self.accepted = False
        self.fail = fail
        self.sent: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict) -> None:
        if self.fail:
            raise RuntimeError("socket closed")
        self.sent.append(payload)


async def test_register_broadcast_and_unregister():
    manager = ConnectionManager()
    ws1 = _FakeWebSocket()
    ws2 = _FakeWebSocket()

    await manager.connect("owner-1", ws1)  # type: ignore[arg-type]
    await manager.connect("owner-1", ws2)  # type: ignore[arg-type]
    assert ws1.accepted
    assert ws2.accepted
    assert manager.connection_count("owner-1") == 2

    await manager.send_to_owner("owner-1", {"event": "ping"})
    assert ws1.sent == [{"event": "ping"}]
    assert ws2.sent == [{"event": "ping"}]

    manager.disconnect("owner-1", ws1)  # type: ignore[arg-type]
    assert manager.connection_count("owner-1") == 1
    manager.disconnect("owner-1", ws2)  # type: ignore[arg-type]
    assert manager.connection_count("owner-1") == 0


async def test_broadcast_targets_only_one_owner():
    manager = ConnectionManager()
    mine = _FakeWebSocket()
    other = _FakeWebSocket()
    await manager.connect("owner-1", mine)  # type: ignore[arg-type]
    await manager.connect("owner-2", other)  # type: ignore[arg-type]

    await manager.send_to_owner("owner-1", {"event": "x"})
    assert mine.sent == [{"event": "x"}]
    assert other.sent == []


async def test_failed_socket_is_pruned():
    manager = ConnectionManager()
    good = _FakeWebSocket()
    bad = _FakeWebSocket(fail=True)
    await manager.connect("owner-1", good)  # type: ignore[arg-type]
    await manager.connect("owner-1", bad)  # type: ignore[arg-type]

    await manager.send_to_owner("owner-1", {"event": "x"})
    # Good socket received it; the failing one was dropped.
    assert good.sent == [{"event": "x"}]
    assert manager.connection_count("owner-1") == 1
