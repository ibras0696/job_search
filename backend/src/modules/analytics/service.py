"""Application service for the `analytics` module - use-case orchestration.

GET /analytics/funnel and GET /analytics/overview: read the owner's application
counts via the repository, hand them to the pure funnel/KPI math in
``domain/funnel.py``, and shape the response (TZ §12.3, CONVENTIONS §1). No SQL
and no conversion math live here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.analytics.domain import funnel
from src.modules.analytics.repository import AnalyticsRepository
from src.modules.analytics.schemas import (
    FunnelStageView,
    FunnelView,
    OverviewView,
)

if TYPE_CHECKING:
    import uuid


class AnalyticsService:
    """Use-cases: funnel report + top-line overview for the current user."""

    async def funnel(self, owner_id: uuid.UUID) -> FunnelView:
        """Aggregate the user's applications into a funnel report (TZ §12.3)."""
        async with UnitOfWork() as uow:
            raw = await AnalyticsRepository(uow.session).count_applications_by_stage(owner_id)
        report = funnel.build_funnel(raw)
        return FunnelView(
            total=report.total,
            stages=[
                FunnelStageView(
                    stage=stat.stage,
                    count=stat.count,
                    conversion_rate=stat.conversion_rate,
                )
                for stat in report.stages
            ],
            sent_to_replied=report.sent_to_replied,
            replied_to_invited=report.replied_to_invited,
        )

    async def overview(self, owner_id: uuid.UUID) -> OverviewView:
        """Compute top-line KPIs for the user's dashboard (TZ §12.3)."""
        async with UnitOfWork() as uow:
            repo = AnalyticsRepository(uow.session)
            raw = await repo.count_applications_by_stage(owner_id)
            active_searches = await repo.count_active_resumes(owner_id)
        kpis = funnel.build_overview(raw, active_searches=active_searches)
        return OverviewView(
            total_applications=kpis.total_applications,
            responses=kpis.responses,
            response_rate=kpis.response_rate,
            active_searches=kpis.active_searches,
        )
