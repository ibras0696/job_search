"""HTTP layer for the `resumes` module - routers only, no business logic.

Structured resumes + AI analysis (TZ §5.5). Handlers parse the request, call the
service, and return ``ApiResponse[T]`` (CONVENTIONS §1). See docs/api/resumes.md.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.resumes.schemas import (
    PlatformPullRequest,
    PlatformPushResult,
    PlatformResumeRefView,
    PlatformResumeView,
    PlatformSyncRequest,
    ResumeAnalysisResult,
    ResumeAuthorRequest,
    ResumeCreate,
    ResumePlatformStatus,
    ResumeUpdate,
    ResumeView,
)
from src.modules.resumes.service import ResumesService

router = APIRouter(prefix="/resumes", tags=["resumes"])

_service = ResumesService()


@router.post("/author", response_model=ApiResponse[ResumeView])
async def author_resume(
    payload: ResumeAuthorRequest, current: CurrentUserDep
) -> ApiResponse[ResumeView]:
    """Build the canonical resume from a free-text description via AI (TZ §5.5)."""
    view = await _service.author_from_text(current.user_id, payload)
    return ApiResponse[ResumeView].success(data=view)


@router.get("/platforms", response_model=ApiResponse[list[ResumePlatformStatus]])
async def list_resume_platforms(current: CurrentUserDep) -> ApiResponse[list[ResumePlatformStatus]]:
    """List resume platforms and whether the owner has each connected."""
    items = await _service.list_platforms(current.user_id)
    return ApiResponse[list[ResumePlatformStatus]].success(data=items)


@router.get(
    "/platforms/{name}/resumes", response_model=ApiResponse[list[PlatformResumeRefView]]
)
async def list_platform_resumes(
    name: str, current: CurrentUserDep
) -> ApiResponse[list[PlatformResumeRefView]]:
    """List the resumes the owner keeps on a platform (to choose which to Pull)."""
    items = await _service.list_platform_resumes(current.user_id, name)
    return ApiResponse[list[PlatformResumeRefView]].success(data=items)


@router.post("/platforms/{name}/pull", response_model=ApiResponse[PlatformResumeView])
async def pull_platform_resume(
    name: str, current: CurrentUserDep, payload: PlatformPullRequest | None = None
) -> ApiResponse[PlatformResumeView]:
    """Read one of the owner's resumes from a platform (Pull) for viewing/comparison."""
    resume_hash = payload.resume_hash if payload else None
    view = await _service.pull_platform(current.user_id, name, resume_hash)
    return ApiResponse[PlatformResumeView].success(data=view)


@router.post("/platforms/{name}/import", response_model=ApiResponse[ResumeView])
async def import_platform_resume(
    name: str, payload: PlatformSyncRequest, current: CurrentUserDep
) -> ApiResponse[ResumeView]:
    """Import a platform resume into the canonical resume."""
    view = await _service.import_platform(current.user_id, name, payload)
    return ApiResponse[ResumeView].success(data=view)


@router.post("/platforms/{name}/push", response_model=ApiResponse[PlatformPushResult])
async def push_platform_resume(
    name: str, payload: PlatformSyncRequest, current: CurrentUserDep
) -> ApiResponse[PlatformPushResult]:
    """Push the canonical resume onto a platform (Push) - overwrites the live one."""
    result = await _service.push_platform(current.user_id, name, payload)
    return ApiResponse[PlatformPushResult].success(data=result)


@router.get("", response_model=ApiResponse[list[ResumeView]])
async def list_resumes(current: CurrentUserDep) -> ApiResponse[list[ResumeView]]:
    """List the current user's resumes (TZ §5.5)."""
    items = await _service.list_resumes(current.user_id)
    return ApiResponse[list[ResumeView]].success(data=items)


@router.post("", response_model=ApiResponse[ResumeView])
async def create_resume(
    payload: ResumeCreate, current: CurrentUserDep
) -> ApiResponse[ResumeView]:
    """Create a resume from an uploaded file ref or pasted text (TZ §5.5)."""
    view = await _service.create(current.user_id, payload)
    return ApiResponse[ResumeView].success(data=view)


@router.get("/{resume_id}", response_model=ApiResponse[ResumeView])
async def get_resume(resume_id: uuid.UUID, current: CurrentUserDep) -> ApiResponse[ResumeView]:
    """Fetch one owned resume (TZ §5.5)."""
    view = await _service.get(current.user_id, resume_id)
    return ApiResponse[ResumeView].success(data=view)


@router.patch("/{resume_id}", response_model=ApiResponse[ResumeView])
async def update_resume(
    resume_id: uuid.UUID, payload: ResumeUpdate, current: CurrentUserDep
) -> ApiResponse[ResumeView]:
    """Update an owned resume (partial) (TZ §5.5)."""
    view = await _service.update(current.user_id, resume_id, payload)
    return ApiResponse[ResumeView].success(data=view)


@router.delete("/{resume_id}", response_model=ApiResponse[dict])
async def delete_resume(resume_id: uuid.UUID, current: CurrentUserDep) -> ApiResponse[dict]:
    """Soft-delete an owned resume (TZ §5.5)."""
    await _service.delete(current.user_id, resume_id)
    return ApiResponse[dict].success(data={"deleted": True})


@router.post("/{resume_id}/analyze", response_model=ApiResponse[ResumeAnalysisResult])
async def analyze_resume(
    resume_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[ResumeAnalysisResult]:
    """Run AI analysis and persist structured fields (TZ §5.5, §24.3)."""
    result = await _service.analyze(current.user_id, resume_id)
    return ApiResponse[ResumeAnalysisResult].success(data=result)
