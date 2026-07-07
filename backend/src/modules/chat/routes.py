"""HTTP layer for the `chat` module - routers only, no business logic.

AI job-search assistant (TZ §7.5). Handlers parse the request, call the service,
and return ``ApiResponse[T]`` (CONVENTIONS §1). See docs/api/chat.md.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.chat.schemas import (
    ChatMessageView,
    ConversationSummary,
    ConversationView,
    PostMessageRequest,
    StartConversationRequest,
    UpdateConversationRequest,
)
from src.modules.chat.service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])

_service = ChatService()


@router.post("/conversations", response_model=ApiResponse[ConversationView])
async def start_conversation(
    payload: StartConversationRequest, current: CurrentUserDep
) -> ApiResponse[ConversationView]:
    """Start a new conversation with the assistant (TZ §7.5)."""
    view = await _service.start(current.user_id, payload)
    return ApiResponse[ConversationView].success(data=view)


@router.get("/conversations", response_model=ApiResponse[list[ConversationSummary]])
async def list_conversations(
    current: CurrentUserDep,
) -> ApiResponse[list[ConversationSummary]]:
    """List the current user's conversations (TZ §7.5)."""
    items = await _service.list_conversations(current.user_id)
    return ApiResponse[list[ConversationSummary]].success(data=items)


@router.get(
    "/conversations/{conversation_id}", response_model=ApiResponse[ConversationView]
)
async def get_conversation(
    conversation_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[ConversationView]:
    """Fetch one owned conversation with its ordered messages (TZ §7.5)."""
    view = await _service.get(current.user_id, conversation_id)
    return ApiResponse[ConversationView].success(data=view)


@router.patch(
    "/conversations/{conversation_id}", response_model=ApiResponse[ConversationView]
)
async def update_conversation(
    conversation_id: uuid.UUID,
    payload: UpdateConversationRequest,
    current: CurrentUserDep,
) -> ApiResponse[ConversationView]:
    """Update conversation title or resume context (TZ §7.5)."""
    view = await _service.update(current.user_id, conversation_id, payload)
    return ApiResponse[ConversationView].success(data=view)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[ChatMessageView],
)
async def post_message(
    conversation_id: uuid.UUID,
    payload: PostMessageRequest,
    current: CurrentUserDep,
) -> ApiResponse[ChatMessageView]:
    """Append a user message and return the persisted assistant reply (TZ §7.5)."""
    message = await _service.post_message(current.user_id, conversation_id, payload)
    return ApiResponse[ChatMessageView].success(data=message)


@router.delete(
    "/conversations/{conversation_id}", response_model=ApiResponse[dict]
)
async def delete_conversation(
    conversation_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[dict]:
    """Soft-delete an owned conversation (TZ §7.5)."""
    await _service.delete(current.user_id, conversation_id)
    return ApiResponse[dict].success(data={"deleted": True})
