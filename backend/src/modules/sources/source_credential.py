"""Resolve the owner's source credential for a connector (CONVENTIONS §1, §4).

A thin read-only helper over the credentials repository: it picks the owner's
SOURCE secret for a given provider, decrypts it through the shared encryption
service, and returns the access token the connector needs. Decryption logic is
shared with the rest of the app via ``encryption_service`` (no duplication).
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
class SourceCredential:
    """Decrypted handle to an owner's source access token."""

    provider: str
    api_key: str
    base_url: str | None
    payload: dict[str, str]
    meta: dict[str, str]


async def resolve_source_credential(
    session: AsyncSession, owner_id: uuid.UUID, source: str
) -> SourceCredential | None:
    """Return the owner's SOURCE credential for ``source``, or ``None`` if absent.

    Reading public listings can be anonymous, so a missing credential is not an
    error here; the caller decides whether the use-case requires a token.
    """
    rows = await CredentialsRepository(session).list_for_owner(owner_id)
    cred = next(
        (c for c in rows if c.kind is CredentialKind.SOURCE and c.provider == source), None
    )
    if cred is None:
        return None
    payload = json.loads(encryption_service.decrypt(cred.encrypted_payload))
    return SourceCredential(
        provider=cred.provider,
        api_key=payload.get(SECRET_FIELD, ""),
        base_url=cred.meta.get("base_url"),
        payload=payload,
        meta=cred.meta,
    )


def require_source_credential(
    cred: SourceCredential | None, *, source: str
) -> SourceCredential:
    """Fail clearly when a use-case (apply) needs an owner token but none exists."""
    if cred is None:
        raise BadRequestError(
            f"Connect a {source} account before this action.",
            code="source_credential_missing",
        )
    return cred
