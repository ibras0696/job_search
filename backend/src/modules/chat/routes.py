"""HTTP layer for the `chat` module — routers only, no business logic.

AI chat assistant with tool-calling (TZ §5.13, §7.5).
Endpoints are scaffolded here in Sprint 0; handlers stay thin and delegate to
the service layer (CONVENTIONS §1). See docs/api/chat.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/health", response_model=ApiResponse[dict])
async def health() -> ApiResponse[dict]:
    """Module liveness placeholder; replaced by real endpoints in later sprints."""
    return ApiResponse[dict].success(data={"module": "chat", "status": "scaffold"})
