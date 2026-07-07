"""Pydantic request/response schemas for the `hh_web` module (CONVENTIONS §3).

Format validation only - business rules live in `domain/`.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ImportSessionRequest(BaseModel):
    """POST /hh-web/session body - a curl command copied from browser devtools."""

    raw: str = Field(min_length=10)
    # Own resume id (last segment of hh.ru/resume/<id>) - stored in credential
    # meta so search/autopilot can auto-apply via HhWebSourceConnector without
    # asking for it again on every apply.
    hh_resume_id: str | None = Field(default=None, max_length=64)


class HhResumeSummary(BaseModel):
    """One of the owner's own resumes on hh.ru (for picking an apply target)."""

    id: str
    title: str
    hash: str


class HhResumeListView(BaseModel):
    items: list[HhResumeSummary]


class SelectResumeRequest(BaseModel):
    """POST /hh-web/resumes/select body - pick one of the owner's own resumes."""

    resume_hash: str = Field(min_length=1, max_length=128)


class HhChatSummary(BaseModel):
    """One row of the chat list."""

    id: str
    title: str | None = None
    subtitle: str | None = None
    unread_count: int = 0
    last_message_text: str | None = None
    last_activity_time: str | None = None


class HhChatListView(BaseModel):
    items: list[HhChatSummary]


class HhChatMessage(BaseModel):
    id: str
    text: str
    creation_time: str | None = None
    author_name: str | None = None
    is_own: bool = False


class HhChatDetailView(BaseModel):
    id: str
    can_write: bool
    write_disabled_reason: str | None = None
    messages: list[HhChatMessage]


class SendMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class ApplyRequest(BaseModel):
    """POST /hh-web/applications/apply body."""

    vacancy_id: str = Field(min_length=1)
    resume_hash: str = Field(min_length=1)
    cover_letter: str | None = Field(default=None, max_length=4000)


class ApplyResultView(BaseModel):
    ok: bool
    needs_additional_info: bool = False
    detail: str | None = None
