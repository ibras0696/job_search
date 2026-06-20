"""Scenario tests for `interview` on a real DB (TZ §18, CONVENTIONS §5).

Full chain through every layer: an active user with an LLM credential creates a
resume -> requests interview prep (LLM mocked at the generator boundary, per
CONVENTIONS §5) -> the generated questions are persisted -> listing and fetching
the session returns them -> answer feedback runs through the same boundary.
Owner scoping and the auth gate are checked too.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus
from src.modules.interview.generator import AnswerFeedback, GeneratedQuestions

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"

_CATEGORIES = [
    {
        "name": "technical",
        "questions": [
            {"question": "Explain async SQLAlchemy sessions.", "talking_points": "Engine, session, flush."},
            {"question": "How do you index a JSONB column?", "talking_points": "GIN index, operators."},
        ],
    },
    {
        "name": "behavioral",
        "questions": [
            {"question": "Tell me about a hard bug.", "talking_points": "STAR format."},
        ],
    },
]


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


async def _create_resume(client, auth) -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend Engineer",
            "source_kind": "text",
            "raw_text": "10 years Python, FastAPI, PostgreSQL.",
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def test_prep_persists_questions_and_feedback(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)
    resume_id = await _create_resume(client, auth)

    async def _fake_generate(*, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None):
        assert "Python" in resume_content
        assert vacancy_title == "Senior Backend Engineer"
        assert "Kafka" in vacancy_text
        assert provider == "anthropic"
        assert api_key  # resolved credential key passed through
        assert base_url is None
        return GeneratedQuestions(categories=_CATEGORIES, model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.interview.service.generate_questions", _fake_generate)

    # Prepare a session: questions are generated and persisted.
    res = await client.post(
        "/api/v1/interview/prep",
        headers=auth,
        json={
            "resume_id": resume_id,
            "vacancy_title": "Senior Backend Engineer",
            "vacancy_text": "We use FastAPI, PostgreSQL and Kafka.",
        },
    )
    assert res.status_code == 200, res.text
    session = res.json()["data"]
    session_id = session["id"]
    assert session["model"] == "claude-opus-4-8"
    assert len(session["questions"]) == 2

    # List shows a summary with the question count rolled up.
    res = await client.get("/api/v1/interview/sessions", headers=auth)
    assert res.status_code == 200
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["question_count"] == 3

    # Fetching the session returns the full generated questions.
    res = await client.get(f"/api/v1/interview/sessions/{session_id}", headers=auth)
    assert res.status_code == 200
    fetched = res.json()["data"]
    assert fetched["questions"][0]["name"] == "technical"
    assert fetched["resume_id"] == resume_id

    # Feedback runs through the same LLM boundary (mocked).
    async def _fake_review(*, question, answer, provider, api_key, base_url=None):
        assert question
        assert answer == "I would use a GIN index."
        assert provider == "anthropic"
        assert api_key
        assert base_url is None
        return AnswerFeedback(text="Good, add operator class.", model="claude-opus-4-8")

    monkeypatch.setattr("src.modules.interview.service.review_answer", _fake_review)

    res = await client.post(
        f"/api/v1/interview/sessions/{session_id}/feedback",
        headers=auth,
        json={"question": "How do you index a JSONB column?", "answer": "I would use a GIN index."},
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["feedback"] == "Good, add operator class."


async def test_prep_without_llm_credential_fails(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)
    res = await client.post(
        "/api/v1/interview/prep",
        headers=auth,
        json={"resume_id": resume_id, "vacancy_title": "Dev", "vacancy_text": "Build things."},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "llm_credential_missing"


async def test_prep_with_foreign_resume_is_not_found(client, db_session, monkeypatch):
    token_a = await _active_token(client, db_session, "interview_a@example.com")
    token_b = await _active_token(client, db_session, "interview_b@example.com")
    auth_a = {"Authorization": f"Bearer {token_a}"}
    auth_b = {"Authorization": f"Bearer {token_b}"}
    await _llm_credential(client, auth_b)
    resume_id = await _create_resume(client, auth_a)  # owned by A

    async def _fake_generate(**_kwargs):
        return GeneratedQuestions(categories=_CATEGORIES, model="m")

    monkeypatch.setattr("src.modules.interview.service.generate_questions", _fake_generate)

    # B tries to prep against A's resume.
    res = await client.post(
        "/api/v1/interview/prep",
        headers=auth_b,
        json={"resume_id": resume_id, "vacancy_title": "Dev", "vacancy_text": "Build things."},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "resume_not_found"


async def test_owner_scoping_hides_other_users_session(client, db_session, monkeypatch):
    token_a = await _active_token(client, db_session, "owner_sess_a@example.com")
    token_b = await _active_token(client, db_session, "owner_sess_b@example.com")
    auth_a = {"Authorization": f"Bearer {token_a}"}
    await _llm_credential(client, auth_a)
    resume_id = await _create_resume(client, auth_a)

    async def _fake_generate(**_kwargs):
        return GeneratedQuestions(categories=_CATEGORIES, model="m")

    monkeypatch.setattr("src.modules.interview.service.generate_questions", _fake_generate)

    res = await client.post(
        "/api/v1/interview/prep",
        headers=auth_a,
        json={"resume_id": resume_id, "vacancy_title": "Dev", "vacancy_text": "Build things."},
    )
    session_id = res.json()["data"]["id"]

    res = await client.get(
        f"/api/v1/interview/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "interview_session_not_found"


async def test_interview_requires_auth(client):
    assert (await client.get("/api/v1/interview/sessions")).status_code == 401
