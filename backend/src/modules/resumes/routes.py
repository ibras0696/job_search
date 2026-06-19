"""HTTP layer for the `resumes` module — routers only, no business logic.

Structured resumes, parsing, ATS check, PDF render (TZ §5.5).
Endpoints are scaffolded here in Sprint 0; handlers stay thin and delegate to
the service layer (CONVENTIONS §1). See docs/api/resumes.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("/health", response_model=ApiResponse[dict])
async def health() -> ApiResponse[dict]:
    """Module liveness placeholder; replaced by real endpoints in later sprints."""
    return ApiResponse[dict].success(data={"module": "resumes", "status": "scaffold"})
