"""The per-owner run lock must serialise concurrent send runs (CONVENTIONS §5).

Uses the real Redis from the test stack (the lock is a Redis SET NX). Kept as one
test so all Redis calls share a single event loop - the module-level async client
is loop-bound, so splitting would flake across pytest-asyncio's per-test loops.
"""

from __future__ import annotations

import uuid

import pytest

from src.modules.autopilot.lock import owner_run_lock

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def _fresh_redis_client():
    """The module-level async Redis client is event-loop-bound; reset it so it is
    (re)created on THIS test's loop instead of a prior test's closed loop."""
    import src.infrastructure.redis_client as rc

    rc._client = None
    yield
    rc._client = None


async def test_lock_serialises_per_owner_and_releases():
    owner = uuid.uuid4()
    other = uuid.uuid4()

    async with owner_run_lock(owner) as first:
        assert first is True  # first caller may run
        async with owner_run_lock(owner) as second:
            assert second is False  # a concurrent run for the same owner is blocked
        async with owner_run_lock(other) as different_owner:
            assert different_owner is True  # a different owner is not blocked

    # Released on exit -> a later run for the same owner acquires it cleanly.
    async with owner_run_lock(owner) as again:
        assert again is True
