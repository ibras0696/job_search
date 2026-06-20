"""Application service for the `notifications` module - use-case orchestration.

Coordinates the repository, the WebSocket broadcaster (DIP) and the email sender
(adapter, OCP) inside a UnitOfWork (CONVENTIONS §1). One business op = one commit.
No SQL and no pure business rules live here.

``notify`` is the public use-case other modules call (e.g. when an application
changes stage): it persists the notification AND pushes it to live sockets, with
optional email fan-out. It is importable but intentionally not yet wired into
other modules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.notifications.email import EmailMessage, EmailSender, get_default_sender
from src.modules.notifications.models import Notification, NotificationType
from src.modules.notifications.repository import NotificationsRepository
from src.modules.notifications.schemas import NotificationView
from src.modules.notifications.ws import Broadcaster, connection_manager

if TYPE_CHECKING:
    import uuid
    from collections.abc import Mapping


def _view(row: Notification) -> NotificationView:
    return NotificationView(
        id=str(row.id),
        type=row.type,
        title=row.title,
        body=row.body,
        payload=dict(row.payload),
        is_read=row.is_read,
        created_at=row.created_at,
    )


class NotificationsService:
    """Use-cases: notify / list / mark-read / mark-all-read / unread-count.

    Dependencies are injected as abstractions (``Broadcaster``, ``EmailSender``)
    so the WS layer and email delivery are swappable and fakeable in tests (DIP).
    """

    def __init__(
        self,
        broadcaster: Broadcaster | None = None,
        email_sender: EmailSender | None = None,
    ) -> None:
        self._broadcaster: Broadcaster = broadcaster or connection_manager
        self._email_sender: EmailSender = email_sender or get_default_sender()

    async def notify(
        self,
        owner_id: uuid.UUID,
        notification_type: NotificationType,
        title: str,
        body: str = "",
        payload: Mapping | None = None,
        *,
        email: bool = False,
    ) -> NotificationView:
        """Persist a notification and push it to the owner's live sockets.

        Other modules call this when an event occurs. The DB write commits inside
        the UoW; the real-time push and optional email happen after the commit so
        a delivery failure never rolls back the persisted record.
        """
        async with UnitOfWork() as uow:
            row = Notification(
                owner_id=owner_id,
                type=notification_type,
                title=title,
                body=body,
                payload=dict(payload or {}),
                is_read=False,
            )
            await NotificationsRepository(uow.session).add(row)
            view = _view(row)

        await self._broadcaster.send_to_owner(str(owner_id), view.model_dump(mode="json"))
        if email:
            await self._email_sender.send(EmailMessage(to=str(owner_id), subject=title, body=body))
        return view

    async def list_notifications(
        self,
        owner_id: uuid.UUID,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[NotificationView]:
        async with UnitOfWork() as uow:
            rows = await NotificationsRepository(uow.session).list_for_owner(
                owner_id, unread_only=unread_only, limit=limit, offset=offset
            )
            return [_view(r) for r in rows]

    async def mark_read(self, owner_id: uuid.UUID, notification_id: uuid.UUID) -> NotificationView:
        async with UnitOfWork() as uow:
            repo = NotificationsRepository(uow.session)
            row = await repo.get_owned(notification_id, owner_id)
            if row is None:
                raise NotFoundError("Notification not found.", code="notification_not_found")
            row.is_read = True
            await uow.session.flush()
            return _view(row)

    async def mark_all_read(self, owner_id: uuid.UUID) -> int:
        """Mark all of the owner's notifications read; return how many changed."""
        async with UnitOfWork() as uow:
            return await NotificationsRepository(uow.session).mark_all_read(owner_id)

    async def unread_count(self, owner_id: uuid.UUID) -> int:
        async with UnitOfWork() as uow:
            return await NotificationsRepository(uow.session).unread_count(owner_id)
