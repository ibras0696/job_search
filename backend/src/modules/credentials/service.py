"""Application service for the `credentials` module - orchestration (CONVENTIONS §1).

Encrypts secrets on create/update, never returns plaintext, and runs provider
healthchecks via the AI registry. One business op = one commit (UoW).
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.common.encryption import encryption_service
from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.credentials.domain import rules
from src.modules.credentials.models import Credential, CredentialKind
from src.modules.credentials.repository import CredentialsRepository
from src.modules.credentials.schemas import (
    CredentialCreate,
    CredentialTestResult,
    CredentialUpdate,
    CredentialView,
)
from src.modules.credentials.testing import test_credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence


def _view(cred: Credential) -> CredentialView:
    return CredentialView(
        id=str(cred.id),
        kind=cred.kind,
        provider=cred.provider,
        masked=f"••••{cred.last4}",
        is_valid=cred.is_valid,
        meta=cred.meta,
    )


class CredentialsService:
    """Use-cases: list / create / update / delete / test credentials."""

    async def list_credentials(self, owner_id: uuid.UUID) -> list[CredentialView]:
        async with UnitOfWork() as uow:
            rows: Sequence[Credential] = await CredentialsRepository(uow.session).list_for_owner(
                owner_id
            )
            return [_view(c) for c in rows]

    async def create(self, owner_id: uuid.UUID, payload: CredentialCreate) -> CredentialView:
        rules.validate_provider(payload.kind, payload.provider)
        secret = rules.extract_secret(payload.payload)
        async with UnitOfWork() as uow:
            repo = CredentialsRepository(uow.session)
            cred = Credential(
                owner_id=owner_id,
                kind=payload.kind,
                provider=payload.provider,
                encrypted_payload=encryption_service.encrypt(_serialize(payload.payload)),
                last4=encryption_service.last4(secret),
                is_valid=False,
                meta=payload.meta,
            )
            await repo.add(cred)
            return _view(cred)

    async def update(
        self, owner_id: uuid.UUID, cred_id: uuid.UUID, patch: CredentialUpdate
    ) -> CredentialView:
        async with UnitOfWork() as uow:
            cred = await self._require(uow, cred_id, owner_id)
            if patch.payload is not None:
                secret = rules.extract_secret(patch.payload)
                cred.encrypted_payload = encryption_service.encrypt(_serialize(patch.payload))
                cred.last4 = encryption_service.last4(secret)
                cred.is_valid = False  # secret changed → must re-test
            if patch.meta is not None:
                cred.meta = patch.meta
            await uow.session.flush()
            return _view(cred)

    async def delete(self, owner_id: uuid.UUID, cred_id: uuid.UUID) -> None:
        async with UnitOfWork() as uow:
            cred = await self._require(uow, cred_id, owner_id)
            cred.soft_delete()
            await uow.session.flush()

    async def test(self, owner_id: uuid.UUID, cred_id: uuid.UUID) -> CredentialTestResult:
        """Healthcheck the provider with the stored secret (TZ §5.3, §24.2)."""
        async with UnitOfWork() as uow:
            cred = await self._require(uow, cred_id, owner_id)
            payload = _deserialize(encryption_service.decrypt(cred.encrypted_payload))
            status = await test_credential(
                kind=cred.kind,
                provider=cred.provider,
                api_key=payload.get(rules.SECRET_FIELD, ""),
                base_url=cred.meta.get("base_url"),
            )
            cred.is_valid = status.ok
            await uow.session.flush()
            return CredentialTestResult(id=str(cred.id), is_valid=status.ok, detail=status.detail)

    async def _require(
        self, uow: UnitOfWork, cred_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Credential:
        cred = await CredentialsRepository(uow.session).get_owned(cred_id, owner_id)
        if cred is None:
            raise NotFoundError("Credential not found.", code="credential_not_found")
        return cred


def _serialize(payload: dict[str, str]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _deserialize(blob: str) -> dict[str, str]:
    return json.loads(blob)


# Re-export for callers/tests that need the masking helper.
__all__ = ["CredentialKind", "CredentialsService"]
