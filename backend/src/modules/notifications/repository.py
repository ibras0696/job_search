"""Repository for the `notifications` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select, update

from src.modules.notifications.models import Notification

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class NotificationsRepository:
    """All DB access for notifications (owner-scoped)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, notification: Notification) -> Notification:
        self.session.add(notification)
        await self.session.flush()
        return notification

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[Notification]:
        stmt = select(Notification).where(
            Notification.owner_id == owner_id, Notification.is_deleted.is_(False)
        )
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_owned(
        self, notification_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Notification | None:
        result = await self.session.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.owner_id == owner_id,
                Notification.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def mark_all_read(self, owner_id: uuid.UUID) -> int:
        """Mark every unread notification of the owner read; return rows touched."""
        result = await self.session.execute(
            update(Notification)
            .where(
                Notification.owner_id == owner_id,
                Notification.is_deleted.is_(False),
                Notification.is_read.is_(False),
            )
            .values(is_read=True)
        )
        return result.rowcount or 0

    async def unread_count(self, owner_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.owner_id == owner_id,
                Notification.is_deleted.is_(False),
                Notification.is_read.is_(False),
            )
        )
        return int(result.scalar_one())
