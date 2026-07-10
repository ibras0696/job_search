"""Repository for the `analytics` module - SQLAlchemy queries only (CONVENTIONS §1).

Analytics reads (does not own) the applications data. The cross-module read is a
thin, owner-scoped query against the ``application`` table kept *here* in the
repository layer - never SQL in the service (CONVENTIONS §8). The applications
module owns writes; analytics only aggregates.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession

# Non-terminal stages: applications still "in flight" (TZ §9.2).
_ACTIVE_STAGES = (
    FunnelStage.DRAFT,
    FunnelStage.SENT,
    FunnelStage.VIEWED,
    FunnelStage.REPLIED,
)

# Stages where the owner submitted (not draft/failed) counted as "sent".
_SENT_STAGES = (
    FunnelStage.SENT,
    FunnelStage.VIEWED,
    FunnelStage.REPLIED,
    FunnelStage.INVITED,
    FunnelStage.REJECTED,
)

# Stages where the employer replied positively.
_REPLIED_STAGES = (
    FunnelStage.REPLIED,
    FunnelStage.INVITED,
)


class AnalyticsRepository:
    """Owner-scoped aggregation reads over the applications tables."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def count_applications_by_stage(self, owner_id: uuid.UUID) -> dict[str, int]:
        """Count the owner's applications grouped by funnel stage (TZ §12.3)."""
        result = await self.session.execute(
            select(Application.stage, func.count())
            .where(Application.owner_id == owner_id, Application.is_deleted.is_(False))
            .group_by(Application.stage)
        )
        return {stage.value: count for stage, count in result.all()}

    async def counts_in_window(
        self, owner_id: uuid.UUID, *, start: datetime, end: datetime
    ) -> tuple[int, int]:
        """``(sent, responses)`` for applications created in ``[start, end)``.

        Time-bounds on ``created_at`` (the only timestamp we have per row), so it
        measures activity that *started* in the window - the momentum the KPI
        trend arrows compare period-over-period.
        """
        sent_count = func.count(Application.id).filter(Application.stage.in_(_SENT_STAGES))
        replied_count = func.count(Application.id).filter(Application.stage.in_(_REPLIED_STAGES))
        result = await self.session.execute(
            select(sent_count, replied_count).where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
                Application.created_at >= start,
                Application.created_at < end,
            )
        )
        row = result.one()
        return int(row[0] or 0), int(row[1] or 0)

    async def count_active_resumes(self, owner_id: uuid.UUID) -> int:
        """Distinct resumes with at least one in-flight application (TZ §12.3).

        Used as the "active searches" KPI: a resume the user is actively applying
        with represents an ongoing job search effort.
        """
        result = await self.session.execute(
            select(func.count(func.distinct(Application.resume_id))).where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
                Application.stage.in_(_ACTIVE_STAGES),
            )
        )
        return int(result.scalar_one() or 0)

    async def by_platform(
        self, owner_id: uuid.UUID
    ) -> list[tuple[str, int, int]]:
        """Per-source total + replied counts (owner-scoped, excludes NULL source).

        Returns ``(source, total, replied_count)`` sorted by source name.
        """
        total_count = func.count(Application.id)
        replied_count = func.count(Application.id).filter(
            Application.stage.in_(_REPLIED_STAGES)
        )
        result = await self.session.execute(
            select(Application.source, total_count, replied_count)
            .where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
                Application.source.is_not(None),
            )
            .group_by(Application.source)
        )
        return [(row[0], int(row[1]), int(row[2])) for row in result.all()]

    async def by_platform_global(self) -> list[tuple[str, int, int]]:
        """Per-source totals across ALL users (superadmin, no owner filter).

        Returns ``(source, total, replied_count)`` sorted by source name.
        """
        total_count = func.count(Application.id)
        replied_count = func.count(Application.id).filter(
            Application.stage.in_(_REPLIED_STAGES)
        )
        result = await self.session.execute(
            select(Application.source, total_count, replied_count)
            .where(
                Application.is_deleted.is_(False),
                Application.source.is_not(None),
            )
            .group_by(Application.source)
        )
        return [(row[0], int(row[1]), int(row[2])) for row in result.all()]

    async def timeseries(self, owner_id: uuid.UUID, *, days: int) -> list[tuple[object, int, int]]:
        """Daily sent/replied counts for the last ``days`` UTC dates."""
        start = datetime.combine(
            datetime.now(UTC).date() - timedelta(days=days - 1),
            datetime.min.time(),
            tzinfo=UTC,
        )
        day = func.date(Application.created_at)
        sent_count = func.count(Application.id).filter(Application.stage.in_(_SENT_STAGES))
        replied_count = func.count(Application.id).filter(Application.stage.in_(_REPLIED_STAGES))
        result = await self.session.execute(
            select(day, sent_count, replied_count)
            .where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
                Application.created_at >= start,
            )
            .group_by(day)
            .order_by(day)
        )
        return [(row[0], int(row[1]), int(row[2])) for row in result.all()]
