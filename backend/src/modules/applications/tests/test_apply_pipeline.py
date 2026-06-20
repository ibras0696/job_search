"""Scenario test for the end-to-end apply pipeline on a real DB (CONVENTIONS §5).

One strong chain proving the whole "otklik" orchestration (TZ §9, §24):

    active user with consent + LLM key + hh source key
    -> POST /applications/apply (no cover letter supplied)
    -> cover letter generated (ai mocked at its boundary)
    -> source apply called (mocked at the SourceConnector boundary)
    -> application persisted in the 'sent' stage with the source external ref
    -> a notification row exists
    -> an audit event exists

Plus the consent gate: applying without an active personal-data consent is 403.

External effects are mocked only at their adapter boundaries (``generate_cover_letter``
and ``HHConnector.apply``); the DB, notifications and compliance run for real.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.ai.cover_letter import CoverLetter
from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus
from src.modules.sources.connectors.base import ApplyResult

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


async def _grant_consent(client, auth, consent_type: str) -> None:
    res = await client.post(
        "/api/v1/compliance/consents",
        headers=auth,
        json={"consent_type": consent_type, "version": "v1", "granted": True},
    )
    assert res.status_code == 200, res.text


async def _credential(client, auth, *, kind: str, provider: str) -> None:
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": kind, "provider": provider, "payload": {"api_key": "tok-ABCD1234WXYZ"}},
    )
    assert res.status_code == 200, res.text


async def _resume(client, auth) -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "10 years Python, FastAPI."},
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def test_apply_pipeline_end_to_end(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _grant_consent(client, auth, "personal_data")
    await _grant_consent(client, auth, "auto_apply")
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    resume_id = await _resume(client, auth)

    # Mock the LLM at the ai boundary the pipeline calls (no cover letter supplied).
    async def _fake_generate(
        *, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None
    ):
        assert "Python" in resume_content
        assert vacancy_title == "Senior Backend Engineer"
        assert "FastAPI" in vacancy_text
        assert provider == "anthropic"
        assert api_key
        assert base_url is None  # no base_url on the resolved anthropic credential
        return CoverLetter(text="Generated cover letter body.", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter",
        _fake_generate,
    )

    # Mock the source at the SourceConnector boundary (registry + resolution stay real).
    captured: dict = {}

    async def _fake_apply(self, vacancy_id, cover, *, credential):
        assert self.name == "hh"  # the real connector resolved from the registry
        captured["vacancy_id"] = vacancy_id
        captured["cover"] = cover
        captured["api_key"] = credential.api_key
        return ApplyResult(ok=True, external_ref="hh-negotiation-789")

    monkeypatch.setattr(
        "src.modules.sources.connectors.hh.HHConnector.apply", _fake_apply
    )

    res = await client.post(
        "/api/v1/applications/apply",
        headers=auth,
        json={
            "resume_id": resume_id,
            "source": "hh",
            "vacancy_id": "12345",
            "vacancy_title": "Senior Backend Engineer",
            "vacancy_text": "We need FastAPI and async SQLAlchemy.",
            "auto_apply": True,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]

    # Application persisted in 'sent' with the generated letter + source external ref.
    assert data["stage"] == "sent"
    assert data["external_ref"] == "hh-negotiation-789"
    assert data["cover_letter"] == "Generated cover letter body."

    # The connector received the generated letter and the resolved owner token.
    assert captured["vacancy_id"] == "12345"
    assert captured["cover"] == "Generated cover letter body."
    assert captured["api_key"] == "tok-ABCD1234WXYZ"

    # It is persisted and queryable as a 'sent' application.
    listed = await client.get("/api/v1/applications?stage=sent", headers=auth)
    assert len(listed.json()["data"]) == 1

    # A notification row exists for the owner (real notifications service).
    notes = await client.get("/api/v1/notifications", headers=auth)
    assert notes.status_code == 200
    types = [n["type"] for n in notes.json()["data"]]
    assert "application.status_changed" in types

    # An audit event was journaled (real compliance service).
    audit = await client.get("/api/v1/compliance/audit", headers=auth)
    assert audit.status_code == 200
    actions = [e["action"] for e in audit.json()["data"]]
    assert "application.sent" in actions


async def test_apply_without_consent_is_forbidden(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    # LLM + source keys present, but the personal-data consent is NOT granted.
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    resume_id = await _resume(client, auth)

    async def _never_apply(*_args, **_kwargs):  # pragma: no cover
        raise AssertionError("source apply must not run when consent is missing")

    monkeypatch.setattr("src.modules.sources.connectors.hh.HHConnector.apply", _never_apply)

    res = await client.post(
        "/api/v1/applications/apply",
        headers=auth,
        json={
            "resume_id": resume_id,
            "source": "hh",
            "vacancy_id": "12345",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "FastAPI.",
        },
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "consent_required"

    # Nothing was persisted: the gate fails before any row is created (boundary).
    listed = await client.get("/api/v1/applications", headers=auth)
    assert listed.json()["data"] == []
