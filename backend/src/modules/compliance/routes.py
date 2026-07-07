"""HTTP layer for the `compliance` module - routers only, no business logic.

Owner-scoped append-only audit log (TZ §11.4). Handlers parse the request, call
the service, and return ``ApiResponse[T]`` (CONVENTIONS §1).
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.compliance.schemas import AuditEventView
from src.modules.compliance.service import ComplianceService

router = APIRouter(prefix="/compliance", tags=["compliance"])

_service = ComplianceService()


@router.get("/audit", response_model=ApiResponse[list[AuditEventView]])
async def list_audit(
    current: CurrentUserDep,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[AuditEventView]]:
    """Owner-scoped, paginated audit journal, newest first (TZ §11.4)."""
    items = await _service.list_audit(current.user_id, limit=limit, offset=offset)
    return ApiResponse[list[AuditEventView]].success(data=items)
