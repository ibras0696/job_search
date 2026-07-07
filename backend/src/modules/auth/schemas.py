"""Pydantic request/response schemas for the `auth` module (CONVENTIONS §3).

Format validation only - business rules live in `domain/`.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from src.modules.auth.models import UserRole, UserStatus

# Lightweight email format check (CONVENTIONS §3: format validation in schema).
# Avoids pulling in the optional email-validator dependency.
_EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=_EMAIL_RE, max_length=320)]


class RegisterRequest(BaseModel):
    """POST /auth/register body (TZ §5.1)."""

    email: Email
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    """POST /auth/login body (TZ §5.1)."""

    email: Email
    password: str = Field(min_length=1, max_length=128)
    remember: bool = False


class RegisterResponse(BaseModel):
    """Registration result - account is pending moderation (TZ §5.1)."""

    user_id: str
    status: UserStatus


class UserView(BaseModel):
    """Public user projection for /auth/me (no secrets)."""

    id: str
    email: str
    role: UserRole
    status: UserStatus
    display_name: str | None = None


class TokenResponse(BaseModel):
    """Login/refresh result. Tokens are also set as http-only cookies (TZ §5.1)."""

    access_token: str
    token_type: str = "bearer"  # OAuth2 scheme label, not a secret
    user: UserView


class ChangePasswordRequest(BaseModel):
    """POST /auth/change-password body - verify old password, set new one."""

    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)
