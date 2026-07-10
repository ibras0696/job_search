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
from src.modules.ai.analytics import AiAnalyticsService
from src.modules.ai.limits import AiLimitService
from src.modules.ai.schemas import (
    AiLimitSettingsPatch,
    AiLimitSettingsView,
    AiUsageEventView,
    AiUsageOverview,
    AiUserUsage,
)
from src.modules.analytics.schemas import ByPlatformView
from src.modules.analytics.service import AnalyticsService
from src.modules.auth.dependencies import CurrentUser, require_roles
from src.modules.auth.models import UserRole, UserStatus
from src.modules.credentials.platform_service import PlatformAiService
from src.modules.credentials.schemas import (
    CredentialTestResult,
    OpenAiImport,
    PlatformAiProviderCreate,
    PlatformAiProviderUpdate,
    PlatformAiProviderView,
)
from src.modules.superadmin.schemas import (
    AdminUserView,
    ModerationReason,
    PlatformOverview,
    UserPage,
)
from src.modules.superadmin.service import SuperadminService

router = APIRouter(prefix="/superadmin", tags=["superadmin"])

_service = SuperadminService()
_analytics = AnalyticsService()
_platform_ai = PlatformAiService()
_ai_analytics = AiAnalyticsService()
_ai_limits = AiLimitService()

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


@router.get(
    "/analytics/by-platform",
    response_model=ApiResponse[ByPlatformView],
    dependencies=_admin_only,
)
async def admin_analytics_by_platform() -> ApiResponse[ByPlatformView]:
    """Platform-wide application stats by source (all users, no owner filter)."""
    data = await _analytics.by_platform_global()
    return ApiResponse[ByPlatformView].success(data=data)


@router.get(
    "/users/{user_id}/analytics",
    response_model=ApiResponse[dict],
    dependencies=_admin_only,
)
async def user_analytics(user_id: uuid.UUID) -> ApiResponse[dict]:
    """Per-user analytics: total sent, reply rate, application counts by stage."""
    data = await _analytics.user_analytics_summary(user_id)
    return ApiResponse[dict].success(data=data)


# ─── Platform-wide AI providers (superadmin-managed keys, TZ §5.11) ───────────


@router.get(
    "/ai-providers",
    response_model=ApiResponse[list[PlatformAiProviderView]],
    dependencies=_admin_only,
)
async def list_ai_providers() -> ApiResponse[list[PlatformAiProviderView]]:
    """List every platform-wide AI provider key."""
    rows = await _platform_ai.list_providers()
    return ApiResponse[list[PlatformAiProviderView]].success(data=rows)


@router.post("/ai-providers", response_model=ApiResponse[PlatformAiProviderView])
async def create_ai_provider(
    payload: PlatformAiProviderCreate, admin: CurrentUser = AdminDep  # noqa: ARG001 - role gate
) -> ApiResponse[PlatformAiProviderView]:
    """Register a new platform-wide AI provider key."""
    row = await _platform_ai.create(payload)
    return ApiResponse[PlatformAiProviderView].success(data=row)


@router.post(
    "/ai-providers/import-openai", response_model=ApiResponse[PlatformAiProviderView]
)
async def import_ai_provider_openai(
    payload: OpenAiImport, admin: CurrentUser = AdminDep  # noqa: ARG001 - role gate
) -> ApiResponse[PlatformAiProviderView]:
    """Register a platform OpenAI key from a pasted JSON blob."""
    row = await _platform_ai.create_from_openai_json(payload)
    return ApiResponse[PlatformAiProviderView].success(data=row)


@router.patch(
    "/ai-providers/{provider_id}", response_model=ApiResponse[PlatformAiProviderView]
)
async def update_ai_provider(
    provider_id: uuid.UUID,
    payload: PlatformAiProviderUpdate,
    admin: CurrentUser = AdminDep,  # noqa: ARG001 - role gate
) -> ApiResponse[PlatformAiProviderView]:
    """Patch a platform AI provider (label/payload/meta/default/enabled)."""
    row = await _platform_ai.update(provider_id, payload)
    return ApiResponse[PlatformAiProviderView].success(data=row)


@router.delete("/ai-providers/{provider_id}", response_model=ApiResponse[dict])
async def delete_ai_provider(
    provider_id: uuid.UUID, admin: CurrentUser = AdminDep  # noqa: ARG001 - role gate
) -> ApiResponse[dict]:
    """Soft-delete a platform AI provider."""
    await _platform_ai.delete(provider_id)
    return ApiResponse[dict].success(data={"deleted": True})


@router.post(
    "/ai-providers/{provider_id}/test", response_model=ApiResponse[CredentialTestResult]
)
async def run_ai_provider_test(
    provider_id: uuid.UUID, admin: CurrentUser = AdminDep  # noqa: ARG001 - role gate
) -> ApiResponse[CredentialTestResult]:
    """Run the real provider healthcheck and persist validity."""
    result = await _platform_ai.test(provider_id)
    return ApiResponse[CredentialTestResult].success(data=result)


# ─── AI usage analytics (read-only aggregations, TZ §5.11) ────────────────────


@router.get(
    "/ai-limits",
    response_model=ApiResponse[AiLimitSettingsView],
    dependencies=_admin_only,
)
async def get_ai_limits() -> ApiResponse[AiLimitSettingsView]:
    """Platform AI fallback limits. User-owned keys use owner settings instead."""
    data = await _ai_limits.get()
    return ApiResponse[AiLimitSettingsView].success(data=data)


@router.patch("/ai-limits", response_model=ApiResponse[AiLimitSettingsView])
async def update_ai_limits(
    payload: AiLimitSettingsPatch,
    admin: CurrentUser = AdminDep,  # noqa: ARG001 - role gate
) -> ApiResponse[AiLimitSettingsView]:
    """Patch platform AI fallback limits; set enabled=false to disable them."""
    data = await _ai_limits.update(payload)
    return ApiResponse[AiLimitSettingsView].success(data=data)


@router.get(
    "/ai-analytics/overview",
    response_model=ApiResponse[AiUsageOverview],
    dependencies=_admin_only,
)
async def ai_analytics_overview() -> ApiResponse[AiUsageOverview]:
    """Platform-wide AI usage totals: calls, tokens, by task/provider."""
    data = await _ai_analytics.overview()
    return ApiResponse[AiUsageOverview].success(data=data)


@router.get(
    "/ai-analytics/by-user",
    response_model=ApiResponse[list[AiUserUsage]],
    dependencies=_admin_only,
)
async def ai_analytics_by_user() -> ApiResponse[list[AiUserUsage]]:
    """Per-user AI usage breakdown, most active first."""
    data = await _ai_analytics.by_user()
    return ApiResponse[list[AiUserUsage]].success(data=data)


@router.get(
    "/ai-analytics/events",
    response_model=ApiResponse[list[AiUsageEventView]],
    dependencies=_admin_only,
)
async def ai_analytics_events() -> ApiResponse[list[AiUsageEventView]]:
    """Recent AI usage events feed, newest first."""
    data = await _ai_analytics.recent_events()
    return ApiResponse[list[AiUsageEventView]].success(data=data)
