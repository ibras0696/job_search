"""Application service for the `chat` module - use-case orchestration.

Coordinates domain rules, the repository and the assistant adapter inside a
UnitOfWork (CONVENTIONS §1). One business op = one commit. No SQL, no pure rules.
Reuses ``resolve_llm_credential`` (shared decryption) rather than re-reading the
owner's provider key (DRY).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.chat.assistant import generate_reply
from src.modules.chat.domain import rules
from src.modules.chat.models import ChatConversation, ChatMessage, ChatRole
from src.modules.chat.repository import ChatRepository
from src.modules.chat.schemas import (
    ChatMessageView,
    ConversationSummary,
    ConversationView,
    PostMessageRequest,
    StartConversationRequest,
    UpdateConversationRequest,
)
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.repository import ResumesRepository

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence


def _message_view(message: ChatMessage) -> ChatMessageView:
    return ChatMessageView(id=str(message.id), role=str(message.role), content=message.content)


def _conversation_view(
    conversation: ChatConversation, messages: Sequence[ChatMessage]
) -> ConversationView:
    return ConversationView(
        id=str(conversation.id),
        title=conversation.title,
        resume_id=str(conversation.resume_id) if conversation.resume_id else None,
        messages=[_message_view(m) for m in messages],
    )


class ChatService:
    """Use-cases: start / list / get / post-message / update / delete conversations."""

    async def start(
        self, owner_id: uuid.UUID, payload: StartConversationRequest
    ) -> ConversationView:
        """Create an empty conversation owned by the user (TZ §7.5)."""
        async with UnitOfWork() as uow:
            conversation = ChatConversation(
                owner_id=owner_id,
                title=payload.title,
                resume_id=payload.resume_id,
            )
            await ChatRepository(uow.session).add_conversation(conversation)
            return _conversation_view(conversation, [])

    async def list_conversations(self, owner_id: uuid.UUID) -> list[ConversationSummary]:
        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            rows = await repo.list_for_owner(owner_id)
            return [
                ConversationSummary(
                    id=str(row.id),
                    title=row.title,
                    message_count=await repo.count_messages(row.id),
                    resume_id=str(row.resume_id) if row.resume_id else None,
                )
                for row in rows
            ]

    async def get(
        self, owner_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> ConversationView:
        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            conversation = await self._require_conversation(repo, conversation_id, owner_id)
            messages = await repo.list_messages(conversation_id)
            return _conversation_view(conversation, messages)

    async def update(
        self,
        owner_id: uuid.UUID,
        conversation_id: uuid.UUID,
        payload: UpdateConversationRequest,
    ) -> ConversationView:
        """Update conversation title and/or resume context (TZ §7.5)."""
        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            conversation = await self._require_conversation(repo, conversation_id, owner_id)
            if payload.title is not None:
                conversation.title = payload.title
            if payload.resume_id is not None:
                conversation.resume_id = payload.resume_id
            elif payload.clear_resume:
                conversation.resume_id = None
            messages = await repo.list_messages(conversation_id)
            return _conversation_view(conversation, messages)

    async def post_message(
        self,
        owner_id: uuid.UUID,
        conversation_id: uuid.UUID,
        payload: PostMessageRequest,
    ) -> ChatMessageView:
        """Append a user message, generate and persist the assistant reply.

        Two business ops, not one: the user turn is committed on its own first,
        so a user's typed message survives even if the LLM call fails right
        after (e.g. no credential configured) - only the assistant turn is at
        risk of not landing. When the conversation has a ``resume_id`` the
        resume text is loaded and forwarded to ``generate_reply`` as
        ``resume_context``.
        """
        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            conversation = await self._require_conversation(repo, conversation_id, owner_id)
            user_message = ChatMessage(
                conversation_id=conversation_id,
                role=ChatRole.USER,
                content=payload.content,
            )
            await repo.add_message(user_message)
            resume_id = conversation.resume_id

        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            history = rules.to_history(await repo.list_messages(conversation_id))
            cred = await resolve_llm_credential(uow.session, owner_id)

            resume_context: str | None = None
            if resume_id is not None:
                resume = await ResumesRepository(uow.session).get_owned(resume_id, owner_id)
                if resume is not None:
                    resume_context = resume.raw_text or None

            reply = await generate_reply(
                history=history,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
                resume_context=resume_context,
            )
            assistant_message = ChatMessage(
                conversation_id=conversation_id,
                role=ChatRole.ASSISTANT,
                content=reply.text,
            )
            await repo.add_message(assistant_message)
            return _message_view(assistant_message)

    async def delete(self, owner_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        """Soft-delete an owned conversation (TZ §7.5)."""
        async with UnitOfWork() as uow:
            repo = ChatRepository(uow.session)
            conversation = await self._require_conversation(repo, conversation_id, owner_id)
            conversation.soft_delete()

    async def _require_conversation(
        self, repo: ChatRepository, conversation_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ChatConversation:
        conversation = await repo.get_owned(conversation_id, owner_id)
        if conversation is None:
            raise NotFoundError(
                "Conversation not found.", code="chat_conversation_not_found"
            )
        return conversation
