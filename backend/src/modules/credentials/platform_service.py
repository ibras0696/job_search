"""Application service for platform-wide AI providers (superadmin-managed).

Mirrors ``CredentialsService`` but the rows are not owner-scoped: they are the
platform's shared AI keys. Encrypts on write, never returns plaintext, enforces a
single enabled default, and runs the real provider healthcheck on ``test``.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.common.encryption import encryption_service
from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.credentials.domain import rules
from src.modules.credentials.domain.openai_import import parse_openai_json
from src.modules.credentials.models import CredentialKind, PlatformAiProvider
from src.modules.credentials.repository import PlatformAiRepository
from src.modules.credentials.schemas import (
    CredentialTestResult,
    OpenAiImport,
    PlatformAiProviderCreate,
    PlatformAiProviderUpdate,
    PlatformAiProviderView,
)
from src.modules.credentials.testing import test_credential

if TYPE_CHECKING:
    import uuid


def _view(row: PlatformAiProvider) -> PlatformAiProviderView:
    return PlatformAiProviderView(
        id=str(row.id),
        provider=row.provider,
        auth_type=row.auth_type,
        label=row.label,
        masked=f"••••{row.last4}",
        is_valid=row.is_valid,
        enabled=row.enabled,
        is_default=row.is_default,
        meta=row.meta,
    )


def _serialize(payload: dict[str, str]) -> str:
    return json.dumps(payload, separators=(",", ":"))


class PlatformAiService:
    """Use-cases: list / create / update / delete / test platform AI providers."""

    async def list_providers(self) -> list[PlatformAiProviderView]:
        async with UnitOfWork() as uow:
            rows = await PlatformAiRepository(uow.session).list_all()
            return [_view(row) for row in rows]

    async def create(self, payload: PlatformAiProviderCreate) -> PlatformAiProviderView:
        # Platform providers are always LLM keys; reject sources / unknowns.
        rules.validate_provider(CredentialKind.LLM, payload.provider)
        rules.validate_auth_type(payload.provider, payload.auth_type)
        secret = _secret_for_auth(payload.payload, payload.auth_type)
        async with UnitOfWork() as uow:
            repo = PlatformAiRepository(uow.session)
            row = PlatformAiProvider(
                provider=payload.provider,
                auth_type=payload.auth_type,
                label=payload.label,
                encrypted_payload=encryption_service.encrypt(_serialize(payload.payload)),
                last4=encryption_service.last4(secret),
                is_valid=False,
                enabled=payload.enabled,
                is_default=payload.is_default,
                meta=rules.normalize_meta(payload.provider, payload.meta),
            )
            await repo.add(row)
            if row.is_default:
                await repo.clear_defaults(except_id=row.id)
            return _view(row)

    async def create_from_openai_json(self, payload: OpenAiImport) -> PlatformAiProviderView:
        """Register an OpenAI platform key parsed from a pasted JSON blob."""
        parsed = parse_openai_json(payload.raw)
        pl, meta = parsed.to_payload_meta()
        return await self.create(
            PlatformAiProviderCreate(
                provider="openai",
                auth_type=rules.AUTH_API_KEY,
                label=payload.label or "OpenAI",
                payload=pl,
                meta=meta,
                enabled=payload.enabled,
                is_default=payload.is_default,
            )
        )

    async def update(
        self, provider_id: uuid.UUID, patch: PlatformAiProviderUpdate
    ) -> PlatformAiProviderView:
        async with UnitOfWork() as uow:
            repo = PlatformAiRepository(uow.session)
            row = await self._require(repo, provider_id)
            if patch.label is not None:
                row.label = patch.label
            if patch.auth_type is not None:
                rules.validate_auth_type(row.provider, patch.auth_type)
                row.auth_type = patch.auth_type
            if patch.enabled is not None:
                row.enabled = patch.enabled
            if patch.meta is not None:
                row.meta = patch.meta
            if patch.payload:
                secret = _secret_for_auth(patch.payload, row.auth_type)
                row.encrypted_payload = encryption_service.encrypt(_serialize(patch.payload))
                row.last4 = encryption_service.last4(secret)
                row.is_valid = False
            if patch.is_default is not None:
                row.is_default = patch.is_default
                if patch.is_default:
                    await repo.clear_defaults(except_id=row.id)
            await uow.session.flush()
            return _view(row)

    async def delete(self, provider_id: uuid.UUID) -> None:
        async with UnitOfWork() as uow:
            repo = PlatformAiRepository(uow.session)
            row = await self._require(repo, provider_id)
            row.soft_delete()

    async def test(self, provider_id: uuid.UUID) -> CredentialTestResult:
        async with UnitOfWork() as uow:
            repo = PlatformAiRepository(uow.session)
            row = await self._require(repo, provider_id)
            payload = json.loads(encryption_service.decrypt(row.encrypted_payload))
            status = await test_credential(
                kind=CredentialKind.LLM,
                provider="openai_codex" if row.auth_type == rules.AUTH_OPENAI_ACCOUNT else row.provider,
                api_key=(
                    payload.get("access_token", "")
                    if row.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else payload.get(rules.SECRET_FIELD, "")
                ),
                base_url=row.meta.get("base_url"),
                account_id=(
                    row.meta.get("account_id")
                    if row.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else None
                ),
                session_token=(
                    payload.get("session_token")
                    if row.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else None
                ),
                model=row.meta.get("model"),
            )
            row.is_valid = status.ok
            return CredentialTestResult(id=str(row.id), is_valid=status.ok, detail=status.detail)

    @staticmethod
    async def _require(
        repo: PlatformAiRepository, provider_id: uuid.UUID
    ) -> PlatformAiProvider:
        row = await repo.get(provider_id)
        if row is None:
            raise NotFoundError("Platform AI provider not found.", code="ai_provider_not_found")
        return row


def _secret_for_auth(payload: dict[str, str], auth_type: str) -> str:
    if auth_type == rules.AUTH_OPENAI_ACCOUNT:
        secret = payload.get("access_token")
        if not secret:
            from src.common.exceptions import BadRequestError

            raise BadRequestError(
                "Payload must include a non-empty 'access_token'.", code="missing_secret"
            )
        return secret
    return rules.extract_secret(payload)
