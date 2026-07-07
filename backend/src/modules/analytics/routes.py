"""HTTP layer for the `analytics` module - routers only, no business logic.

User-contour product analytics: funnel + overview KPIs (TZ §5.10, §12.3).
Handlers stay thin and delegate to the service (CONVENTIONS §1).
See docs/api/analytics.md.
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.common.schemas import ApiResponse
from src.modules.analytics.schemas import ByPlatformView, FunnelView, OverviewView, TimeseriesView
from src.modules.analytics.service import AnalyticsService
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)

router = APIRouter(prefix="/analytics", tags=["analytics"])

_service = AnalyticsService()


@router.get("/funnel", response_model=ApiResponse[FunnelView])
async def funnel(current: CurrentUserDep) -> ApiResponse[FunnelView]:
    """Funnel counts + conversion rates for the current user (TZ §12.3)."""
    view = await _service.funnel(current.user_id)
    return ApiResponse[FunnelView].success(data=view)


@router.get("/overview", response_model=ApiResponse[OverviewView])
async def overview(current: CurrentUserDep) -> ApiResponse[OverviewView]:
    """Top-line KPIs for the current user's dashboard (TZ §12.3)."""
    view = await _service.overview(current.user_id)
    return ApiResponse[OverviewView].success(data=view)


@router.get("/timeseries", response_model=ApiResponse[TimeseriesView])
async def timeseries(
    current: CurrentUserDep,
    days: int = Query(default=30, ge=7, le=90),
) -> ApiResponse[TimeseriesView]:
    """Daily sent + replied counts for the last N days (TZ §12.3)."""
    view = await _service.timeseries(current.user_id, days=days)
    return ApiResponse[TimeseriesView].success(data=view)


@router.get("/by-platform", response_model=ApiResponse[ByPlatformView])
async def by_platform(current: CurrentUserDep) -> ApiResponse[ByPlatformView]:
    """Application breakdown by job source platform (TZ §12.3)."""
    view = await _service.by_platform(current.user_id)
    return ApiResponse[ByPlatformView].success(data=view)
