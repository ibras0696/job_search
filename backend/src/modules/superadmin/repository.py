"""Repository for the `superadmin` module - SQLAlchemy queries only (CONVENTIONS §1).

Admin reads span all users (no owner scoping) plus a thin aggregation across the
existing ``User`` and ``Application`` tables for the platform overview. No models
of its own; it reads/acts on tables owned by auth and applications.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.modules.applications.models import Application
from src.modules.auth.models import User, UserStatus

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class SuperadminRepository:
    """Cross-user DB access for moderation + platform overview (TZ §11)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def list_users(
        self, *, status: UserStatus | None, limit: int, offset: int
    ) -> Sequence[User]:
        """Page over all users, optionally filtered by status (TZ §11.3)."""
        stmt = select(User).where(User.is_deleted.is_(False))
        if status is not None:
            stmt = stmt.where(User.status == status)
        stmt = stmt.order_by(User.created_at.desc()).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_users(self, *, status: UserStatus | None) -> int:
        """Count all users, optionally filtered by status (TZ §11.3)."""
        stmt = select(func.count()).select_from(User).where(User.is_deleted.is_(False))
        if status is not None:
            stmt = stmt.where(User.status == status)
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_users_by_status(self) -> dict[str, int]:
        """Count active (non-deleted) users grouped by status (TZ §12.4)."""
        result = await self.session.execute(
            select(User.status, func.count())
            .where(User.is_deleted.is_(False))
            .group_by(User.status)
        )
        return {status.value: count for status, count in result.all()}

    async def count_applications(self) -> int:
        """Count all non-deleted applications across the platform (TZ §12.4)."""
        result = await self.session.execute(
            select(func.count())
            .select_from(Application)
            .where(Application.is_deleted.is_(False))
        )
        return int(result.scalar_one())
