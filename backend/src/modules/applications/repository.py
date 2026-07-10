"""Repository for the `applications` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.modules.applications.models import Application

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.modules.applications.domain.stages import FunnelStage


class ApplicationsRepository:
    """All DB access for applications (owner-scoped)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(
        self, owner_id: uuid.UUID, *, stage: FunnelStage | None = None
    ) -> Sequence[Application]:
        stmt = select(Application).where(
            Application.owner_id == owner_id, Application.is_deleted.is_(False)
        )
        if stage is not None:
            stmt = stmt.where(Application.stage == stage)
        stmt = stmt.order_by(Application.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_owned(self, app_id: uuid.UUID, owner_id: uuid.UUID) -> Application | None:
        result = await self.session.execute(
            select(Application).where(
                Application.id == app_id,
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, application: Application) -> Application:
        self.session.add(application)
        await self.session.flush()
        return application

    async def list_syncable(
        self, owner_id: uuid.UUID, source: str, stages: Sequence[FunnelStage]
    ) -> Sequence[Application]:
        """Owner's applications on ``source`` whose stage may still advance.

        Used by status sync: only non-terminal stages (sent/viewed/replied) are
        worth re-reading from the platform - drafts were never sent and terminal
        stages (invited/rejected/failed) no longer move.
        """
        result = await self.session.execute(
            select(Application).where(
                Application.owner_id == owner_id,
                Application.source == source,
                Application.is_deleted.is_(False),
                Application.stage.in_(list(stages)),
            )
        )
        return result.scalars().all()

    async def count_by_stage(self, owner_id: uuid.UUID) -> dict[str, int]:
        """Count the owner's applications grouped by funnel stage (TZ §9.2)."""
        result = await self.session.execute(
            select(Application.stage, func.count())
            .where(Application.owner_id == owner_id, Application.is_deleted.is_(False))
            .group_by(Application.stage)
        )
        return {stage.value: count for stage, count in result.all()}
