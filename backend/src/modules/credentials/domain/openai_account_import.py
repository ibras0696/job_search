"""Parse OpenAI Account / Codex auth JSON (no I/O)."""

import base64
import json
from dataclasses import dataclass
from typing import Any

from src.common.exceptions import BadRequestError

_ACCESS_KEYS = ("access_token", "accessToken", "CODEX_ACCESS_TOKEN")
_SESSION_KEYS = ("session_token", "sessionToken")
_REFRESH_KEYS = ("refresh_token", "refreshToken")
_EXPIRES_KEYS = ("expires_at", "expiresAt", "expires")
_ACCOUNT_KEYS = ("account_id", "accountId", "chatgpt_account_id", "workspace_id")
_CODEX_CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"


@dataclass(slots=True)
class ParsedOpenAIAccount:
    access_token: str
    session_token: str | None = None
    refresh_token: str | None = None
    expires_at: str | None = None
    account_id: str | None = None

    def to_payload_meta(self) -> tuple[dict[str, str], dict[str, str]]:
        payload = {"access_token": self.access_token}
        if self.session_token:
            payload["session_token"] = self.session_token
        if self.refresh_token:
            payload["refresh_token"] = self.refresh_token
        if self.expires_at:
            payload["expires_at"] = self.expires_at
        meta = {"token_source": "account_json"}
        if self.account_id:
            meta["account_id"] = self.account_id
        return payload, meta


def parse_openai_account_json(raw: str) -> ParsedOpenAIAccount:
    """Extract Codex/ChatGPT account tokens from a raw token or JSON blob."""
    stripped = raw.strip()
    if stripped and not stripped.startswith(("{", "[")):
        return ParsedOpenAIAccount(access_token=stripped)
    try:
        data = json.loads(stripped)
    except (json.JSONDecodeError, TypeError) as exc:
        raise BadRequestError("Not valid OpenAI account JSON.", code="invalid_json") from exc
    flat = _flatten(data)
    access_token = _first(flat, _ACCESS_KEYS)
    if not access_token:
        raise BadRequestError(
            "Could not find access_token in the OpenAI account JSON.",
            code="openai_account_token_not_found",
        )
    if access_token.startswith("sk-"):
        raise BadRequestError(
            "This is an API key. Use API Key / API Key JSON instead.",
            code="openai_account_token_invalid",
        )
    refresh_token = _first(flat, _REFRESH_KEYS)
    client_id = _jwt_payload(access_token).get("client_id")
    if client_id and client_id != _CODEX_CLIENT_ID and not refresh_token:
        raise BadRequestError(
            "This JSON is a ChatGPT web session, not Codex/OpenAI Account OAuth. "
            "Use OpenAI login to connect the account.",
            code="openai_account_token_invalid",
        )
    return ParsedOpenAIAccount(
        access_token=access_token,
        session_token=_first(flat, _SESSION_KEYS),
        refresh_token=refresh_token,
        expires_at=_first(flat, _EXPIRES_KEYS),
        account_id=_account_id(data, flat, access_token),
    )


def _first(data: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, (int, float)):
            return str(value)
    return None


def _flatten(raw: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if not isinstance(item, (dict, list)):
                    out.setdefault(key, item)
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(raw)
    return out


def _account_id(raw: Any, flat: dict[str, Any], access_token: str) -> str | None:
    direct = _first(flat, _ACCOUNT_KEYS)
    if direct:
        return direct
    if isinstance(raw, dict):
        account = raw.get("account")
        if isinstance(account, dict):
            account_id = account.get("id")
            if isinstance(account_id, str) and account_id.strip():
                return account_id.strip()
    return _account_id_from_jwt(access_token)


def _account_id_from_jwt(token: str) -> str | None:
    data = _jwt_payload(token)
    auth_claim = data.get("https://api.openai.com/auth")
    if isinstance(auth_claim, dict):
        account_id = auth_claim.get("chatgpt_account_id")
        if isinstance(account_id, str) and account_id.strip():
            return account_id.strip()
    return None


def _jwt_payload(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) < 2:
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(payload.encode()).decode())
    except (ValueError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}
