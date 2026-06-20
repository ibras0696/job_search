"""HTTP layer for the `compliance` module - routers only, no business logic.

152-FZ consent journal + owner-scoped audit log (TZ §5.12, §10). Handlers parse
the request, call the service, and return ``ApiResponse[T]`` (CONVENTIONS §1).
See docs/api/compliance.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.compliance.domain.consent_types import (
    ConsentType,  # noqa: TC001 - FastAPI resolves path-param annotations at runtime
)
from src.modules.compliance.schemas import (
    AuditEventView,
    ConsentGrant,
    ConsentView,
)
from src.modules.compliance.service import ComplianceService

router = APIRouter(prefix="/compliance", tags=["compliance"])

_service = ComplianceService()


@router.get("/consents", response_model=ApiResponse[list[ConsentView]])
async def list_consents(current: CurrentUserDep) -> ApiResponse[list[ConsentView]]:
    """List the current user's 152-FZ consents (TZ §5.12, §10)."""
    items = await _service.list_consents(current.user_id)
    return ApiResponse[list[ConsentView]].success(data=items)


@router.post("/consents", response_model=ApiResponse[ConsentView])
async def grant_consent(
    payload: ConsentGrant, current: CurrentUserDep
) -> ApiResponse[ConsentView]:
    """Grant or update a consent, recording version + timestamp (TZ §5.12)."""
    view = await _service.grant_consent(current.user_id, payload)
    return ApiResponse[ConsentView].success(data=view)


@router.post("/consents/{consent_type}/revoke", response_model=ApiResponse[ConsentView])
async def revoke_consent(
    consent_type: ConsentType, current: CurrentUserDep
) -> ApiResponse[ConsentView]:
    """Revoke the current user's consent of a given type (TZ §5.12)."""
    view = await _service.revoke_consent(current.user_id, consent_type)
    return ApiResponse[ConsentView].success(data=view)


@router.get("/audit", response_model=ApiResponse[list[AuditEventView]])
async def list_audit(
    current: CurrentUserDep,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[AuditEventView]]:
    """Owner-scoped, paginated audit journal, newest first (TZ §10, §11.4)."""
    items = await _service.list_audit(current.user_id, limit=limit, offset=offset)
    return ApiResponse[list[AuditEventView]].success(data=items)
