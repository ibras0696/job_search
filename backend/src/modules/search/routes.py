"""HTTP layer for the `search` module - routers only, no business logic.

Vacancy search, scoring and ranking by match score (TZ §5.7). Handlers stay thin
and delegate to the service (CONVENTIONS §1). See docs/api/search.md.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.search.schemas import SearchRequest, SearchResult
from src.modules.search.service import SearchService

router = APIRouter(prefix="/search", tags=["search"])

_service = SearchService()


@router.post("", response_model=ApiResponse[SearchResult])
async def search_vacancies(
    payload: SearchRequest, current: CurrentUserDep
) -> ApiResponse[SearchResult]:
    """Search a source and rank vacancies by match score for a resume (TZ §5.7)."""
    result = await _service.search(current.user_id, payload)
    return ApiResponse[SearchResult].success(data=result)
