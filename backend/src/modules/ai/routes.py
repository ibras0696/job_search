"""HTTP layer for the `ai` module - routers only, no business logic.

Pluggable AI layer: cover letters, resume analysis, configured providers
(TZ §5.4, §5.5, §24). Handlers parse the request, call the service, and return
``ApiResponse[T]`` (CONVENTIONS §1). See docs/api/ai.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.ai.limits import AiLimitService
from src.modules.ai.schemas import (
    AnalyzeResumeRequest,
    AnalyzeResumeResult,
    CoverLetterRequest,
    CoverLetterResult,
    ProviderView,
    UserAiLimitSettingsPatch,
    UserAiLimitSettingsView,
    VacancyInsightsRequest,
    VacancyInsightsResult,
)
from src.modules.ai.service import AiService
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)

router = APIRouter(prefix="/ai", tags=["ai"])

_service = AiService()
_limits = AiLimitService()


@router.post("/cover-letter", response_model=ApiResponse[CoverLetterResult])
async def cover_letter(
    payload: CoverLetterRequest, current: CurrentUserDep
) -> ApiResponse[CoverLetterResult]:
    """Generate a cover letter from a resume + vacancy (TZ §5.4, §24.3)."""
    result = await _service.generate_cover_letter(current.user_id, payload)
    return ApiResponse[CoverLetterResult].success(data=result)


@router.post("/analyze-resume", response_model=ApiResponse[AnalyzeResumeResult])
async def analyze_resume(
    payload: AnalyzeResumeRequest, current: CurrentUserDep
) -> ApiResponse[AnalyzeResumeResult]:
    """Run AI analysis over an owned resume (TZ §5.5, §24.3)."""
    result = await _service.analyze_resume(current.user_id, payload)
    return ApiResponse[AnalyzeResumeResult].success(data=result)


@router.get("/providers", response_model=ApiResponse[list[ProviderView]])
async def list_providers(current: CurrentUserDep) -> ApiResponse[list[ProviderView]]:
    """List providers the user has configured + their model classes (TZ §24)."""
    items = await _service.list_providers(current.user_id)
    return ApiResponse[list[ProviderView]].success(data=items)


@router.get("/limits", response_model=ApiResponse[UserAiLimitSettingsView])
async def get_user_ai_limits(current: CurrentUserDep) -> ApiResponse[UserAiLimitSettingsView]:
    """Owner-controlled limits for calls made with the owner's own AI key."""
    view = await _limits.get_user(current.user_id)
    return ApiResponse[UserAiLimitSettingsView].success(data=view)


@router.patch("/limits", response_model=ApiResponse[UserAiLimitSettingsView])
async def update_user_ai_limits(
    payload: UserAiLimitSettingsPatch, current: CurrentUserDep
) -> ApiResponse[UserAiLimitSettingsView]:
    """Patch owner-controlled AI limits; set enabled=false to remove them."""
    view = await _limits.update_user(current.user_id, payload)
    return ApiResponse[UserAiLimitSettingsView].success(data=view)


@router.post("/vacancy-insights", response_model=ApiResponse[VacancyInsightsResult])
async def vacancy_insights(
    payload: VacancyInsightsRequest, current: CurrentUserDep
) -> ApiResponse[VacancyInsightsResult]:
    """Analyze a vacancy: extract requirements, red flags and culture signals (TZ §24.3)."""
    result = await _service.vacancy_insights(current.user_id, payload)
    return ApiResponse[VacancyInsightsResult].success(data=result)
