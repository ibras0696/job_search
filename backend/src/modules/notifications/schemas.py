"""Pydantic request/response schemas for the `notifications` module.

Format validation only - business rules live in `domain/` (CONVENTIONS §3).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from src.modules.notifications.models import NotificationType


class NotificationView(BaseModel):
    """Safe projection of one notification returned to its owner (TZ §13)."""

    id: str
    type: NotificationType
    title: str
    body: str
    payload: dict
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    """GET /notifications/unread-count payload."""

    count: int
