"""HTTP layer for the `interview` module - routers only, no business logic.

AI interview-prep trainer (TZ §7.6). Handlers parse the request, call the service,
and return ``ApiResponse[T]`` (CONVENTIONS §1). See docs/api/interview.md.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.interview.schemas import (
    InterviewFeedbackRequest,
    InterviewFeedbackResult,
    InterviewPrepRequest,
    InterviewSessionSummary,
    InterviewSessionView,
)
from src.modules.interview.service import InterviewService

router = APIRouter(prefix="/interview", tags=["interview"])

_service = InterviewService()


@router.post("/prep", response_model=ApiResponse[InterviewSessionView])
async def prepare_session(
    payload: InterviewPrepRequest, current: CurrentUserDep
) -> ApiResponse[InterviewSessionView]:
    """Generate and persist an interview-prep session from a resume + vacancy."""
    view = await _service.prepare(current.user_id, payload)
    return ApiResponse[InterviewSessionView].success(data=view)


@router.get("/sessions", response_model=ApiResponse[list[InterviewSessionSummary]])
async def list_sessions(
    current: CurrentUserDep,
) -> ApiResponse[list[InterviewSessionSummary]]:
    """List the current user's interview-prep sessions (TZ §7.6)."""
    items = await _service.list_sessions(current.user_id)
    return ApiResponse[list[InterviewSessionSummary]].success(data=items)


@router.get("/sessions/{session_id}", response_model=ApiResponse[InterviewSessionView])
async def get_session(
    session_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[InterviewSessionView]:
    """Fetch one owned session with its generated questions (TZ §7.6)."""
    view = await _service.get(current.user_id, session_id)
    return ApiResponse[InterviewSessionView].success(data=view)


@router.post(
    "/sessions/{session_id}/feedback",
    response_model=ApiResponse[InterviewFeedbackResult],
)
async def session_feedback(
    session_id: uuid.UUID, payload: InterviewFeedbackRequest, current: CurrentUserDep
) -> ApiResponse[InterviewFeedbackResult]:
    """Return AI feedback on a candidate's draft answer (TZ §7.6)."""
    result = await _service.feedback(current.user_id, session_id, payload)
    return ApiResponse[InterviewFeedbackResult].success(data=result)
