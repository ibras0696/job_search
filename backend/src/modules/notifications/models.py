"""ORM models for the `notifications` module (TZ §6, §13). Extend `BaseDBModel`.

A persisted in-app notification: owner-scoped, typed, with a free-form JSON
payload carrying event context (e.g. application id, stage). The in-app feed
reads these rows; the WebSocket layer pushes the same shape in real time.
"""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class NotificationType(enum.StrEnum):
    """Notification event kinds (TZ §13).

    Mirrors the event taxonomy: moderation, funnel changes, finished AI tasks
    and system alerts. New kinds are added here, never invented at call sites.
    """

    MODERATION_NEW = "moderation.new"
    MODERATION_DECIDED = "moderation.decided"
    APPLICATION_STATUS_CHANGED = "application.status_changed"
    AI_TASK_DONE = "ai.task_done"
    SYSTEM_ALERT = "system.alert"


class Notification(BaseDBModel):
    """An in-app notification row - owner-scoped (TZ §13)."""

    __tablename__ = "notification"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    type: Mapped[NotificationType] = mapped_column(
        SAEnum(
            NotificationType,
            name="notification_type",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
