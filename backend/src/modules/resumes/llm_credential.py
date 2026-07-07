"""Resolve the owner's LLM credential for resume analysis (CONVENTIONS §1, §4).

A thin read-only helper over the credentials repository. It picks the owner's
LLM secret, decrypts it through the shared encryption service, and returns the
provider + key the analyzer needs - without leaking plaintext past this boundary.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.common.encryption import encryption_service
from src.common.exceptions import BadRequestError
from src.modules.credentials.domain.rules import SECRET_FIELD
from src.modules.credentials.models import CredentialKind
from src.modules.credentials.repository import CredentialsRepository, PlatformAiRepository

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(slots=True)
class LLMCredential:
    """Decrypted handle to an LLM provider key (owner's own or platform fallback)."""

    provider: str
    api_key: str
    base_url: str | None
    model: str | None = None
    auth_type: str = "api_key"
    account_id: str | None = None
    session_token: str | None = None
    # True when this resolved to the platform's shared key, not the user's own.
    is_platform: bool = False


async def resolve_llm_credential(session: AsyncSession, owner_id: uuid.UUID) -> LLMCredential:
    """Resolve the LLM key: the owner's own takes precedence, else platform default.

    Hybrid model (TZ §24): a user may connect their own AI key, which overrides
    the platform key; users without one fall back to the superadmin-configured
    default. Fails clearly only when neither exists.
    """
    rows = await CredentialsRepository(session).list_for_owner(owner_id)
    llm_rows = [c for c in rows if c.kind is CredentialKind.LLM]
    cred = next((c for c in llm_rows if c.is_default), None) or (llm_rows[0] if llm_rows else None)
    if cred is not None:
        payload = json.loads(encryption_service.decrypt(cred.encrypted_payload))
        if cred.auth_type == "openai_account":
            return LLMCredential(
                provider="openai_codex",
                api_key=payload.get("access_token", ""),
                base_url=cred.meta.get("base_url"),
                model=cred.meta.get("model"),
                auth_type=cred.auth_type,
                account_id=cred.meta.get("account_id"),
                session_token=payload.get("session_token"),
            )
        return LLMCredential(
            provider=cred.provider,
            api_key=payload.get(SECRET_FIELD, ""),
            base_url=cred.meta.get("base_url"),
            model=cred.meta.get("model"),
            auth_type=cred.auth_type,
        )

    platform = await PlatformAiRepository(session).get_default()
    if platform is not None:
        payload = json.loads(encryption_service.decrypt(platform.encrypted_payload))
        if platform.auth_type == "openai_account":
            return LLMCredential(
                provider="openai_codex",
                api_key=payload.get("access_token", ""),
                base_url=platform.meta.get("base_url"),
                model=platform.meta.get("model"),
                auth_type=platform.auth_type,
                account_id=platform.meta.get("account_id"),
                session_token=payload.get("session_token"),
                is_platform=True,
            )
        return LLMCredential(
            provider=platform.provider,
            api_key=payload.get(SECRET_FIELD, ""),
            base_url=platform.meta.get("base_url"),
            model=platform.meta.get("model"),
            auth_type=platform.auth_type,
            is_platform=True,
        )

    raise BadRequestError(
        "Connect an AI provider key before using AI features.",
        code="llm_credential_missing",
    )
