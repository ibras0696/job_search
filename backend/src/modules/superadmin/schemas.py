"""Pydantic request/response schemas for the `superadmin` module.

Format validation only - moderation business rules live in `domain/moderation.py`
(CONVENTIONS §3). Reuses the ``UserStatus`` / ``UserRole`` enums from auth (DRY).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from src.modules.auth.models import UserRole, UserStatus


class AdminUserView(BaseModel):
    """Safe projection of a user for the admin moderation tables (TZ §11.3, §11.5)."""

    id: str
    email: str
    role: UserRole
    status: UserStatus
    display_name: str | None
    last_login_at: datetime | None
    created_at: datetime


class UserPage(BaseModel):
    """A paginated slice of users (TZ §11.3)."""

    items: list[AdminUserView]
    total: int
    limit: int
    offset: int


class ModerationReason(BaseModel):
    """Optional reason carried with a block action (TZ §11.1)."""

    reason: str | None = Field(default=None, max_length=1000)


class PlatformOverview(BaseModel):
    """Platform KPIs aggregated across all users (TZ §11, §12.4)."""

    total_users: int
    pending_users: int
    active_users: int
    blocked_users: int
    total_applications: int
