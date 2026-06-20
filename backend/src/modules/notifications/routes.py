"""HTTP layer for the `notifications` module - routers only, no business logic.

WebSocket + in-app feed (TZ §13). Handlers parse the request, call the service,
and return ``ApiResponse[T]`` (CONVENTIONS §1). The WS endpoint authenticates the
socket, registers it with the ``ConnectionManager`` and keeps it open until the
client disconnects. See docs/api/notifications.md for the contract.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.auth.security import TOKEN_ACCESS, decode_token
from src.modules.notifications.schemas import NotificationView, UnreadCount
from src.modules.notifications.service import NotificationsService
from src.modules.notifications.ws import connection_manager

router = APIRouter(prefix="/notifications", tags=["notifications"])

_service = NotificationsService()


@router.get("", response_model=ApiResponse[list[NotificationView]])
async def list_notifications(
    current: CurrentUserDep,
    unread: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ApiResponse[list[NotificationView]]:
    """List the user's notifications, newest first, optionally unread-only (TZ §13)."""
    items = await _service.list_notifications(
        current.user_id, unread_only=unread, limit=limit, offset=offset
    )
    return ApiResponse[list[NotificationView]].success(data=items)


@router.get("/unread-count", response_model=ApiResponse[UnreadCount])
async def unread_count(current: CurrentUserDep) -> ApiResponse[UnreadCount]:
    """Number of unread notifications for the current user (badge count, TZ §13)."""
    count = await _service.unread_count(current.user_id)
    return ApiResponse[UnreadCount].success(data=UnreadCount(count=count))


@router.post("/read-all", response_model=ApiResponse[UnreadCount])
async def mark_all_read(current: CurrentUserDep) -> ApiResponse[UnreadCount]:
    """Mark every notification of the current user read; return the new unread count."""
    await _service.mark_all_read(current.user_id)
    return ApiResponse[UnreadCount].success(data=UnreadCount(count=0))


@router.post("/{notification_id}/read", response_model=ApiResponse[NotificationView])
async def mark_read(
    notification_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[NotificationView]:
    """Mark one owned notification read (TZ §13)."""
    view = await _service.mark_read(current.user_id, notification_id)
    return ApiResponse[NotificationView].success(data=view)


@router.websocket("/ws")
async def notifications_ws(websocket: WebSocket, token: str = Query(...)) -> None:
    """Live notification stream for one owner (TZ §13).

    Auth happens out-of-band via a ``token`` query param (WebSocket cannot carry
    an ``Authorization`` header through the browser API). On a bad token the
    socket is closed with policy-violation; otherwise it is registered with the
    ``ConnectionManager`` and held open until the client disconnects.
    """
    try:
        claims = decode_token(token, expected_type=TOKEN_ACCESS)
        owner_id = str(uuid.UUID(claims["sub"]))
    except Exception:
        await websocket.close(code=1008)
        return

    await connection_manager.connect(owner_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(owner_id, websocket)
