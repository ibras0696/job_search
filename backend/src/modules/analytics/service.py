"""Application service for the `analytics` module - use-case orchestration.

GET /analytics/funnel and GET /analytics/overview: read the owner's application
counts via the repository, hand them to the pure funnel/KPI math in
``domain/funnel.py``, and shape the response (TZ §12.3, CONVENTIONS §1). No SQL
and no conversion math live here.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.analytics.domain import funnel
from src.modules.analytics.domain.platform import build_by_platform
from src.modules.analytics.domain.timeseries import build_timeseries
from src.modules.analytics.repository import AnalyticsRepository
from src.modules.analytics.schemas import (
    ByPlatformView,
    FunnelStageView,
    FunnelView,
    OverviewView,
    TimeseriesView,
)

if TYPE_CHECKING:
    import uuid

# Trend window for the KPI momentum arrows: last N days vs the N before.
_TREND_WINDOW_DAYS = 30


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
        now = datetime.now(UTC)
        window = timedelta(days=_TREND_WINDOW_DAYS)
        async with UnitOfWork() as uow:
            repo = AnalyticsRepository(uow.session)
            raw = await repo.count_applications_by_stage(owner_id)
            active_searches = await repo.count_active_resumes(owner_id)
            current = await repo.counts_in_window(owner_id, start=now - window, end=now)
            previous = await repo.counts_in_window(
                owner_id, start=now - 2 * window, end=now - window
            )
        kpis = funnel.build_overview(
            raw,
            active_searches=active_searches,
            current_window=current,
            previous_window=previous,
        )
        return OverviewView(
            total_applications=kpis.total_applications,
            responses=kpis.responses,
            response_rate=kpis.response_rate,
            active_searches=kpis.active_searches,
            applications_delta=kpis.applications_delta,
            responses_delta=kpis.responses_delta,
        )

    async def by_platform(self, owner_id: uuid.UUID) -> ByPlatformView:
        """Application breakdown by job source platform (TZ §12.3)."""
        async with UnitOfWork() as uow:
            raw = await AnalyticsRepository(uow.session).by_platform(owner_id)
        return ByPlatformView(platforms=build_by_platform(raw))

    async def timeseries(self, owner_id: uuid.UUID, *, days: int) -> TimeseriesView:
        """Daily sent + replied counts for the last N days."""
        async with UnitOfWork() as uow:
            raw = await AnalyticsRepository(uow.session).timeseries(owner_id, days=days)
        return TimeseriesView(points=build_timeseries(raw, days))

    async def by_platform_global(self) -> ByPlatformView:
        """Platform-wide application stats by source (superadmin, no owner filter)."""
        async with UnitOfWork() as uow:
            raw = await AnalyticsRepository(uow.session).by_platform_global()
        return ByPlatformView(platforms=build_by_platform(raw))

    async def user_analytics_summary(self, user_id: uuid.UUID) -> dict:
        """Per-user application stats: total sent, reply rate, counts by stage."""
        async with UnitOfWork() as uow:
            repo = AnalyticsRepository(uow.session)
            raw = await repo.count_applications_by_stage(user_id)
            active_searches = await repo.count_active_resumes(user_id)
        kpis = funnel.build_overview(raw, active_searches=active_searches)
        return {
            "sent_total": kpis.total_applications,
            "reply_rate": kpis.response_rate,
            "by_stage": raw,
        }
