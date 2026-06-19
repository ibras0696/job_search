"""Scenario tests for `applications` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: an active user creates a resume -> opens an
application ("otklik") from it -> advances it through the funnel (draft -> sent
-> viewed -> replied) -> the funnel summary reflects the move. Illegal jumps are
rejected by the domain rules, and owner scoping is enforced.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus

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


async def _create_resume(client, auth) -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "Python, FastAPI."},
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def test_full_funnel_flow(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    # Create an application from the resume + a vacancy reference.
    res = await client.post(
        "/api/v1/applications",
        headers=auth,
        json={
            "resume_id": resume_id,
            "vacancy_ref": "hh:vacancy:12345",
            "cover_letter": "I am a great fit.",
        },
    )
    assert res.status_code == 200, res.text
    app = res.json()["data"]
    app_id = app["id"]
    assert app["stage"] == "draft"

    # Advance through the funnel one legal step at a time.
    for target in ("sent", "viewed", "replied"):
        res = await client.post(
            f"/api/v1/applications/{app_id}/transition",
            headers=auth,
            json={"target": target},
        )
        assert res.status_code == 200, res.text
        assert res.json()["data"]["stage"] == target

    # Funnel summary reflects the application now sitting at "replied".
    res = await client.get("/api/v1/applications/funnel", headers=auth)
    assert res.status_code == 200
    summary = res.json()["data"]
    assert summary["total"] == 1
    assert summary["counts"]["replied"] == 1
    assert summary["counts"]["draft"] == 0

    # Filtering the list by stage finds it under "replied", not "sent".
    replied = await client.get("/api/v1/applications?stage=replied", headers=auth)
    assert len(replied.json()["data"]) == 1
    sent = await client.get("/api/v1/applications?stage=sent", headers=auth)
    assert len(sent.json()["data"]) == 0


async def test_illegal_transition_rejected(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)
    create = await client.post(
        "/api/v1/applications",
        headers=auth,
        json={"resume_id": resume_id, "vacancy_ref": "hh:vacancy:1"},
    )
    app_id = create.json()["data"]["id"]
    # draft -> invited is illegal (must go through sent/replied first).
    res = await client.post(
        f"/api/v1/applications/{app_id}/transition",
        headers=auth,
        json={"target": "invited"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "illegal_transition"


async def test_create_with_foreign_resume_is_not_found(client, db_session):
    token_a = await _active_token(client, db_session, "appa@example.com")
    token_b = await _active_token(client, db_session, "appb@example.com")
    resume_id = await _create_resume(client, {"Authorization": f"Bearer {token_a}"})
    # User B cannot create an application against user A's resume.
    res = await client.post(
        "/api/v1/applications",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"resume_id": resume_id, "vacancy_ref": "hh:vacancy:1"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "resume_not_found"


async def test_applications_require_auth(client):
    assert (await client.get("/api/v1/applications")).status_code == 401
