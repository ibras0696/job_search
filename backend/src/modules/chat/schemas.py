"""Pydantic request/response schemas for the `chat` module.

Format validation only - business rules live in `domain/` (CONVENTIONS §3).
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class StartConversationRequest(BaseModel):
    """POST /chat/conversations body (TZ §7.5)."""

    title: str = Field(min_length=1, max_length=255)
    resume_id: uuid.UUID | None = None


class PostMessageRequest(BaseModel):
    """POST /chat/conversations/{id}/messages body (TZ §7.5)."""

    content: str = Field(min_length=1)


class UpdateConversationRequest(BaseModel):
    """PATCH /chat/conversations/{id} body (TZ §7.5)."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    resume_id: uuid.UUID | None = None
    clear_resume: bool = False  # if True, detach resume even if resume_id not given


class ChatMessageView(BaseModel):
    """A single message projection (TZ §7.5)."""

    id: str
    role: str
    content: str


class ConversationSummary(BaseModel):
    """Compact projection for the conversations list (TZ §7.5)."""

    id: str
    title: str
    message_count: int
    resume_id: str | None


class ConversationView(BaseModel):
    """Full conversation projection with its ordered messages (TZ §7.5)."""

    id: str
    title: str
    resume_id: str | None
    messages: list[ChatMessageView]
