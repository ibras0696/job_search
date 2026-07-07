"""Application service for the `auth` module - use-case orchestration (CONVENTIONS §1).

Coordinates domain rules + repository + security helpers inside a UnitOfWork.
One business op = one commit. No SQL and no pure business rules here.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from src.common.exceptions import BadRequestError, ConflictError, UnauthorizedError
from src.config import settings
from src.infrastructure.uow import UnitOfWork
from src.modules.auth.domain import rules
from src.modules.auth.models import User, UserStatus
from src.modules.auth.repository import AuthRepository
from src.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserView,
)
from src.modules.auth.security import (
    TOKEN_REFRESH,
    decode_token,
    hash_password,
    make_access_token,
    make_refresh_token,
    verify_password,
)


@dataclass(slots=True)
class IssuedSession:
    """Tokens + the refresh TTL the route uses to set cookies (TZ §5.1)."""

    tokens: TokenResponse
    refresh_token: str
    refresh_ttl: int
    remember: bool


def _view(user: User) -> UserView:
    return UserView(
        id=str(user.id),
        email=user.email,
        role=user.role,
        status=user.status,
        display_name=user.display_name,
    )


class AuthService:
    """Use-cases: register (moderated), login, refresh, me, change password."""

    async def register(self, payload: RegisterRequest) -> RegisterResponse:
        """Create a ``pending`` user + moderation request (TZ §5.1)."""
        async with UnitOfWork() as uow:
            repo = AuthRepository(uow.session)
            if await repo.get_user_by_email(payload.email) is not None:
                raise ConflictError("Email already registered.", code=rules.CODE_EMAIL_TAKEN)
            user = User(
                email=payload.email,
                password_hash=hash_password(payload.password),
                status=UserStatus.PENDING,
                display_name=payload.display_name,
            )
            await repo.create_registration(user=user)
            return RegisterResponse(user_id=str(user.id), status=user.status)

    async def login(self, payload: LoginRequest) -> IssuedSession:
        """Authenticate + gate by status, then issue access/refresh (TZ §5.1)."""
        async with UnitOfWork() as uow:
            repo = AuthRepository(uow.session)
            user = await repo.get_user_by_email(payload.email)
            if user is None or not verify_password(payload.password, user.password_hash):
                raise UnauthorizedError(
                    "Invalid email or password.", code=rules.CODE_INVALID_CREDENTIALS
                )
            rules.assert_can_login(user.status)
            await repo.touch_last_login(user)
            return self._issue(user, remember=payload.remember)

    async def refresh(self, refresh_token: str) -> IssuedSession:
        """Rotate access (and refresh) from a valid refresh token (TZ §5.1)."""
        claims = decode_token(refresh_token, expected_type=TOKEN_REFRESH)
        user_id = uuid.UUID(claims["sub"])
        async with UnitOfWork() as uow:
            user = await AuthRepository(uow.session).get_user_by_id(user_id)
            if user is None:
                raise UnauthorizedError("Unknown account.", code="invalid_token")
            rules.assert_can_login(user.status)
            # Refresh keeps the original lifetime class encoded in the token's exp.
            remember = self._is_remember(claims)
            return self._issue(user, remember=remember)

    async def me(self, user_id: uuid.UUID) -> UserView:
        """Return the current user projection (TZ §5.1)."""
        async with UnitOfWork() as uow:
            user = await AuthRepository(uow.session).get_user_by_id(user_id)
            if user is None:
                raise UnauthorizedError("Unknown account.", code="invalid_token")
            return _view(user)

    async def change_password(
        self, user_id: uuid.UUID, payload: ChangePasswordRequest
    ) -> None:
        """Verify the current password and replace it with the new one."""
        async with UnitOfWork() as uow:
            user = await AuthRepository(uow.session).get_user_by_id(user_id)
            if user is None:
                raise UnauthorizedError("Unknown account.", code="invalid_token")
            if not verify_password(payload.current_password, user.password_hash):
                raise BadRequestError(
                    "Текущий пароль неверный.", code="wrong_current_password"
                )
            user.password_hash = hash_password(payload.new_password)
            await uow.session.flush()

    def _issue(self, user: User, *, remember: bool) -> IssuedSession:
        ttl = rules.select_refresh_ttl(
            remember,
            short_ttl=settings.jwt_refresh_ttl,
            remember_ttl=settings.jwt_refresh_ttl_remember,
        )
        access = make_access_token(user_id=str(user.id), role=user.role.value)
        refresh = make_refresh_token(user_id=str(user.id), ttl_seconds=ttl)
        tokens = TokenResponse(access_token=access, user=_view(user))
        return IssuedSession(tokens=tokens, refresh_token=refresh, refresh_ttl=ttl, remember=remember)

    @staticmethod
    def _is_remember(claims: dict) -> bool:
        """Infer remember-me from the refresh token's remaining lifetime."""
        lifetime = int(claims.get("exp", 0)) - int(claims.get("iat", 0))
        # If the original lifetime exceeds the short TTL it was a remember-me token.
        return lifetime > settings.jwt_refresh_ttl
