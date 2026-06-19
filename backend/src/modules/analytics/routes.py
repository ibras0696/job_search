"""HTTP layer for the `analytics` module - routers only, no business logic.

User-contour product analytics: funnel + overview KPIs (TZ §5.10, §12.3).
Handlers stay thin and delegate to the service (CONVENTIONS §1).
See docs/api/analytics.md.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.analytics.schemas import FunnelView, OverviewView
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
