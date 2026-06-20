"""Repository for the `interview` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.modules.interview.models import InterviewSession

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class InterviewRepository:
    """All DB access for interview sessions (owner-scoped)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(self, owner_id: uuid.UUID) -> Sequence[InterviewSession]:
        result = await self.session.execute(
            select(InterviewSession)
            .where(
                InterviewSession.owner_id == owner_id,
                InterviewSession.is_deleted.is_(False),
            )
            .order_by(InterviewSession.created_at.desc())
        )
        return result.scalars().all()

    async def get_owned(
        self, session_id: uuid.UUID, owner_id: uuid.UUID
    ) -> InterviewSession | None:
        result = await self.session.execute(
            select(InterviewSession).where(
                InterviewSession.id == session_id,
                InterviewSession.owner_id == owner_id,
                InterviewSession.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, session: InterviewSession) -> InterviewSession:
        self.session.add(session)
        await self.session.flush()
        return session
