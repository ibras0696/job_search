"""HTTP layer for the `superadmin` module - routers only, no business logic.

Moderation + platform overview (TZ §5.11, §11). Every endpoint is gated to the
superadmin role via the shared ``require_roles`` dependency (CONVENTIONS §3); a
normal user is rejected with ``ForbiddenError`` (403). Handlers stay thin and
delegate to the service. See docs/api/superadmin.md for the contract.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter, Depends

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import CurrentUser, require_roles
from src.modules.auth.models import UserRole, UserStatus
from src.modules.superadmin.schemas import (
    AdminUserView,
    ModerationReason,
    PlatformOverview,
    UserPage,
)
from src.modules.superadmin.service import SuperadminService

router = APIRouter(prefix="/superadmin", tags=["superadmin"])

_service = SuperadminService()

# Shared role gate: only a superadmin reaches any handler below (TZ §5.11).
_require_admin = require_roles(UserRole.SUPERADMIN)
AdminDep = Depends(_require_admin)
# For read endpoints that need only the gate (not the admin identity), the
# dependency is applied on the route so no unused parameter is carried.
_admin_only = [AdminDep]


@router.get("/users", response_model=ApiResponse[UserPage], dependencies=_admin_only)
async def list_users(
    status: UserStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> ApiResponse[UserPage]:
    """List users with status, paginated and filterable by status (TZ §11.3)."""
    page = await _service.list_users(status=status, limit=limit, offset=offset)
    return ApiResponse[UserPage].success(data=page)


@router.get(
    "/overview", response_model=ApiResponse[PlatformOverview], dependencies=_admin_only
)
async def overview() -> ApiResponse[PlatformOverview]:
    """Platform KPIs via real aggregation across existing tables (TZ §12.4)."""
    kpis = await _service.overview()
    return ApiResponse[PlatformOverview].success(data=kpis)


@router.post("/users/{user_id}/approve", response_model=ApiResponse[AdminUserView])
async def approve_user(
    user_id: uuid.UUID, admin: CurrentUser = AdminDep
) -> ApiResponse[AdminUserView]:
    """Approve a pending user, activating the account (TZ §11.1)."""
    view = await _service.approve(admin.user_id, user_id)
    return ApiResponse[AdminUserView].success(data=view)


@router.post("/users/{user_id}/block", response_model=ApiResponse[AdminUserView])
async def block_user(
    user_id: uuid.UUID,
    payload: ModerationReason | None = None,
    admin: CurrentUser = AdminDep,
) -> ApiResponse[AdminUserView]:
    """Block a user, closing platform access (TZ §11.1, §11.5)."""
    reason = payload.reason if payload is not None else None
    view = await _service.block(admin.user_id, user_id, reason)
    return ApiResponse[AdminUserView].success(data=view)


@router.post("/users/{user_id}/unblock", response_model=ApiResponse[AdminUserView])
async def unblock_user(
    user_id: uuid.UUID, admin: CurrentUser = AdminDep
) -> ApiResponse[AdminUserView]:
    """Unblock a user, restoring active access (TZ §11.5)."""
    view = await _service.unblock(admin.user_id, user_id)
    return ApiResponse[AdminUserView].success(data=view)
