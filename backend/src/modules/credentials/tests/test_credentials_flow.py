"""Scenario tests for `credentials` on a real DB (TZ §18, CONVENTIONS §5).

Full chain: an active user creates a credential → list shows the mask, never the
secret → test reflects provider health. Secrets never leave the API decrypted.
"""

from __future__ import annotations

import pytest
from sqlalchemy import update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"
_SECRET = "sk-test-ABCDWXYZ1234"


async def _active_token(client, db_session, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD, "consent_version": CURRENT_POLICY_VERSION},
    )
    from sqlalchemy import select

    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.ACTIVE)
    )
    await db_session.commit()
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    return res.json()["data"]["access_token"]


async def test_credential_create_list_mask_test(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    # Keep the healthcheck offline: stub the provider adapter so the test exercises
    # the credentials->registry bridge without a real network call to the provider.
    from src.modules.ai.llm.base import ProviderStatus

    async def _fake_health(*_args, **_kwargs):
        return ProviderStatus(ok=False, detail="Provider rejected the API key.")

    monkeypatch.setattr(
        "src.modules.ai.llm.anthropic.AnthropicProvider.healthcheck", _fake_health
    )

    # Create an LLM credential. Response carries only the mask, never the secret.
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={
            "kind": "llm",
            "provider": "anthropic",
            "payload": {"api_key": _SECRET},
            "meta": {"model": "claude-opus-4-8"},
        },
    )
    assert res.status_code == 200, res.text
    created = res.json()["data"]
    cred_id = created["id"]
    assert created["masked"] == "••••1234"
    assert created["is_valid"] is False
    assert _SECRET not in res.text  # plaintext never echoed

    # List shows the masked credential, no secret material.
    res = await client.get("/api/v1/credentials", headers=auth)
    assert res.status_code == 200
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["masked"] == "••••1234"
    assert _SECRET not in res.text

    # Test runs the provider healthcheck through the registry; the stubbed adapter
    # reports is_valid=false with a clear reason (no silent failure).
    res = await client.post(f"/api/v1/credentials/{cred_id}/test", headers=auth)
    assert res.status_code == 200, res.text
    result = res.json()["data"]
    assert result["is_valid"] is False
    assert result["detail"]


async def test_provider_kind_mismatch_rejected(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/credentials",
        headers={"Authorization": f"Bearer {token}"},
        json={"kind": "llm", "provider": "hh", "payload": {"api_key": _SECRET}},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "provider_kind_mismatch"


async def test_credentials_require_auth(client):
    assert (await client.get("/api/v1/credentials")).status_code == 401


async def test_update_rotates_secret_and_invalidates(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    create = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": "llm", "provider": "openai", "payload": {"api_key": _SECRET}},
    )
    cred_id = create.json()["data"]["id"]
    res = await client.patch(
        f"/api/v1/credentials/{cred_id}",
        headers=auth,
        json={"payload": {"api_key": "sk-new-key-WXYZ9999"}},
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["masked"] == "••••9999"


async def test_delete_removes_from_list(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    create = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": "llm", "provider": "openai", "payload": {"api_key": _SECRET}},
    )
    cred_id = create.json()["data"]["id"]
    assert (await client.delete(f"/api/v1/credentials/{cred_id}", headers=auth)).status_code == 200
    assert len((await client.get("/api/v1/credentials", headers=auth)).json()["data"]) == 0
