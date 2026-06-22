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
from src.modules.credentials.repository import CredentialsRepository

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(slots=True)
class LLMCredential:
    """Decrypted handle to an owner's LLM provider key."""

    provider: str
    api_key: str
    base_url: str | None
    model: str | None = None


async def resolve_llm_credential(session: AsyncSession, owner_id: uuid.UUID) -> LLMCredential:
    """Return the owner's first usable LLM credential, or fail clearly (TZ §24)."""
    rows = await CredentialsRepository(session).list_for_owner(owner_id)
    cred = next((c for c in rows if c.kind is CredentialKind.LLM), None)
    if cred is None:
        raise BadRequestError(
            "Connect an AI provider key before analyzing a resume.",
            code="llm_credential_missing",
        )
    payload = json.loads(encryption_service.decrypt(cred.encrypted_payload))
    api_key = payload.get(SECRET_FIELD, "")
    return LLMCredential(
        provider=cred.provider,
        api_key=api_key,
        base_url=cred.meta.get("base_url"),
        model=cred.meta.get("model"),
    )
