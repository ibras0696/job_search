"""Pydantic request/response schemas for the `users` module (TZ §5.2)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.modules.auth.models import UserRole, UserStatus


class ProfileView(BaseModel):
    """GET /users/me projection."""

    id: str
    email: str
    role: UserRole
    status: UserStatus
    display_name: str | None = None


class ProfileUpdate(BaseModel):
    """PATCH /users/me body (profile only - never role/status)."""

    display_name: str | None = Field(default=None, max_length=255)


class StatusView(BaseModel):
    """GET /users/me/status projection."""

    status: UserStatus
