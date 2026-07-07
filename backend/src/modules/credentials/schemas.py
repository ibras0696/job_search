"""Pydantic request/response schemas for the `credentials` module (CONVENTIONS §3).

Format validation only - business rules live in `domain/`. Secrets are never
echoed back: responses carry only ``last4`` + validity (TZ §5.3).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.modules.credentials.models import CredentialKind


class CredentialCreate(BaseModel):
    """POST /credentials body (TZ §5.3)."""

    kind: CredentialKind
    provider: str = Field(min_length=1, max_length=64)
    auth_type: str = Field(default="api_key", max_length=32)
    # payload holds the secret (api_key) + meta hints (base_url, model, scopes).
    payload: dict[str, str] = Field(default_factory=dict)
    meta: dict[str, str] = Field(default_factory=dict)
    is_default: bool = False


class CredentialUpdate(BaseModel):
    """PATCH /credentials/{id} body - partial; rotating the secret re-encrypts."""

    payload: dict[str, str] | None = None
    meta: dict[str, str] | None = None
    is_default: bool | None = None


class CredentialView(BaseModel):
    """Safe projection - masked tail only, never the plaintext (TZ §5.3, §10)."""

    id: str
    kind: CredentialKind
    provider: str
    auth_type: str
    masked: str  # ••••last4
    is_valid: bool
    is_default: bool
    meta: dict


class CredentialTestResult(BaseModel):
    """POST /credentials/{id}/test result (TZ §5.3, §24.2)."""

    id: str
    is_valid: bool
    detail: str | None = None


class PlatformAiProviderCreate(BaseModel):
    """POST /superadmin/ai-providers body - a platform-wide AI key."""

    provider: str = Field(min_length=1, max_length=64)
    auth_type: str = Field(default="api_key", max_length=32)
    label: str = Field(min_length=1, max_length=120)
    # payload holds the secret (api_key); meta carries base_url/model/agent_id/org.
    payload: dict[str, str] = Field(default_factory=dict)
    meta: dict[str, str] = Field(default_factory=dict)
    enabled: bool = True
    is_default: bool = False


class PlatformAiProviderUpdate(BaseModel):
    """PATCH /superadmin/ai-providers/{id} body - partial."""

    label: str | None = Field(default=None, min_length=1, max_length=120)
    auth_type: str | None = Field(default=None, max_length=32)
    payload: dict[str, str] | None = None
    meta: dict[str, str] | None = None
    enabled: bool | None = None
    is_default: bool | None = None


class PlatformAiProviderView(BaseModel):
    """Safe projection - masked tail only, never the plaintext."""

    id: str
    provider: str
    auth_type: str
    label: str
    masked: str  # ••••last4
    is_valid: bool
    enabled: bool
    is_default: bool
    meta: dict


class OpenAiImport(BaseModel):
    """Body for importing an OpenAI connection from a pasted JSON blob."""

    raw: str = Field(min_length=2)
    # Used only when importing a platform provider; ignored for a user credential.
    label: str | None = Field(default=None, max_length=120)
    enabled: bool = True
    is_default: bool = False


class OpenAiDeviceStart(BaseModel):
    """Start result for OpenAI Account / Codex device-code login."""

    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str | None = None
    expires_in: int
    interval: int


class OpenAiDevicePoll(BaseModel):
    """Poll body for completing a device-code login."""

    device_code: str = Field(min_length=1)
    user_code: str | None = Field(default=None, min_length=1)
    is_default: bool = False
