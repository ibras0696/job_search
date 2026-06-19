"""HTTP layer for the `users` module — routers only, no business logic.

User profile + status (TZ §5.2).
Endpoints are scaffolded here in Sprint 0; handlers stay thin and delegate to
the service layer (CONVENTIONS §1). See docs/api/users.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/health", response_model=ApiResponse[dict])
async def health() -> ApiResponse[dict]:
    """Module liveness placeholder; replaced by real endpoints in later sprints."""
    return ApiResponse[dict].success(data={"module": "users", "status": "scaffold"})
