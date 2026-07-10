"""HTTP layer for the `applications` module - routers only, no business logic.

Manual applications + funnel (TZ §5.8, §9). Handlers parse the request, call the
service, and return ``ApiResponse[T]`` (CONVENTIONS §1). See docs/api/applications.md.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.applications.domain.stages import (
    FunnelStage,  # noqa: TC001 - FastAPI resolves query-param annotations at runtime
)
from src.modules.applications.schemas import (
    ApplicationApply,
    ApplicationCreate,
    ApplicationView,
    FunnelSummary,
    StageTransition,
    StatusSyncResult,
)
from src.modules.applications.service import ApplicationsService
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)

router = APIRouter(prefix="/applications", tags=["applications"])

_service = ApplicationsService()


@router.post("", response_model=ApiResponse[ApplicationView])
async def create_application(
    payload: ApplicationCreate, current: CurrentUserDep
) -> ApiResponse[ApplicationView]:
    """Create an application ("otklik") from a resume + vacancy ref (TZ §5.8, §9)."""
    view = await _service.create(current.user_id, payload)
    return ApiResponse[ApplicationView].success(data=view)


@router.post("/apply", response_model=ApiResponse[ApplicationView])
async def apply_application(
    payload: ApplicationApply, current: CurrentUserDep
) -> ApiResponse[ApplicationView]:
    """Run the end-to-end apply pipeline: cover letter -> send -> funnel (TZ §9)."""
    view = await _service.apply(current.user_id, payload)
    return ApiResponse[ApplicationView].success(data=view)


@router.get("", response_model=ApiResponse[list[ApplicationView]])
async def list_applications(
    current: CurrentUserDep, stage: FunnelStage | None = None
) -> ApiResponse[list[ApplicationView]]:
    """List the user's applications, optionally filtered by stage (TZ §9.2)."""
    items = await _service.list_applications(current.user_id, stage=stage)
    return ApiResponse[list[ApplicationView]].success(data=items)


@router.get("/funnel", response_model=ApiResponse[FunnelSummary])
async def funnel_summary(current: CurrentUserDep) -> ApiResponse[FunnelSummary]:
    """Counts per funnel stage for the current user (TZ §9.2, §12)."""
    summary = await _service.funnel_summary(current.user_id)
    return ApiResponse[FunnelSummary].success(data=summary)


@router.post("/sync", response_model=ApiResponse[StatusSyncResult])
async def sync_statuses(current: CurrentUserDep) -> ApiResponse[StatusSyncResult]:
    """Reconcile funnel stages from the platform (hh.ru) - views/replies/rejections."""
    result = await _service.sync_statuses(current.user_id)
    return ApiResponse[StatusSyncResult].success(data=result)


@router.get("/{app_id}", response_model=ApiResponse[ApplicationView])
async def get_application(
    app_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[ApplicationView]:
    """Fetch one owned application (TZ §5.8)."""
    view = await _service.get(current.user_id, app_id)
    return ApiResponse[ApplicationView].success(data=view)


@router.post("/{app_id}/transition", response_model=ApiResponse[ApplicationView])
async def transition_application(
    app_id: uuid.UUID, payload: StageTransition, current: CurrentUserDep
) -> ApiResponse[ApplicationView]:
    """Advance an application to the target funnel stage if legal (TZ §9.2)."""
    view = await _service.transition(current.user_id, app_id, payload.target)
    return ApiResponse[ApplicationView].success(data=view)
