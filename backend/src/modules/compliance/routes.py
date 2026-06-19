"""HTTP layer for the `compliance` module — routers only, no business logic.

152-FZ: consent, export, erase (TZ §5.12).
Endpoints are scaffolded here in Sprint 0; handlers stay thin and delegate to
the service layer (CONVENTIONS §1). See docs/api/compliance.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse

router = APIRouter(prefix="/compliance", tags=["compliance"])


@router.get("/health", response_model=ApiResponse[dict])
async def health() -> ApiResponse[dict]:
    """Module liveness placeholder; replaced by real endpoints in later sprints."""
    return ApiResponse[dict].success(data={"module": "compliance", "status": "scaffold"})
