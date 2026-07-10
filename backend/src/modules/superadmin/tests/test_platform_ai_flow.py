"""Scenario tests for platform-wide AI providers (superadmin-managed).

An admin registers a platform AI key, enforces a single default, and runs the
healthcheck (mocked at the adapter boundary). Role-gating is mandatory. The
hybrid fallback is proven end-to-end: a normal user with no key of their own
uses AI through the platform default.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.ai.cover_letter import CoverLetter
from src.modules.ai.llm.base import ProviderStatus
from src.modules.auth.models import User, UserRole, UserStatus

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _register(client, email: str) -> None:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD},
    )
    assert res.status_code == 200, res.text


async def _login(client, email: str) -> str:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    return res.json()["data"]["access_token"]


async def _set(db_session, email: str, **values) -> None:
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(update(User).where(User.id == user.id).values(**values))
    await db_session.commit()


async def _admin_auth(client, db_session, email: str) -> dict[str, str]:
    await _register(client, email)
    await _set(db_session, email, role=UserRole.SUPERADMIN, status=UserStatus.ACTIVE)
    return {"Authorization": f"Bearer {await _login(client, email)}"}


async def _active_auth(client, db_session, email: str) -> dict[str, str]:
    await _register(client, email)
    await _set(db_session, email, status=UserStatus.ACTIVE)
    return {"Authorization": f"Bearer {await _login(client, email)}"}


async def test_admin_crud_and_single_default(client, db_session):
    admin = await _admin_auth(client, db_session, "aiadmin@example.com")

    first = await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "anthropic",
            "label": "Platform Claude",
            "payload": {"api_key": "sk-anthropic-ABCD1234"},
            "meta": {"model": "claude-opus-4-8"},
            "is_default": True,
        },
    )
    assert first.status_code == 200, first.text
    fdata = first.json()["data"]
    assert fdata["masked"] == "••••1234"
    assert fdata["is_default"] is True
    assert fdata["is_valid"] is False  # not tested yet

    second = await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "deepseek",
            "label": "Platform DeepSeek",
            "payload": {"api_key": "sk-deepseek-WXYZ9876"},
            "is_default": True,
        },
    )
    assert second.status_code == 200, second.text
    second_id = second.json()["data"]["id"]

    # Setting a second default must unset the first - exactly one default.
    listed = await client.get("/api/v1/superadmin/ai-providers", headers=admin)
    rows = listed.json()["data"]
    defaults = [r for r in rows if r["is_default"]]
    assert len(defaults) == 1
    assert defaults[0]["id"] == second_id


async def test_test_endpoint_persists_validity(client, db_session, monkeypatch):
    admin = await _admin_auth(client, db_session, "aiadmin2@example.com")

    async def _ok_health(*_args, **_kwargs):
        return ProviderStatus(ok=True, detail="Key accepted.")

    monkeypatch.setattr(
        "src.modules.ai.llm.anthropic.AnthropicProvider.healthcheck", _ok_health
    )

    created = await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={"provider": "anthropic", "label": "Claude", "payload": {"api_key": "sk-AB12CD34"}},
    )
    provider_id = created.json()["data"]["id"]

    tested = await client.post(
        f"/api/v1/superadmin/ai-providers/{provider_id}/test", headers=admin
    )
    assert tested.status_code == 200, tested.text
    assert tested.json()["data"]["is_valid"] is True

    listed = await client.get("/api/v1/superadmin/ai-providers", headers=admin)
    assert listed.json()["data"][0]["is_valid"] is True


async def test_non_admin_is_rejected(client, db_session):
    user = await _active_auth(client, db_session, "regular@example.com")
    res = await client.get("/api/v1/superadmin/ai-providers", headers=user)
    assert res.status_code == 403


async def test_superadmin_controls_platform_ai_limits(client, db_session):
    admin = await _admin_auth(client, db_session, "limitadmin@example.com")
    user = await _active_auth(client, db_session, "limituser@example.com")

    loaded = await client.get("/api/v1/superadmin/ai-limits", headers=admin)
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["data"]["enabled"] is True

    patched = await client.patch(
        "/api/v1/superadmin/ai-limits",
        headers=admin,
        json={"enabled": False, "daily_input_chars_per_user": 123456},
    )
    assert patched.status_code == 200, patched.text
    data = patched.json()["data"]
    assert data["enabled"] is False
    assert data["daily_input_chars_per_user"] == 123456

    rejected = await client.get("/api/v1/superadmin/ai-limits", headers=user)
    assert rejected.status_code == 403


async def test_user_key_ignores_platform_limit_but_honors_user_limit(
    client, db_session, monkeypatch
):
    admin = await _admin_auth(client, db_session, "limitadmin2@example.com")
    user = await _active_auth(client, db_session, "ownkey@example.com")

    # Platform key exists and has an impossibly low input limit.
    await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "anthropic",
            "label": "Platform Claude",
            "payload": {"api_key": "sk-platform-LIMIT"},
            "is_default": True,
        },
    )
    await client.patch(
        "/api/v1/superadmin/ai-limits",
        headers=admin,
        json={"enabled": True, "daily_input_chars_per_user": 1},
    )

    # The user's own key should bypass platform limits.
    cred = await client.post(
        "/api/v1/credentials",
        headers=user,
        json={"kind": "llm", "provider": "anthropic", "payload": {"api_key": "sk-user-LIMIT"}},
    )
    assert cred.status_code == 200, cred.text

    async def _fake_generate(**_kwargs):
        return CoverLetter(text="Own key letter.", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.ai.service.generate_cover_letter", _fake_generate)

    ok = await client.post(
        "/api/v1/ai/cover-letter",
        headers=user,
        json={
            "resume_text": "Python, FastAPI.",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "Long vacancy text that would exceed the platform limit.",
        },
    )
    assert ok.status_code == 200, ok.text

    # If the user chooses to enable their own guardrail, it is enforced.
    loaded = await client.get("/api/v1/ai/limits", headers=user)
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["data"]["has_user_llm_key"] is True
    assert loaded.json()["data"]["enabled"] is False

    patched = await client.patch(
        "/api/v1/ai/limits",
        headers=user,
        json={"enabled": True, "daily_input_chars": 1},
    )
    assert patched.status_code == 200, patched.text

    blocked = await client.post(
        "/api/v1/ai/cover-letter",
        headers=user,
        json={
            "resume_text": "Python, FastAPI.",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "This should hit the user's personal input limit.",
        },
    )
    assert blocked.status_code == 402
    assert blocked.json()["error"]["code"] == "ai_limit_input"


async def test_hybrid_fallback_uses_platform_key(client, db_session, monkeypatch):
    admin = await _admin_auth(client, db_session, "aiadmin3@example.com")
    await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "anthropic",
            "label": "Platform Claude",
            "payload": {"api_key": "sk-platform-KEY99999"},
            "is_default": True,
        },
    )

    # A normal user with NO LLM credential of their own.
    user = await _active_auth(client, db_session, "noskey@example.com")

    captured: dict = {}

    async def _fake_generate(*, provider, api_key, **_kwargs):
        captured["provider"] = provider
        captured["api_key"] = api_key
        return CoverLetter(text="Letter via platform key.", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.ai.service.generate_cover_letter", _fake_generate)

    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers=user,
        json={
            "resume_text": "Python, FastAPI.",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "We need FastAPI.",
        },
    )
    assert res.status_code == 200, res.text
    # The platform default supplied the key, even though the user has none.
    assert captured["provider"] == "anthropic"
    assert captured["api_key"] == "sk-platform-KEY99999"


async def test_ai_analytics_records_usage(client, db_session, monkeypatch):
    admin = await _admin_auth(client, db_session, "analyticsadmin@example.com")
    await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "anthropic",
            "label": "Platform Claude",
            "payload": {"api_key": "sk-platform-ANALYTIC"},
            "is_default": True,
        },
    )
    user = await _active_auth(client, db_session, "aiuser@example.com")

    async def _fake_generate(**_kwargs):
        return CoverLetter(text="A generated cover letter body.", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.ai.service.generate_cover_letter", _fake_generate)

    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers=user,
        json={
            "resume_text": "Python, FastAPI.",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "We need FastAPI and async SQLAlchemy.",
        },
    )
    assert res.status_code == 200, res.text

    overview = await client.get("/api/v1/superadmin/ai-analytics/overview", headers=admin)
    odata = overview.json()["data"]
    assert odata["total_calls"] == 1
    assert odata["ok_calls"] == 1
    assert odata["by_task"]["cover_letter"] == 1
    assert odata["by_provider"]["anthropic"] == 1
    assert odata["platform_key_calls"] == 1
    assert odata["output_chars"] > 0

    by_user = await client.get("/api/v1/superadmin/ai-analytics/by-user", headers=admin)
    rows = by_user.json()["data"]
    assert rows[0]["email"] == "aiuser@example.com"
    assert rows[0]["calls"] == 1

    events = await client.get("/api/v1/superadmin/ai-analytics/events", headers=admin)
    evs = events.json()["data"]
    assert evs[0]["task"] == "cover_letter"
    assert evs[0]["used_platform_key"] is True
    assert evs[0]["email"] == "aiuser@example.com"


async def test_timeweb_provider_builds_base_url_from_agent_id(client, db_session):
    admin = await _admin_auth(client, db_session, "twadmin@example.com")
    res = await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={
            "provider": "timeweb",
            "label": "TW Agent",
            "payload": {"api_key": "tw-bearer-TOKEN567"},
            "meta": {"agent_id": "abc-123"},
        },
    )
    assert res.status_code == 200, res.text
    meta = res.json()["data"]["meta"]
    assert meta["base_url"] == (
        "https://agent.timeweb.cloud/api/v1/cloud-ai/agents/abc-123/v1"
    )


async def test_timeweb_without_agent_id_is_rejected(client, db_session):
    admin = await _admin_auth(client, db_session, "twadmin2@example.com")
    res = await client.post(
        "/api/v1/superadmin/ai-providers",
        headers=admin,
        json={"provider": "timeweb", "label": "TW", "payload": {"api_key": "tw-x"}},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "timeweb_agent_id_missing"


async def test_import_openai_provider_from_json(client, db_session):
    admin = await _admin_auth(client, db_session, "importadmin@example.com")
    res = await client.post(
        "/api/v1/superadmin/ai-providers/import-openai",
        headers=admin,
        json={"raw": '{"api_key": "sk-IMPORT4321", "model": "gpt-4o"}', "is_default": True},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["provider"] == "openai"
    assert data["masked"] == "••••4321"
    assert data["meta"]["model"] == "gpt-4o"
    assert data["is_default"] is True
