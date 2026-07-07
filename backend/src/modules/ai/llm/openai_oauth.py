"""Sign in with ChatGPT - Codex/OpenClaw-compatible device flow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from src.common.exceptions import BadRequestError

# Public Codex OAuth client (used by Codex CLI / openclaw for "Sign in with ChatGPT").
CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"
ISSUER = "https://auth.openai.com"
DEVICE_CODE_URL = f"{ISSUER}/api/accounts/deviceauth/usercode"
DEVICE_TOKEN_URL = f"{ISSUER}/api/accounts/deviceauth/token"
DEVICE_CALLBACK_URL = f"{ISSUER}/deviceauth/callback"
DEVICE_VERIFY_URL = f"{ISSUER}/codex/device"
TOKEN_URL = f"{ISSUER}/oauth/token"
_TIMEOUT = 20.0


@dataclass(slots=True)
class DeviceLogin:
    """What the user needs to approve a device login in their browser."""

    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str | None
    interval: int
    expires_in: int


@dataclass(slots=True)
class OAuthTokens:
    """Tokens held for a connected ChatGPT account."""

    access_token: str
    refresh_token: str | None
    expires_in: int | None
    id_token: str | None = None


async def start_device_login(*, client: httpx.AsyncClient | None = None) -> DeviceLogin:
    """Begin the device-code flow; returns the code + URL to show the user."""
    data = await _post_json(DEVICE_CODE_URL, {"client_id": CLIENT_ID}, client=client)
    device_auth_id = data.get("device_auth_id")
    user_code = data.get("user_code") or data.get("usercode")
    if not isinstance(device_auth_id, str) or not isinstance(user_code, str):
        raise BadRequestError(
            "OpenAI device code response was missing the device code.",
            code="openai_oauth_failed",
        )
    return DeviceLogin(
        device_code=device_auth_id,
        user_code=user_code,
        verification_uri=DEVICE_VERIFY_URL,
        verification_uri_complete=None,
        interval=int(data.get("interval", 5)),
        expires_in=int(data.get("expires_in", 900)),
    )


async def poll_token(
    device_code: str, user_code: str, *, client: httpx.AsyncClient | None = None
) -> OAuthTokens | None:
    """Poll once for tokens. Returns ``None`` while the user has not approved yet."""
    auth = await _post_json(
        DEVICE_TOKEN_URL,
        {"device_auth_id": device_code, "user_code": user_code},
        client=client,
        allow_pending=True,
    )
    if auth is None:
        return None
    authorization_code = auth.get("authorization_code")
    code_verifier = auth.get("code_verifier")
    if not isinstance(authorization_code, str) or not isinstance(code_verifier, str):
        raise BadRequestError(
            "OpenAI device authorization response was missing the exchange code.",
            code="openai_oauth_failed",
        )
    data = await _post_form(
        TOKEN_URL,
        {
            "grant_type": "authorization_code",
            "code": authorization_code,
            "redirect_uri": DEVICE_CALLBACK_URL,
            "client_id": CLIENT_ID,
            "code_verifier": code_verifier,
        },
        client=client,
    )
    return _tokens(data)


async def refresh_tokens(refresh_token: str, *, client: httpx.AsyncClient | None = None) -> OAuthTokens:
    """Exchange a refresh token for a fresh access token."""
    payload = {
        "client_id": CLIENT_ID,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }
    data = await _post_form(TOKEN_URL, payload, client=client)
    return _tokens(data, fallback_refresh=refresh_token)


def _tokens(data: dict[str, Any], *, fallback_refresh: str | None = None) -> OAuthTokens:
    return OAuthTokens(
        access_token=data["access_token"],
        refresh_token=data.get("refresh_token") or fallback_refresh,
        expires_in=data.get("expires_in"),
        id_token=data.get("id_token"),
    )


async def _post_json(
    url: str,
    payload: dict[str, str],
    *,
    client: httpx.AsyncClient | None = None,
    allow_pending: bool = False,
) -> dict[str, Any] | None:
    return await _post(
        url,
        json=payload,
        headers=_headers("application/json"),
        client=client,
        allow_pending=allow_pending,
    )


async def _post_form(
    url: str,
    payload: dict[str, str],
    *,
    client: httpx.AsyncClient | None = None,
    allow_pending: bool = False,
) -> dict[str, Any] | None:
    return await _post(
        url,
        data=payload,
        headers=_headers("application/x-www-form-urlencoded"),
        client=client,
        allow_pending=allow_pending,
    )


async def _post(
    url: str,
    *,
    headers: dict[str, str],
    json: dict[str, str] | None = None,
    data: dict[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
    allow_pending: bool = False,
) -> dict[str, Any] | None:
    owns = client is None
    http = client or httpx.AsyncClient(timeout=_TIMEOUT)
    try:
        response = await http.post(url, json=json, data=data, headers=headers)
    finally:
        if owns:
            await http.aclose()
    body = _safe_json(response)
    if allow_pending and response.status_code in (403, 404):
        return None
    if response.status_code >= 400:
        error = (body or {}).get("error")
        if allow_pending and error in {"authorization_pending", "slow_down"}:
            return None
        raise BadRequestError(
            f"OpenAI OAuth request failed: {error or response.status_code}.",
            code="openai_oauth_failed",
        )
    return body or {}


def _headers(content_type: str) -> dict[str, str]:
    return {
        "Content-Type": content_type,
        "originator": "openclaw",
        "User-Agent": "openclaw",
    }


def _safe_json(response: httpx.Response) -> dict[str, Any] | None:
    try:
        return response.json()
    except ValueError:
        return None
