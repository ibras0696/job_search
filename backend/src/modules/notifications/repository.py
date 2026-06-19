"""Repository for the `notifications` module — SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class NotificationsRepository:
    """Placeholder repository. Holds the session and the module's DB queries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
