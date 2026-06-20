"""Repository for the `chat` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.modules.chat.models import ChatConversation, ChatMessage

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class ChatRepository:
    """All DB access for chat conversations and messages (owner-scoped)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_conversation(self, conversation: ChatConversation) -> ChatConversation:
        self.session.add(conversation)
        await self.session.flush()
        return conversation

    async def add_message(self, message: ChatMessage) -> ChatMessage:
        self.session.add(message)
        await self.session.flush()
        return message

    async def list_for_owner(self, owner_id: uuid.UUID) -> Sequence[ChatConversation]:
        result = await self.session.execute(
            select(ChatConversation)
            .where(
                ChatConversation.owner_id == owner_id,
                ChatConversation.is_deleted.is_(False),
            )
            .order_by(ChatConversation.created_at.desc())
        )
        return result.scalars().all()

    async def get_owned(
        self, conversation_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ChatConversation | None:
        result = await self.session.execute(
            select(ChatConversation).where(
                ChatConversation.id == conversation_id,
                ChatConversation.owner_id == owner_id,
                ChatConversation.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_messages(self, conversation_id: uuid.UUID) -> Sequence[ChatMessage]:
        result = await self.session.execute(
            select(ChatMessage)
            .where(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.is_deleted.is_(False),
            )
            .order_by(ChatMessage.created_at.asc())
        )
        return result.scalars().all()

    async def count_messages(self, conversation_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(ChatMessage)
            .where(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.is_deleted.is_(False),
            )
        )
        return int(result.scalar_one())
