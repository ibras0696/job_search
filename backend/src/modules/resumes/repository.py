"""Repository for the `resumes` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select, update

from src.modules.resumes.models import Resume

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class ResumesRepository:
    """All DB access for resumes (owner-scoped)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(self, owner_id: uuid.UUID) -> Sequence[Resume]:
        result = await self.session.execute(
            select(Resume)
            .where(Resume.owner_id == owner_id, Resume.is_deleted.is_(False))
            .order_by(Resume.created_at.desc())
        )
        return result.scalars().all()

    async def get_owned(self, resume_id: uuid.UUID, owner_id: uuid.UUID) -> Resume | None:
        result = await self.session.execute(
            select(Resume).where(
                Resume.id == resume_id,
                Resume.owner_id == owner_id,
                Resume.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, resume: Resume) -> Resume:
        self.session.add(resume)
        await self.session.flush()
        return resume

    async def clear_default(
        self, owner_id: uuid.UUID, *, exclude_id: uuid.UUID | None = None
    ) -> None:
        """Unset ``is_default`` for the owner's resumes (one default per owner)."""
        stmt = (
            update(Resume)
            .where(
                Resume.owner_id == owner_id,
                Resume.is_deleted.is_(False),
                Resume.is_default.is_(True),
            )
            .values(is_default=False)
        )
        if exclude_id is not None:
            stmt = stmt.where(Resume.id != exclude_id)
        await self.session.execute(stmt)
