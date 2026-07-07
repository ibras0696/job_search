"""Scenario tests for `compliance` on a real DB (TZ §18, CONVENTIONS §5).

The module exposes the append-only audit journal: ``record_event`` appends a
row that the owner-scoped audit endpoint returns. Owner scoping and the auth
gate are enforced.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import select, update

from src.modules.auth.models import User, UserStatus
from src.modules.compliance.service import ComplianceService

if TYPE_CHECKING:
    import uuid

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


async def _user_id(db_session, email: str) -> uuid.UUID:
    return (await db_session.execute(select(User).where(User.email == email))).scalar_one().id


async def test_record_event_appends_and_audit_returns_it(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    owner_id = await _user_id(db_session, random_email)

    # The append-only use-case writes one audit row.
    await ComplianceService().record_event(
        owner_id,
        action="application.create",
        entity_type="application",
        entity_id="hh:vacancy:42",
        meta={"source": "test"},
    )

    res = await client.get("/api/v1/compliance/audit", headers=auth)
    assert res.status_code == 200, res.text
    events = res.json()["data"]
    assert len(events) == 1
    assert events[0]["action"] == "application.create"
    assert events[0]["entity_type"] == "application"
    assert events[0]["entity_id"] == "hh:vacancy:42"
    assert events[0]["meta"] == {"source": "test"}


async def test_audit_is_owner_scoped(client, db_session):
    token_a = await _active_token(client, db_session, "compa@example.com")
    token_b = await _active_token(client, db_session, "compb@example.com")
    owner_a = await _user_id(db_session, "compa@example.com")
    await ComplianceService().record_event(
        owner_a, action="resume.analyze", entity_type="resume", entity_id="r1"
    )

    a_events = (
        await client.get(
            "/api/v1/compliance/audit", headers={"Authorization": f"Bearer {token_a}"}
        )
    ).json()["data"]
    b_events = (
        await client.get(
            "/api/v1/compliance/audit", headers={"Authorization": f"Bearer {token_b}"}
        )
    ).json()["data"]
    assert len(a_events) == 1
    assert b_events == []


async def test_compliance_requires_auth(client):
    assert (await client.get("/api/v1/compliance/audit")).status_code == 401
