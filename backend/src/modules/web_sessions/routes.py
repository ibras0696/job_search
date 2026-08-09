"""HTTP layer for generic web-session onboarding - routers only (CONVENTIONS §1).

One endpoint, ``POST /web-sessions/{source}/session``, connects any cookie-session
source from a pasted curl and stores the picked resume id. Dispatches to the
source module's own service; unknown sources are rejected clearly.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.common.exceptions import BadRequestError
from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.credentials.schemas import CredentialView
from src.modules.hh_web.service import HhWebService
from src.modules.sj_web.service import SjWebService

router = APIRouter(prefix="/web-sessions", tags=["web-sessions"])

_hh = HhWebService()
_sj = SjWebService()


class ConnectSessionRequest(BaseModel):
    """Body for connecting a cookie-session source from a pasted curl."""

    raw: str = Field(min_length=10)
    # The owner's resume id on that source (hh hash / SuperJob numeric id).
    resume_id: str | None = Field(default=None, max_length=64)


class SelectResumeRequest(BaseModel):
    """Body for picking one of the owner's own resumes on a source."""

    resume_id: str = Field(min_length=1, max_length=64)


@router.post("/{source}/session", response_model=ApiResponse[CredentialView])
async def connect_session(
    source: str, payload: ConnectSessionRequest, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Connect a cookie-session source (hh_web / superjob) from a pasted curl."""
    if source == "hh_web":
        view = await _hh.import_session(current.user_id, payload.raw, payload.resume_id)
    elif source == "superjob":
        view = await _sj.import_session(current.user_id, payload.raw, payload.resume_id)
    else:
        raise BadRequestError(
            f"Unknown web-session source: {source}", code="unknown_web_session_source"
        )
    return ApiResponse[CredentialView].success(data=view)


@router.get("/superjob/resumes", response_model=ApiResponse[dict])
async def superjob_resumes(current: CurrentUserDep) -> ApiResponse[dict]:
    """The owner's own SuperJob resumes (id + position title) for a picker."""
    items = await _sj.list_resumes(current.user_id)
    return ApiResponse[dict].success(data={"items": items})


@router.post("/superjob/resumes/select", response_model=ApiResponse[CredentialView])
async def superjob_select_resume(
    payload: SelectResumeRequest, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Save a picked SuperJob resume id on the connected session."""
    view = await _sj.select_resume(current.user_id, payload.resume_id)
    return ApiResponse[CredentialView].success(data=view)


@router.get("/superjob/chats", response_model=ApiResponse[dict])
async def superjob_chats(current: CurrentUserDep) -> ApiResponse[dict]:
    """The owner's SuperJob employer chats (hh-compatible summaries)."""
    items = await _sj.list_chats(current.user_id)
    return ApiResponse[dict].success(data={"items": items})


@router.get("/superjob/chats/{chat_id}", response_model=ApiResponse[dict])
async def superjob_chat(chat_id: str, current: CurrentUserDep) -> ApiResponse[dict]:
    """One SuperJob chat's message thread (hh-compatible detail)."""
    return ApiResponse[dict].success(data=await _sj.get_chat(current.user_id, chat_id))


class SendMessageRequest(BaseModel):
    """Body for sending a message into a SuperJob chat."""

    text: str = Field(min_length=1, max_length=5000)


@router.post("/superjob/chats/{chat_id}/messages", response_model=ApiResponse[dict])
async def superjob_send_message(
    chat_id: str, payload: SendMessageRequest, current: CurrentUserDep
) -> ApiResponse[dict]:
    """Send a message into a SuperJob chat and return the refreshed thread."""
    detail = await _sj.send_message(current.user_id, chat_id, payload.text)
    return ApiResponse[dict].success(data=detail)
