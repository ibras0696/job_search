"""HTTP layer for the `credentials` module - routers only (TZ §5.3).

Handlers parse, call the service, return ``ApiResponse[T]``. Secrets never leave
the service decrypted. See docs/api/credentials.md for the contract.
"""

from __future__ import annotations

import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import CurrentUserDep  # noqa: TC001 - FastAPI resolves this annotation at runtime
from src.modules.credentials.schemas import (
    CredentialCreate,
    CredentialTestResult,
    CredentialUpdate,
    CredentialView,
    OpenAiDevicePoll,
    OpenAiDeviceStart,
    OpenAiImport,
)
from src.modules.credentials.service import CredentialsService

router = APIRouter(prefix="/credentials", tags=["credentials"])

_service = CredentialsService()


@router.get("", response_model=ApiResponse[list[CredentialView]])
async def list_credentials(current: CurrentUserDep) -> ApiResponse[list[CredentialView]]:
    """List the user's credentials - masked, no secrets (TZ §5.3)."""
    items = await _service.list_credentials(current.user_id)
    return ApiResponse[list[CredentialView]].success(data=items)


@router.post("", response_model=ApiResponse[CredentialView])
async def create_credential(
    payload: CredentialCreate, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Create an encrypted credential (TZ §5.3)."""
    view = await _service.create(current.user_id, payload)
    return ApiResponse[CredentialView].success(data=view)


@router.post("/import-openai", response_model=ApiResponse[CredentialView])
async def import_openai_credential(
    payload: OpenAiImport, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Connect a personal OpenAI key parsed from a pasted JSON blob."""
    view = await _service.create_from_openai_json(current.user_id, payload.raw)
    return ApiResponse[CredentialView].success(data=view)


@router.post("/openai-account/start", response_model=ApiResponse[OpenAiDeviceStart])
async def start_openai_account_login(
    current: CurrentUserDep,
) -> ApiResponse[OpenAiDeviceStart]:
    """Start OpenAI Account / Codex-style device-code login."""
    _ = current
    view = await _service.start_openai_account_login()
    return ApiResponse[OpenAiDeviceStart].success(data=view)


@router.post("/openai-account/import", response_model=ApiResponse[CredentialView])
async def import_openai_account(
    payload: OpenAiImport, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Connect OpenAI Account auth from a Codex access token / auth JSON."""
    view = await _service.create_from_openai_account_json(
        current.user_id, payload.raw, is_default=payload.is_default
    )
    return ApiResponse[CredentialView].success(data=view)


@router.post("/openai-account/poll", response_model=ApiResponse[CredentialView | None])
async def poll_openai_account_login(
    payload: OpenAiDevicePoll, current: CurrentUserDep
) -> ApiResponse[CredentialView | None]:
    """Poll OpenAI device-code login; returns null while authorization is pending."""
    view = await _service.complete_openai_account_login(
        current.user_id,
        payload.device_code,
        payload.user_code,
        is_default=payload.is_default,
    )
    return ApiResponse[CredentialView | None].success(data=view)


@router.patch("/{cred_id}", response_model=ApiResponse[CredentialView])
async def update_credential(
    cred_id: uuid.UUID, payload: CredentialUpdate, current: CurrentUserDep
) -> ApiResponse[CredentialView]:
    """Update meta and/or rotate the secret (re-encrypts) (TZ §5.3)."""
    view = await _service.update(current.user_id, cred_id, payload)
    return ApiResponse[CredentialView].success(data=view)


@router.delete("/{cred_id}", response_model=ApiResponse[dict])
async def delete_credential(cred_id: uuid.UUID, current: CurrentUserDep) -> ApiResponse[dict]:
    """Soft-delete a credential (TZ §5.3)."""
    await _service.delete(current.user_id, cred_id)
    return ApiResponse[dict].success(data={"deleted": True})


@router.post("/{cred_id}/test", response_model=ApiResponse[CredentialTestResult])
async def test_credential(
    cred_id: uuid.UUID, current: CurrentUserDep
) -> ApiResponse[CredentialTestResult]:
    """Run a provider healthcheck and persist validity (TZ §5.3, §24.2)."""
    result = await _service.test(current.user_id, cred_id)
    return ApiResponse[CredentialTestResult].success(data=result)
