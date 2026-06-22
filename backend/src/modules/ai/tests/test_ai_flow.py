"""Scenario tests for the `ai` public layer on a real DB (CONVENTIONS §5).

Full chains through every layer with the LLM mocked at its adapter boundary
(never the network): a user with an anthropic credential generates a cover letter
from inline text and from a stored resume, lists configured providers, and
analyzes a resume by reusing the resumes service.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.ai.cover_letter import CoverLetter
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


async def test_cover_letter_from_inline_text(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)

    async def _fake_generate(
        *, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None, model=None
    ):
        assert "Python" in resume_content
        assert vacancy_title == "Senior Backend Engineer"
        assert "FastAPI" in vacancy_text
        assert provider == "anthropic"
        assert api_key  # resolved credential key flows through
        assert base_url is None
        return CoverLetter(text="Dear hiring team, ...", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.ai.service.generate_cover_letter", _fake_generate)

    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers=auth,
        json={
            "resume_text": "10 years Python, FastAPI, PostgreSQL.",
            "vacancy_title": "Senior Backend Engineer",
            "vacancy_text": "We need FastAPI and async SQLAlchemy.",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["model"] == "claude-opus-4-8"
    assert data["text"].startswith("Dear hiring team")


async def test_cover_letter_from_stored_resume(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)
    create = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend",
            "source_kind": "text",
            "raw_text": "Senior engineer, Go and Python.",
        },
    )
    resume_id = create.json()["data"]["id"]

    captured: dict = {}

    async def _fake_generate(
        *, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None, model=None
    ):
        captured["content"] = resume_content
        assert vacancy_title
        assert vacancy_text
        assert provider == "anthropic"
        assert api_key
        assert base_url is None
        return CoverLetter(text="Letter body.", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.ai.service.generate_cover_letter", _fake_generate)

    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers=auth,
        json={
            "resume_id": resume_id,
            "vacancy_title": "Platform Engineer",
            "vacancy_text": "Kubernetes and Go.",
        },
    )
    assert res.status_code == 200, res.text
    assert "Go and Python" in captured["content"]


async def test_cover_letter_without_credential_fails(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "resume_text": "Some experience.",
            "vacancy_title": "Dev",
            "vacancy_text": "Build things.",
        },
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "llm_credential_missing"


async def test_cover_letter_requires_one_resume_source(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/ai/cover-letter",
        headers={"Authorization": f"Bearer {token}"},
        json={"vacancy_title": "Dev", "vacancy_text": "Build things."},
    )
    assert res.status_code == 400  # neither resume_id nor resume_text
    assert res.json()["error"]["code"] == "resume_source_ambiguous"


async def test_analyze_resume_reuses_resumes_service(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)
    create = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "Python and FastAPI."},
    )
    resume_id = create.json()["data"]["id"]

    async def _fake_analyze(*, content, provider, api_key, base_url=None, model=None):
        assert "Python" in content
        assert provider == "anthropic"
        assert api_key
        assert base_url is None
        return ResumeAnalysis(fields={"ats_score": 91}, model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.resumes.service.analyze_resume", _fake_analyze)

    res = await client.post(
        "/api/v1/ai/analyze-resume", headers=auth, json={"resume_id": resume_id}
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["fields"]["ats_score"] == 91
    # Reuse persists into the resume meta, proving it went through the resumes flow.
    detail = await client.get(f"/api/v1/resumes/{resume_id}", headers=auth)
    assert detail.json()["data"]["meta"]["analysis"]["ats_score"] == 91


async def test_list_providers_reflects_credentials(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)

    res = await client.get("/api/v1/ai/providers", headers=auth)
    assert res.status_code == 200, res.text
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["provider"] == "anthropic"
    assert items[0]["models"]["strong"] == "claude-opus-4-8"


async def test_ai_endpoints_require_auth(client):
    assert (await client.get("/api/v1/ai/providers")).status_code == 401
