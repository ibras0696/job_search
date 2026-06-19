"""HTTP layer for the `sources` module - routers only, no business logic.

Source registry + connectors capabilities, normalised search (TZ §5.6, §8).
Handlers parse the request, call the service, and return ``ApiResponse[T]``
(CONVENTIONS §1). See docs/api/sources.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.sources.schemas import SourceSearchRequest, SourceView, VacancyView
from src.modules.sources.service import SourcesService

router = APIRouter(prefix="/sources", tags=["sources"])

_service = SourcesService()


@router.get("", response_model=ApiResponse[list[SourceView]])
async def list_sources() -> ApiResponse[list[SourceView]]:
    """List registered sources with capabilities + onboarding (TZ §8.5)."""
    items = await _service.list_sources()
    return ApiResponse[list[SourceView]].success(data=items)


@router.post("/search", response_model=ApiResponse[list[VacancyView]])
async def search_sources(
    payload: SourceSearchRequest, current: CurrentUserDep
) -> ApiResponse[list[VacancyView]]:
    """Run a normalised query through a chosen source (TZ §8.2)."""
    items = await _service.search(current.user_id, payload)
    return ApiResponse[list[VacancyView]].success(data=items)
