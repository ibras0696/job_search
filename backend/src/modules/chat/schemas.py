"""Pydantic request/response schemas for the `chat` module.

Format validation only - business rules live in `domain/` (CONVENTIONS §3).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class StartConversationRequest(BaseModel):
    """POST /chat/conversations body (TZ §7.5)."""

    title: str = Field(min_length=1, max_length=255)


class PostMessageRequest(BaseModel):
    """POST /chat/conversations/{id}/messages body (TZ §7.5)."""

    content: str = Field(min_length=1)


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


class ConversationView(BaseModel):
    """Full conversation projection with its ordered messages (TZ §7.5)."""

    id: str
    title: str
    messages: list[ChatMessageView]
