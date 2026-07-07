"""HTTP layer for the `hh_web` module - routers only, no business logic.

Reverse-engineered hh.ru web session integration (chat + apply). See
docs/research/hh_web_api.md for the underlying endpoints and their risks -
this is NOT the official OAuth API (that's `sources`/`applications`).
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.credentials.schemas import CredentialView
from src.modules.hh_web.schemas import (
    ApplyRequest,
    ApplyResultView,
    HhChatDetailView,
    HhChatListView,
    HhResumeListView,
    ImportSessionRequest,
    SelectResumeRequest,
    SendMessageRequest,
)
from src.modules.hh_web.service import HhWebService

router = APIRouter(prefix="/hh-web", tags=["hh-web"])

_service = HhWebService()


@router.post("/session", response_model=ApiResponse[CredentialView])
async def import_session(
    payload: ImportSessionRequest, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Store a captured hh.ru session from a pasted curl command."""
    view = await _service.import_session(current.user_id, payload.raw, payload.hh_resume_id)
    return ApiResponse[CredentialView].success(data=view)


@router.get("/resumes", response_model=ApiResponse[HhResumeListView])
async def list_resumes(current: CurrentUserDep) -> ApiResponse[HhResumeListView]:
    """List the owner's own hh.ru resumes (title + hash) to pick one from."""
    view = await _service.list_resumes(current.user_id)
    return ApiResponse[HhResumeListView].success(data=view)


@router.post("/resumes/select", response_model=ApiResponse[CredentialView])
async def select_resume(
    payload: SelectResumeRequest, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Save a picked resume hash on the connected hh_web session."""
    view = await _service.select_resume(current.user_id, payload.resume_hash)
    return ApiResponse[CredentialView].success(data=view)


@router.delete("/resumes/{resume_hash}", response_model=ApiResponse[dict])
async def delete_resume(resume_hash: str, current: CurrentUserDep) -> ApiResponse[dict]:
    """Permanently delete one of the owner's own resumes on hh.ru."""
    await _service.delete_resume(current.user_id, resume_hash)
    return ApiResponse[dict].success(data={"deleted": True})


@router.get("/chats", response_model=ApiResponse[HhChatListView])
async def list_chats(current: CurrentUserDep) -> ApiResponse[HhChatListView]:
    """List the owner's hh.ru negotiation chats."""
    view = await _service.list_chats(current.user_id)
    return ApiResponse[HhChatListView].success(data=view)


@router.get("/chats/{chat_id}", response_model=ApiResponse[HhChatDetailView])
async def get_chat(chat_id: str, current: CurrentUserDep) -> ApiResponse[HhChatDetailView]:
    """Load one chat's message history and whether it can still be written to."""
    view = await _service.get_chat(current.user_id, chat_id)
    return ApiResponse[HhChatDetailView].success(data=view)


@router.post("/chats/{chat_id}/messages", response_model=ApiResponse[HhChatDetailView])
async def send_message(
    chat_id: str, payload: SendMessageRequest, current: CurrentUserDep
) -> ApiResponse[HhChatDetailView]:
    """Send a message in a chat (fails if the employer disabled writing)."""
    view = await _service.send_message(current.user_id, chat_id, payload.text)
    return ApiResponse[HhChatDetailView].success(data=view)


@router.post("/applications/apply", response_model=ApiResponse[ApplyResultView])
async def apply(payload: ApplyRequest, current: CurrentUserDep) -> ApiResponse[ApplyResultView]:
    """Submit an application with a cover letter through the hh.ru web form."""
    view = await _service.apply(current.user_id, payload)
    return ApiResponse[ApplyResultView].success(data=view)
