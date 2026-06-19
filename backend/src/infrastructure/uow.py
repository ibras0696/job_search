"""UnitOfWork — one business operation, one commit/rollback (CONVENTIONS §1).

Lazy-imports ``async_session_factory`` so tests can patch the factory before the
first session is created.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from types import TracebackType

    from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork:
    """Async context manager wrapping a single transactional session."""

    session: AsyncSession

    def __init__(self) -> None:
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> UnitOfWork:
        # Lazy import keeps the factory patchable in tests.
        from src.infrastructure.database import async_session_factory

        self._session = async_session_factory()
        self.session = self._session
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        assert self._session is not None
        try:
            if exc_type is not None:
                await self._session.rollback()
            else:
                await self._session.commit()
        finally:
            await self._session.close()

    async def commit(self) -> None:
        assert self._session is not None
        await self._session.commit()

    async def rollback(self) -> None:
        assert self._session is not None
        await self._session.rollback()
