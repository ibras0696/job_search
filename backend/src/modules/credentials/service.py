"""Application service for the `credentials` module - orchestration (CONVENTIONS §1).

Encrypts secrets on create/update, never returns plaintext, and runs provider
healthchecks via the AI registry. One business op = one commit (UoW).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from src.common.encryption import encryption_service
from src.common.exceptions import BadRequestError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.ai.llm import openai_oauth
from src.modules.credentials.domain import rules
from src.modules.credentials.domain.openai_account_import import parse_openai_account_json
from src.modules.credentials.domain.openai_import import parse_openai_json
from src.modules.credentials.models import Credential, CredentialKind
from src.modules.credentials.repository import CredentialsRepository
from src.modules.credentials.schemas import (
    CredentialCreate,
    CredentialTestResult,
    CredentialUpdate,
    CredentialView,
    OpenAiDeviceStart,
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
        auth_type=cred.auth_type,
        masked=f"••••{cred.last4}",
        is_valid=cred.is_valid,
        is_default=cred.is_default,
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
        rules.validate_auth_type(payload.provider, payload.auth_type)
        secret = _secret_for_auth(payload.payload, payload.auth_type)
        async with UnitOfWork() as uow:
            repo = CredentialsRepository(uow.session)
            cred = Credential(
                owner_id=owner_id,
                kind=payload.kind,
                provider=payload.provider,
                auth_type=payload.auth_type,
                encrypted_payload=encryption_service.encrypt(_serialize(payload.payload)),
                last4=encryption_service.last4(secret),
                is_valid=False,
                is_default=payload.is_default,
                meta=rules.normalize_meta(payload.provider, payload.meta),
            )
            await repo.add(cred)
            if cred.kind is CredentialKind.LLM and cred.is_default:
                await repo.clear_owner_llm_defaults(owner_id, except_id=cred.id)
            return _view(cred)

    async def create_from_openai_json(
        self, owner_id: uuid.UUID, raw: str
    ) -> CredentialView:
        """Connect the user's own OpenAI key parsed from a pasted JSON blob."""
        parsed = parse_openai_json(raw)
        pl, meta = parsed.to_payload_meta()
        return await self.create(
            owner_id,
            CredentialCreate(
                kind=CredentialKind.LLM,
                provider="openai",
                auth_type=rules.AUTH_API_KEY,
                payload=pl,
                meta=meta,
            ),
        )

    async def start_openai_account_login(self) -> OpenAiDeviceStart:
        """Start ChatGPT/Codex device-code login for OpenAI Account auth."""
        login = await openai_oauth.start_device_login()
        return OpenAiDeviceStart(
            device_code=login.device_code,
            user_code=login.user_code,
            verification_uri=login.verification_uri,
            verification_uri_complete=login.verification_uri_complete,
            expires_in=login.expires_in,
            interval=login.interval,
        )

    async def complete_openai_account_login(
        self,
        owner_id: uuid.UUID,
        device_code: str,
        user_code: str | None,
        *,
        is_default: bool = False,
    ) -> CredentialView | None:
        """Poll device-code login and persist OpenAI account tokens when ready."""
        if not user_code:
            raise BadRequestError("OpenAI user code is required.", code="openai_user_code_required")
        tokens = await openai_oauth.poll_token(device_code, user_code)
        if tokens is None:
            return None
        expires_at = ""
        if tokens.expires_in:
            expires_at = str(int((datetime.now(UTC) + timedelta(seconds=tokens.expires_in)).timestamp()))
        payload = {
            "access_token": tokens.access_token,
            "refresh_token": tokens.refresh_token or "",
            "expires_at": expires_at,
        }
        return await self.create(
            owner_id,
            CredentialCreate(
                kind=CredentialKind.LLM,
                provider="openai",
                auth_type=rules.AUTH_OPENAI_ACCOUNT,
                payload=payload,
                meta={"token_source": "device_code"},
                is_default=is_default,
            ),
        )

    async def create_from_openai_account_json(
        self, owner_id: uuid.UUID, raw: str, *, is_default: bool = False
    ) -> CredentialView:
        """Connect OpenAI Account auth from a Codex access token / auth JSON."""
        parsed = parse_openai_account_json(raw)
        payload, meta = parsed.to_payload_meta()
        return await self.create(
            owner_id,
            CredentialCreate(
                kind=CredentialKind.LLM,
                provider="openai",
                auth_type=rules.AUTH_OPENAI_ACCOUNT,
                payload=payload,
                meta=meta,
                is_default=is_default,
            ),
        )

    async def update(
        self, owner_id: uuid.UUID, cred_id: uuid.UUID, patch: CredentialUpdate
    ) -> CredentialView:
        async with UnitOfWork() as uow:
            cred = await self._require(uow, cred_id, owner_id)
            if patch.payload is not None:
                secret = _secret_for_auth(patch.payload, cred.auth_type)
                cred.encrypted_payload = encryption_service.encrypt(_serialize(patch.payload))
                cred.last4 = encryption_service.last4(secret)
                cred.is_valid = False  # secret changed → must re-test
            if patch.meta is not None:
                cred.meta = rules.normalize_meta(cred.provider, patch.meta)
            if patch.is_default is not None:
                cred.is_default = patch.is_default
                if patch.is_default and cred.kind is CredentialKind.LLM:
                    await CredentialsRepository(uow.session).clear_owner_llm_defaults(
                        owner_id, except_id=cred.id
                    )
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
                provider="openai_codex" if cred.auth_type == rules.AUTH_OPENAI_ACCOUNT else cred.provider,
                api_key=(
                    payload.get("access_token", "")
                    if cred.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else payload.get("cookies_json", "")
                    if cred.auth_type == rules.AUTH_HH_COOKIE_SESSION
                    else payload.get(rules.SECRET_FIELD, "")
                ),
                base_url=cred.meta.get("base_url"),
                account_id=(
                    cred.meta.get("account_id")
                    if cred.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else None
                ),
                session_token=(
                    payload.get("session_token")
                    if cred.auth_type == rules.AUTH_OPENAI_ACCOUNT
                    else None
                ),
                model=cred.meta.get("model"),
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


def _secret_for_auth(payload: dict[str, str], auth_type: str) -> str:
    if auth_type == rules.AUTH_OPENAI_ACCOUNT:
        secret = payload.get("access_token")
        if not secret:
            raise BadRequestError(
                "Payload must include a non-empty 'access_token'.", code="missing_secret"
            )
        return secret
    if auth_type == rules.AUTH_HH_COOKIE_SESSION:
        secret = payload.get("cookies_json")
        if not secret:
            raise BadRequestError(
                "Payload must include a non-empty 'cookies_json'.", code="missing_secret"
            )
        return secret
    return rules.extract_secret(payload)


# Re-export for callers/tests that need the masking helper.
__all__ = ["CredentialKind", "CredentialsService"]
