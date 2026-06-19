"""Repository for the `analytics` module - SQLAlchemy queries only (CONVENTIONS §1).

Analytics reads (does not own) the applications data. The cross-module read is a
thin, owner-scoped query against the ``application`` table kept *here* in the
repository layer - never SQL in the service (CONVENTIONS §8). The applications
module owns writes; analytics only aggregates.
"""

from __future__ import annotations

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
