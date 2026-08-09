from __future__ import annotations

import asyncio

from src.infrastructure.async_runner import run_async


async def _loop_identity() -> int:
    return id(asyncio.get_running_loop())


def test_run_async_reuses_one_process_loop() -> None:
    assert run_async(_loop_identity()) == run_async(_loop_identity())
