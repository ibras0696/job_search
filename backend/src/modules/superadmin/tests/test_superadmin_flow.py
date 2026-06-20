"""Scenario tests for `superadmin` on a real DB (TZ §11, CONVENTIONS §5).

End-to-end through every layer: an admin lists pending users, approves one (it
becomes active), blocks then unblocks a user, and reads platform KPIs over seeded
data. Role-gating is mandatory: a normal user calling any superadmin endpoint
gets 403, and an unauthenticated caller gets 401.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserRole, UserStatus

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _register(client, email: str) -> None:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD, "consent_version": CURRENT_POLICY_VERSION},
    )
    assert res.status_code == 200, res.text


async def _login(client, email: str) -> str:
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["access_token"]


async def _set(db_session, email: str, **values) -> str:
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(update(User).where(User.id == user.id).values(**values))
    await db_session.commit()
    return str(user.id)


async def _admin_auth(client, db_session, email: str) -> dict[str, str]:
    await _register(client, email)
    await _set(db_session, email, role=UserRole.SUPERADMIN, status=UserStatus.ACTIVE)
    token = await _login(client, email)
    return {"Authorization": f"Bearer {token}"}


async def _active_auth(client, db_session, email: str) -> dict[str, str]:
    await _register(client, email)
    await _set(db_session, email, status=UserStatus.ACTIVE)
    token = await _login(client, email)
    return {"Authorization": f"Bearer {token}"}


async def test_admin_lists_pending_then_approves(client, db_session):
    admin = await _admin_auth(client, db_session, "admin1@example.com")
    await _register(client, "pending1@example.com")  # stays pending
    target_id = (
        await db_session.execute(select(User).where(User.email == "pending1@example.com"))
    ).scalar_one().id

    # Admin lists pending users and finds the registrant.
    res = await client.get("/api/v1/superadmin/users?status=pending", headers=admin)
    assert res.status_code == 200, res.text
    page = res.json()["data"]
    assert any(u["id"] == str(target_id) for u in page["items"])
    assert all(u["status"] == "pending" for u in page["items"])

    # Approve it -> becomes active.
    res = await client.post(
        f"/api/v1/superadmin/users/{target_id}/approve", headers=admin
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["status"] == "active"

    # It no longer shows under the pending filter.
    res = await client.get("/api/v1/superadmin/users?status=pending", headers=admin)
    assert all(u["id"] != str(target_id) for u in res.json()["data"]["items"])


async def test_block_then_unblock_cycle(client, db_session):
    admin = await _admin_auth(client, db_session, "admin2@example.com")
    await _register(client, "victim@example.com")
    await _set(db_session, "victim@example.com", status=UserStatus.ACTIVE)
    target_id = (
        await db_session.execute(select(User).where(User.email == "victim@example.com"))
    ).scalar_one().id

    res = await client.post(
        f"/api/v1/superadmin/users/{target_id}/block",
        headers=admin,
        json={"reason": "spam"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["status"] == "blocked"

    res = await client.post(
        f"/api/v1/superadmin/users/{target_id}/unblock", headers=admin
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["status"] == "active"


async def test_cannot_approve_already_active(client, db_session):
    admin = await _admin_auth(client, db_session, "admin3@example.com")
    # Register + activate a user, then try to approve it again -> 409 not_pending.
    await _register(client, "active1@example.com")
    target_id = await _set(db_session, "active1@example.com", status=UserStatus.ACTIVE)
    res = await client.post(
        f"/api/v1/superadmin/users/{target_id}/approve", headers=admin
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "not_pending"


async def test_cannot_moderate_admin(client, db_session):
    admin = await _admin_auth(client, db_session, "admin4@example.com")
    other_admin_id = await _set(
        db_session,
        "admin4@example.com",
        role=UserRole.SUPERADMIN,
    )
    res = await client.post(
        f"/api/v1/superadmin/users/{other_admin_id}/block", headers=admin
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "cannot_moderate_admin"


async def test_overview_kpis_over_seeded_data(client, db_session):
    admin = await _admin_auth(client, db_session, "admin5@example.com")
    await _register(client, "ovpending@example.com")  # 1 pending
    await _register(client, "ovactive@example.com")
    await _set(db_session, "ovactive@example.com", status=UserStatus.ACTIVE)
    await _register(client, "ovblocked@example.com")
    await _set(db_session, "ovblocked@example.com", status=UserStatus.BLOCKED)

    res = await client.get("/api/v1/superadmin/overview", headers=admin)
    assert res.status_code == 200, res.text
    kpis = res.json()["data"]
    # admin5 (active) + ovactive (active) = 2 active, 1 pending, 1 blocked, 4 total.
    assert kpis["pending_users"] == 1
    assert kpis["blocked_users"] == 1
    assert kpis["active_users"] == 2
    assert kpis["total_users"] == 4
    assert kpis["total_applications"] == 0


async def test_normal_user_gets_403_on_every_endpoint(client, db_session):
    user = await _active_auth(client, db_session, "plain@example.com")
    await _register(client, "someone@example.com")
    target_id = (
        await db_session.execute(select(User).where(User.email == "someone@example.com"))
    ).scalar_one().id

    assert (await client.get("/api/v1/superadmin/users", headers=user)).status_code == 403
    assert (await client.get("/api/v1/superadmin/overview", headers=user)).status_code == 403
    assert (
        await client.post(f"/api/v1/superadmin/users/{target_id}/approve", headers=user)
    ).status_code == 403
    assert (
        await client.post(f"/api/v1/superadmin/users/{target_id}/block", headers=user)
    ).status_code == 403
    assert (
        await client.post(f"/api/v1/superadmin/users/{target_id}/unblock", headers=user)
    ).status_code == 403


async def test_superadmin_endpoints_require_auth(client):
    assert (await client.get("/api/v1/superadmin/users")).status_code == 401
    assert (await client.get("/api/v1/superadmin/overview")).status_code == 401
