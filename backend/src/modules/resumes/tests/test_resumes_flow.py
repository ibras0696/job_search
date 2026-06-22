"""Scenario tests for `resumes` on a real DB (TZ §18, CONVENTIONS §5).

Full chain through every layer: an active user creates a resume -> lists it ->
analyzes it (LLM mocked at the adapter boundary, per CONVENTIONS §5) -> the
structured analysis is persisted -> soft-delete removes it from the list.
Owner scoping is checked: a second user cannot see the first user's resume.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus
from src.modules.resumes.analyzer import ResumeAnalysis

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _active_token(client, db_session, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD, "consent_version": CURRENT_POLICY_VERSION},
    )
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


async def _llm_credential(client, auth) -> None:
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={
            "kind": "llm",
            "provider": "anthropic",
            "payload": {"api_key": "sk-test-ABCDWXYZ1234"},
        },
    )
    assert res.status_code == 200, res.text


async def test_create_analyze_and_delete_resume(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)

    # Create a text resume; it is the user's only one, marked default.
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend Engineer",
            "source_kind": "text",
            "raw_text": "10 years Python, FastAPI, PostgreSQL.",
            "is_default": True,
        },
    )
    assert res.status_code == 200, res.text
    resume = res.json()["data"]
    resume_id = resume["id"]
    assert resume["is_default"] is True

    # List shows the resume.
    res = await client.get("/api/v1/resumes", headers=auth)
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1

    # Analyze: mock the LLM adapter so no network call happens (CONVENTIONS §5).
    async def _fake_analyze(*, content, provider, api_key, base_url=None, model=None):
        assert "Python" in content
        assert provider == "anthropic"
        assert api_key  # the resolved credential key is passed through
        assert base_url is None
        return ResumeAnalysis(
            fields={"summary": "Strong backend profile", "ats_score": 88},
            model="claude-opus-4-8",
        )

    monkeypatch.setattr("src.modules.resumes.service.analyze_resume", _fake_analyze)

    res = await client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=auth)
    assert res.status_code == 200, res.text
    analysis = res.json()["data"]
    assert analysis["model"] == "claude-opus-4-8"
    assert analysis["fields"]["ats_score"] == 88

    # The analysis is persisted into the resume's meta.
    res = await client.get(f"/api/v1/resumes/{resume_id}", headers=auth)
    assert res.json()["data"]["meta"]["analysis"]["ats_score"] == 88

    # Soft-delete removes it from the list.
    assert (await client.delete(f"/api/v1/resumes/{resume_id}", headers=auth)).status_code == 200
    assert len((await client.get("/api/v1/resumes", headers=auth)).json()["data"]) == 0


async def test_analyze_without_llm_credential_fails(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    create = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "Some experience."},
    )
    resume_id = create.json()["data"]["id"]
    res = await client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=auth)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "llm_credential_missing"


async def test_text_resume_requires_raw_text(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "CV", "source_kind": "text"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "missing_raw_text"


async def test_owner_scoping_hides_other_users_resume(client, db_session):
    token_a = await _active_token(client, db_session, "owner_a@example.com")
    token_b = await _active_token(client, db_session, "owner_b@example.com")
    create = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "A's CV", "source_kind": "text", "raw_text": "private"},
    )
    resume_id = create.json()["data"]["id"]
    res = await client.get(
        f"/api/v1/resumes/{resume_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res.status_code == 404


async def test_resumes_require_auth(client):
    assert (await client.get("/api/v1/resumes")).status_code == 401
