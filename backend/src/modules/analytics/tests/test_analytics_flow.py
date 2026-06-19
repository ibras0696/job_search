"""Scenario tests for `analytics` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: an active user creates a resume + several
applications, advances them to different funnel stages, then reads
GET /analytics/funnel and GET /analytics/overview and gets correct counts,
conversion rates and KPIs. Owner scoping and the empty case are exercised too.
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


async def _create_resume(client, auth, title="CV") -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": title, "source_kind": "text", "raw_text": "Python."},
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def _seed_application(client, auth, resume_id, ref, stages) -> None:
    """Create an application and walk it forward through ``stages`` in order."""
    res = await client.post(
        "/api/v1/applications",
        headers=auth,
        json={"resume_id": resume_id, "vacancy_ref": ref},
    )
    assert res.status_code == 200, res.text
    app_id = res.json()["data"]["id"]
    for stage in stages:
        res = await client.post(
            f"/api/v1/applications/{app_id}/transition",
            headers=auth,
            json={"target": stage},
        )
        assert res.status_code == 200, res.text


async def test_funnel_counts_and_conversions(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    # One stays draft, two reach sent, one reaches viewed, one reaches replied.
    await _seed_application(client, auth, resume_id, "hh:1", [])  # draft
    await _seed_application(client, auth, resume_id, "hh:2", ["sent"])
    await _seed_application(client, auth, resume_id, "hh:3", ["sent"])
    await _seed_application(client, auth, resume_id, "hh:4", ["sent", "viewed"])
    await _seed_application(client, auth, resume_id, "hh:5", ["sent", "viewed", "replied"])

    res = await client.get("/api/v1/analytics/funnel", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total"] == 5

    counts = {s["stage"]: s["count"] for s in data["stages"]}
    assert counts["draft"] == 1
    assert counts["sent"] == 2
    assert counts["viewed"] == 1
    assert counts["replied"] == 1
    assert counts["invited"] == 0

    # Reached-sent = sent+viewed+replied+invited = 2+1+1+0 = 4. Reached-replied = 1.
    # sent_to_replied = 1/4 = 0.25.
    assert data["sent_to_replied"] == 0.25
    # Reached-invited = 0 -> replied_to_invited = 0.
    assert data["replied_to_invited"] == 0.0


async def test_overview_kpis(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    await _seed_application(client, auth, resume_id, "hh:1", ["sent"])
    await _seed_application(client, auth, resume_id, "hh:2", ["sent", "viewed", "replied"])

    res = await client.get("/api/v1/analytics/overview", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total_applications"] == 2
    assert data["responses"] == 1  # the replied one
    assert data["response_rate"] == 0.5
    # Both in-flight applications use the same resume -> one active search.
    assert data["active_searches"] == 1


async def test_funnel_empty_is_all_zero(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    res = await client.get("/api/v1/analytics/funnel", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total"] == 0
    assert all(s["count"] == 0 for s in data["stages"])
    assert data["sent_to_replied"] == 0.0


async def test_analytics_is_owner_scoped(client, db_session):
    token_a = await _active_token(client, db_session, "anaa@example.com")
    token_b = await _active_token(client, db_session, "anab@example.com")
    auth_a = {"Authorization": f"Bearer {token_a}"}
    resume_id = await _create_resume(client, auth_a)
    await _seed_application(client, auth_a, resume_id, "hh:1", ["sent"])

    # User B sees an empty funnel - A's applications do not leak.
    res = await client.get(
        "/api/v1/analytics/funnel", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res.json()["data"]["total"] == 0


async def test_analytics_requires_auth(client):
    assert (await client.get("/api/v1/analytics/funnel")).status_code == 401
    assert (await client.get("/api/v1/analytics/overview")).status_code == 401
