"""Scenario tests for `monitoring` on a real DB (TZ §18, CONVENTIONS §5).

Seed the run journal + AI telemetry for an owner, then read the monitoring
endpoints and assert the health tiles and run history aggregate correctly and
stay owner-scoped.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from src.modules.ai.models import AiUsageEvent
from src.modules.auth.models import User, UserStatus
from src.modules.monitoring.models import AgentRun

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _token(client, db_session, email: str) -> tuple[str, object]:
    await client.post("/api/v1/auth/register", json={"email": email, "password": _PASSWORD})
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.ACTIVE)
    )
    await db_session.commit()
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    return res.json()["data"]["access_token"], user.id


async def _seed(db_session, owner_id) -> None:
    now = datetime.now(UTC)
    db_session.add(
        AgentRun(
            owner_id=owner_id,
            kind="autopilot_scan",
            trigger="beat",
            status="ok",
            started_at=now,
            finished_at=now,
            duration_ms=160000,
            searched=5,
            screened_kept=2,
            screened_rejected=3,
            sent=2,
            skipped=3,
            failed=0,
            breakdown={"skip_reasons": {"not_relevant": 3}, "kept_titles": ["Python dev"]},
        )
    )
    db_session.add(
        AgentRun(
            owner_id=owner_id,
            kind="status_sync",
            trigger="beat",
            status="ok",
            started_at=now,
            finished_at=now,
            searched=4,
            breakdown={"checked": 4, "updated": 1},
        )
    )
    db_session.add(
        AiUsageEvent(
            user_id=owner_id,
            task="vacancy_screening",
            provider="timeweb",
            model="timeweb-agent",
            tokens_in=100,
            tokens_out=40,
            input_chars=500,
            output_chars=120,
            latency_ms=1200,
            ok=True,
            used_platform_key=False,
        )
    )
    await db_session.commit()


async def test_overview_aggregates_health_tiles(client, db_session, random_email):
    token, owner_id = await _token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _seed(db_session, owner_id)

    res = await client.get("/api/v1/monitoring/overview", headers=auth)
    assert res.status_code == 200, res.text
    data = res.json()["data"]

    assert data["clicker"]["sent_7d"] == 2
    assert data["clicker"]["runs_7d"] == 1  # only the autopilot run, not status_sync
    assert data["clicker"]["top_skip_reasons"]["not_relevant"] == 3
    assert data["clicker"]["last_run_status"] == "ok"

    assert data["screening"]["kept"] == 2
    assert data["screening"]["rejected"] == 3
    assert data["screening"]["keep_rate"] == 0.4

    assert data["ai"]["calls_7d"] == 1
    assert data["ai"]["ok_rate"] == 1.0
    assert data["ai"]["by_task"][0]["task"] == "vacancy_screening"

    assert data["session"]["status"] == "ok"


async def test_runs_list_and_detail(client, db_session, random_email):
    token, owner_id = await _token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _seed(db_session, owner_id)

    listing = await client.get("/api/v1/monitoring/runs", headers=auth)
    assert listing.status_code == 200, listing.text
    body = listing.json()["data"]
    assert body["total"] == 2
    run_id = next(r["id"] for r in body["runs"] if r["kind"] == "autopilot_scan")

    # Filter by kind.
    only_sync = await client.get("/api/v1/monitoring/runs?kind=status_sync", headers=auth)
    assert only_sync.json()["data"]["total"] == 1

    detail = await client.get(f"/api/v1/monitoring/runs/{run_id}", headers=auth)
    assert detail.status_code == 200, detail.text
    assert detail.json()["data"]["breakdown"]["skip_reasons"]["not_relevant"] == 3


async def test_monitoring_is_owner_scoped(client, db_session):
    _token_a, owner_a = await _token(client, db_session, "mon-a@example.com")
    token_b, _ = await _token(client, db_session, "mon-b@example.com")
    await _seed(db_session, owner_a)

    res = await client.get(
        "/api/v1/monitoring/runs", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res.json()["data"]["total"] == 0  # B sees none of A's runs


async def test_monitoring_requires_auth(client):
    assert (await client.get("/api/v1/monitoring/overview")).status_code == 401
