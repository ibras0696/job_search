"""Process-local asyncio runner shared by synchronous Celery tasks.

asyncpg connections are bound to the event loop that created them.  Every task
in one Celery child must therefore use the same loop when sharing SQLAlchemy's
connection pool.
"""

from __future__ import annotations

import asyncio
import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Coroutine

_loop: asyncio.AbstractEventLoop | None = None
_loop_pid: int | None = None


def _process_loop() -> asyncio.AbstractEventLoop:
    """Return one event loop per Celery child process."""
    global _loop, _loop_pid

    pid = os.getpid()
    if _loop is None or _loop.is_closed() or _loop_pid != pid:
        _loop = asyncio.new_event_loop()
        _loop_pid = pid
    return _loop


def run_async[T](coro: Coroutine[object, object, T]) -> T:
    """Run an async task on the process-local shared event loop."""
    return _process_loop().run_until_complete(coro)
