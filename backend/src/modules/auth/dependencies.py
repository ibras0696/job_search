"""Shared auth dependencies (TZ §3, §5.1, CONVENTIONS §3).

Extracts identity from a Bearer header *or* http-only cookie, exposes
``CurrentUser``, and provides ``require_roles`` + an active-status gate as
FastAPI dependency factories.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from src.common.exceptions import ForbiddenError, UnauthorizedError
from src.config import settings
from src.modules.auth.models import UserRole
from src.modules.auth.security import TOKEN_ACCESS, decode_token


@dataclass(slots=True)
class CurrentUser:
    """Identity extracted from a verified access token (TZ §5.1)."""

    user_id: uuid.UUID
    role: UserRole


def _extract_token(request: Request) -> str:
    """Read the access token from ``Authorization: Bearer`` or the cookie."""
    header = request.headers.get("Authorization")
    if header and header.lower().startswith("bearer "):
        return header[7:].strip()
    cookie = request.cookies.get(settings.auth_access_cookie_name)
    if cookie:
        return cookie
    raise UnauthorizedError("Authentication required.", code="not_authenticated")


def get_current_user(request: Request) -> CurrentUser:
    """FastAPI dependency: resolve the authenticated user from the request."""
    claims = decode_token(_extract_token(request), expected_type=TOKEN_ACCESS)
    try:
        user_id = uuid.UUID(claims["sub"])
        role = UserRole(claims["role"])
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Malformed token.", code="invalid_token") from exc
    return CurrentUser(user_id=user_id, role=role)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    """Dependency factory: allow only the listed roles (TZ §3)."""

    def _dep(user: CurrentUserDep) -> CurrentUser:
        if user.role not in roles:
            raise ForbiddenError("Insufficient permissions.", code="forbidden")
        return user

    return _dep
