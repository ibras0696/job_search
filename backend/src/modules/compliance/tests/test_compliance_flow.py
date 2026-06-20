"""Scenario tests for `compliance` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: an active user grants a personal_data consent ->
GET shows it active -> revokes it -> GET shows it inactive. The audit use-case
appends an event that the owner-scoped audit endpoint returns. Owner scoping and
the auth gate are enforced.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus
from src.modules.compliance.service import ComplianceService

if TYPE_CHECKING:
    import uuid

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


async def _user_id(db_session, email: str) -> uuid.UUID:
    return (await db_session.execute(select(User).where(User.email == email))).scalar_one().id


async def test_grant_show_revoke_consent(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    # No consents recorded by this module yet.
    res = await client.get("/api/v1/compliance/consents", headers=auth)
    assert res.status_code == 200, res.text
    assert res.json()["data"] == []

    # Grant a personal_data consent.
    res = await client.post(
        "/api/v1/compliance/consents",
        headers=auth,
        json={"consent_type": "personal_data", "version": "1.0", "granted": True},
    )
    assert res.status_code == 200, res.text
    granted = res.json()["data"]
    assert granted["active"] is True
    assert granted["version"] == "1.0"
    assert granted["revoked_at"] is None

    # GET shows it active.
    res = await client.get("/api/v1/compliance/consents", headers=auth)
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["consent_type"] == "personal_data"
    assert items[0]["active"] is True

    # Revoke it.
    res = await client.post(
        "/api/v1/compliance/consents/personal_data/revoke", headers=auth
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["active"] is False

    # GET now shows it inactive (one current record per type, revoked).
    res = await client.get("/api/v1/compliance/consents", headers=auth)
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["active"] is False
    assert items[0]["revoked_at"] is not None


async def test_grant_twice_supersedes_in_place(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    for version in ("1.0", "2.0"):
        res = await client.post(
            "/api/v1/compliance/consents",
            headers=auth,
            json={"consent_type": "personal_data", "version": version},
        )
        assert res.status_code == 200, res.text
    items = (await client.get("/api/v1/compliance/consents", headers=auth)).json()["data"]
    assert len(items) == 1
    assert items[0]["version"] == "2.0"
    assert items[0]["active"] is True


async def test_revoke_missing_consent_is_not_found(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/compliance/consents/marketing/revoke",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "consent_not_found"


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


async def test_consent_grant_writes_audit_trail(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/compliance/consents",
        headers=auth,
        json={"consent_type": "personal_data", "version": "1.0"},
    )
    await client.post("/api/v1/compliance/consents/personal_data/revoke", headers=auth)

    events = (await client.get("/api/v1/compliance/audit", headers=auth)).json()["data"]
    actions = {e["action"] for e in events}
    assert "consent.granted" in actions
    assert "consent.revoked" in actions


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


async def test_consents_are_owner_scoped(client, db_session):
    token_a = await _active_token(client, db_session, "consenta@example.com")
    token_b = await _active_token(client, db_session, "consentb@example.com")
    await client.post(
        "/api/v1/compliance/consents",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"consent_type": "marketing", "version": "1.0"},
    )
    b_items = (
        await client.get(
            "/api/v1/compliance/consents", headers={"Authorization": f"Bearer {token_b}"}
        )
    ).json()["data"]
    assert b_items == []


async def test_compliance_requires_auth(client):
    assert (await client.get("/api/v1/compliance/consents")).status_code == 401
    assert (await client.get("/api/v1/compliance/audit")).status_code == 401
