"""ORM models for the `chat` module (TZ §7.5, §6). Extend `BaseDBModel`.

A chat is owner-scoped: a ``ChatConversation`` groups an ordered stream of
``ChatMessage`` rows (role user|assistant). Both inherit soft-delete, so a
conversation can be hidden without losing its history.
"""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class ChatRole(enum.StrEnum):
    """Who authored a message in a conversation (TZ §7.5)."""

    USER = "user"
    ASSISTANT = "assistant"


class ChatConversation(BaseDBModel):
    """An owner-scoped conversation with the job-search assistant (TZ §7.5)."""

    __tablename__ = "chat_conversation"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("resume.id"), nullable=True
    )


class ChatMessage(BaseDBModel):
    """A single turn in a conversation, ordered by ``created_at`` (TZ §7.5)."""

    __tablename__ = "chat_message"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("chat_conversation.id"),
        index=True,
        nullable=False,
    )
    role: Mapped[ChatRole] = mapped_column(
        SAEnum(
            ChatRole,
            name="chat_role",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
