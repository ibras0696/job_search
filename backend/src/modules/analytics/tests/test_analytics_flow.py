"""Scenario tests for `analytics` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: an active user creates a resume + several
applications, advances them to different funnel stages, then reads
GET /analytics/funnel and GET /analytics/overview and gets correct counts,
conversion rates and KPIs. Owner scoping and the empty case are exercised too.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.models import User, UserStatus

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _active_token(client, db_session, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD},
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
    # Just created -> all activity is in the current 30d window, the prior window
    # is empty, so the trend reads as +100% (new momentum), not a fake constant.
    assert data["applications_delta"] == 1.0
    assert data["responses_delta"] == 1.0


async def test_overview_excludes_drafts_from_total_and_rate(
    client, db_session, random_email
):
    """A draft was never sent, so it must not inflate total_applications nor
    dilute response_rate (which would happen if total counted every row)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    await _seed_application(client, auth, resume_id, "hh:1", ["sent", "viewed", "replied"])
    await _seed_application(client, auth, resume_id, "hh:2", ["sent"])
    await _seed_application(client, auth, resume_id, "hh:3", [])  # draft, never sent

    res = await client.get("/api/v1/analytics/overview", headers=auth)
    data = res.json()["data"]
    assert data["total_applications"] == 2  # draft excluded
    assert data["responses"] == 1
    assert data["response_rate"] == 0.5  # 1/2, not 1/3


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


# ---------------------------------------------------------------------------
# Timeseries
# ---------------------------------------------------------------------------

async def test_timeseries_empty(client, db_session, random_email):
    """A new user with no applications gets a full zero-filled series."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    days = 14
    res = await client.get(f"/api/v1/analytics/timeseries?days={days}", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    points = data["points"]
    assert len(points) == days
    assert all(p["sent"] == 0 for p in points)
    assert all(p["replied"] == 0 for p in points)


async def test_timeseries_with_applications(client, db_session, random_email):
    """Applications in various stages show up correctly in the timeseries."""
    from src.modules.applications.domain.stages import FunnelStage
    from src.modules.applications.models import Application
    from src.modules.resumes.models import Resume

    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    # Get the user id from a fresh API call.
    user = (
        await db_session.execute(
            select(User).where(User.email == random_email)
        )
    ).scalar_one()

    # Create a resume directly.
    resume = Resume(owner_id=user.id, title="CV", source_kind="text", raw_text="Python.")
    db_session.add(resume)
    await db_session.flush()

    # Insert: 2 sent, 1 replied, 1 draft (should not appear in sent count).
    apps = [
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:ts1",
            stage=FunnelStage.SENT, source="hh",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:ts2",
            stage=FunnelStage.REPLIED, source="hh",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:ts3",
            stage=FunnelStage.DRAFT, source="hh",
        ),
    ]
    for app in apps:
        db_session.add(app)
    await db_session.commit()

    res = await client.get("/api/v1/analytics/timeseries?days=30", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    points = data["points"]
    assert len(points) == 30

    # All applications were created today - find today's point.
    from datetime import UTC, datetime
    today_str = datetime.now(UTC).date().isoformat()
    today_point = next(p for p in points if p["date"] == today_str)
    # sent = SENT + REPLIED (both are non-draft/failed), replied = REPLIED only.
    assert today_point["sent"] == 2
    assert today_point["replied"] == 1

    # All other points are zero-filled.
    other_points = [p for p in points if p["date"] != today_str]
    assert all(p["sent"] == 0 for p in other_points)


# ---------------------------------------------------------------------------
# By-platform
# ---------------------------------------------------------------------------

async def test_by_platform_empty(client, db_session, random_email):
    """No applications yields an empty platforms list."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/analytics/by-platform", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["platforms"] == []


async def test_by_platform_with_data(client, db_session, random_email):
    """Applications with source set show correct totals and reply_rates."""
    from src.modules.applications.domain.stages import FunnelStage
    from src.modules.applications.models import Application
    from src.modules.resumes.models import Resume

    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    user = (
        await db_session.execute(
            select(User).where(User.email == random_email)
        )
    ).scalar_one()

    resume = Resume(owner_id=user.id, title="CV", source_kind="text", raw_text="Python.")
    db_session.add(resume)
    await db_session.flush()

    # hh: 3 total, 2 replied (REPLIED + INVITED). remoteok: 2 total, 0 replied.
    apps = [
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:1",
            stage=FunnelStage.SENT, source="hh",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:2",
            stage=FunnelStage.REPLIED, source="hh",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="hh:3",
            stage=FunnelStage.INVITED, source="hh",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="ro:1",
            stage=FunnelStage.SENT, source="remoteok",
        ),
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="ro:2",
            stage=FunnelStage.VIEWED, source="remoteok",
        ),
        # NULL source - should be excluded from results.
        Application(
            owner_id=user.id, resume_id=resume.id, vacancy_ref="nk:1",
            stage=FunnelStage.SENT, source=None,
        ),
    ]
    for app in apps:
        db_session.add(app)
    await db_session.commit()

    res = await client.get("/api/v1/analytics/by-platform", headers=auth)
    assert res.status_code == 200, res.text
    platforms = res.json()["data"]["platforms"]

    # Only hh and remoteok returned (NULL excluded). Sorted descending by total.
    assert len(platforms) == 2
    by_source = {p["source"]: p for p in platforms}

    hh = by_source["hh"]
    assert hh["total"] == 3
    assert hh["replies"] == 2
    assert hh["reply_rate"] == round(2 / 3, 4)

    ro = by_source["remoteok"]
    assert ro["total"] == 2
    assert ro["replies"] == 0
    assert ro["reply_rate"] == 0.0

    # Descending by total: hh (3) first.
    assert platforms[0]["source"] == "hh"
    assert platforms[1]["source"] == "remoteok"
