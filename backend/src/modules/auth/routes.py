"""HTTP layer for the `auth` module — routers only, no business logic.

Authentication, moderated registration, JWT + remember-me (TZ §5.1).
Endpoints are scaffolded here in Sprint 0; handlers stay thin and delegate to
the service layer (CONVENTIONS §1). See docs/api/auth.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/health", response_model=ApiResponse[dict])
async def health() -> ApiResponse[dict]:
    """Module liveness placeholder; replaced by real endpoints in later sprints."""
    return ApiResponse[dict].success(data={"module": "auth", "status": "scaffold"})
