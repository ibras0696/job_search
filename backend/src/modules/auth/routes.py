"""HTTP layer for the `auth` module - routers only, no business logic (TZ §5.1).

Handlers stay thin: parse, call the service, set/clear cookies, return
``ApiResponse[T]``. See docs/api/auth.md for the contract.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from src.common.exceptions import UnauthorizedError
from src.common.schemas import ApiResponse
from src.config import settings
from src.modules.auth.dependencies import CurrentUserDep  # noqa: TC001 - FastAPI resolves this annotation at runtime
from src.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserView,
)
from src.modules.auth.service import AuthService, IssuedSession

router = APIRouter(prefix="/auth", tags=["auth"])

_REFRESH_COOKIE = "jp_refresh"  # cookie name, not a secret
_service = AuthService()


def _set_session_cookies(response: Response, session: IssuedSession) -> None:
    """Set http-only access + refresh cookies (TZ §5.1).

    remember=True → persistent cookie (Max-Age). remember=False → session cookie
    (no Max-Age, dies with the browser).
    """
    access_max_age = settings.jwt_access_ttl if session.remember else None
    refresh_max_age = session.refresh_ttl if session.remember else None
    secure = settings.is_prod
    response.set_cookie(
        settings.auth_access_cookie_name,
        session.tokens.access_token,
        max_age=access_max_age,
        httponly=True,
        samesite="lax",
        secure=secure,
        path="/",
    )
    response.set_cookie(
        _REFRESH_COOKIE,
        session.refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        samesite="lax",
        secure=secure,
        path="/api/v1/auth",
    )


@router.post("/register", response_model=ApiResponse[RegisterResponse])
async def register(payload: RegisterRequest) -> ApiResponse[RegisterResponse]:
    """Register a new account; it starts ``pending`` moderation (TZ §5.1)."""
    result = await _service.register(payload)
    return ApiResponse[RegisterResponse].success(data=result)


@router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(payload: LoginRequest, response: Response) -> ApiResponse[TokenResponse]:
    """Authenticate and issue access+refresh; pending/blocked → 403 (TZ §5.1)."""
    session = await _service.login(payload)
    _set_session_cookies(response, session)
    return ApiResponse[TokenResponse].success(data=session.tokens)


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh(request: Request, response: Response) -> ApiResponse[TokenResponse]:
    """Rotate the access token from the refresh cookie (TZ §5.1)."""
    token = request.cookies.get(_REFRESH_COOKIE)
    if not token:
        raise UnauthorizedError("Missing refresh token.", code="not_authenticated")
    session = await _service.refresh(token)
    _set_session_cookies(response, session)
    return ApiResponse[TokenResponse].success(data=session.tokens)


@router.post("/logout", response_model=ApiResponse[dict])
async def logout(response: Response) -> ApiResponse[dict]:
    """Clear the auth cookies (TZ §5.1)."""
    response.delete_cookie(settings.auth_access_cookie_name, path="/")
    response.delete_cookie(_REFRESH_COOKIE, path="/api/v1/auth")
    return ApiResponse[dict].success(data={"logged_out": True})


@router.get("/me", response_model=ApiResponse[UserView])
async def me(current: CurrentUserDep) -> ApiResponse[UserView]:
    """Return the authenticated user + status (TZ §5.1)."""
    view = await _service.me(current.user_id)
    return ApiResponse[UserView].success(data=view)


@router.post("/change-password", response_model=ApiResponse[dict])
async def change_password(
    payload: ChangePasswordRequest, current: CurrentUserDep
) -> ApiResponse[dict]:
    """Change the current user's password after verifying the old one."""
    await _service.change_password(current.user_id, payload)
    return ApiResponse[dict].success(data={"changed": True})
