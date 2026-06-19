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
    # payload holds the secret (api_key) + meta hints (base_url, model, scopes).
    payload: dict[str, str] = Field(default_factory=dict)
    meta: dict[str, str] = Field(default_factory=dict)


class CredentialUpdate(BaseModel):
    """PATCH /credentials/{id} body - partial; rotating the secret re-encrypts."""

    payload: dict[str, str] | None = None
    meta: dict[str, str] | None = None


class CredentialView(BaseModel):
    """Safe projection - masked tail only, never the plaintext (TZ §5.3, §10)."""

    id: str
    kind: CredentialKind
    provider: str
    masked: str  # ••••last4
    is_valid: bool
    meta: dict


class CredentialTestResult(BaseModel):
    """POST /credentials/{id}/test result (TZ §5.3, §24.2)."""

    id: str
    is_valid: bool
    detail: str | None = None
