"""Scenario tests for the `auth` module on a real DB (TZ §18, CONVENTIONS §5).

One case = a full chain. Covers register → pending → approve → login → me, and
the pending/blocked login gates.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import ModerationRequest, ModerationStatus, User, UserStatus

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _register(client, email: str):
    return await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD, "consent_version": CURRENT_POLICY_VERSION},
    )


async def _approve(db_session, email: str) -> None:
    """Simulate the superadmin moderation decision (S1)."""
    user = (await db_session.execute(_select_user(email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.ACTIVE)
    )
    await db_session.execute(
        update(ModerationRequest)
        .where(ModerationRequest.user_id == user.id)
        .values(status=ModerationStatus.APPROVED)
    )
    await db_session.commit()


def _select_user(email: str):
    from sqlalchemy import select

    return select(User).where(User.email == email)


async def test_register_pending_approve_login_me(client, db_session, random_email):
    # Register → pending account + moderation request + consents persisted.
    res = await _register(client, random_email)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["ok"] is True
    assert body["data"]["status"] == "pending"

    # Pending cannot log in (403 with a clear code).
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": random_email, "password": _PASSWORD, "remember": False},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "account_pending"

    # Moderator approves.
    await _approve(db_session, random_email)

    # Now login succeeds, sets cookies, returns access token + user.
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": random_email, "password": _PASSWORD, "remember": True},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["access_token"]
    assert data["user"]["status"] == "active"
    assert "jp_access" in res.cookies or any("jp_access" in c for c in res.cookies)

    # /auth/me with the Bearer token returns the active user.
    token = data["access_token"]
    res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["data"]["email"] == random_email


async def test_blocked_user_cannot_login(client, db_session, random_email):
    await _register(client, random_email)
    user = (await db_session.execute(_select_user(random_email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.BLOCKED)
    )
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/login",
        json={"email": random_email, "password": _PASSWORD, "remember": False},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "account_blocked"


async def test_duplicate_registration_conflicts(client, random_email):
    assert (await _register(client, random_email)).status_code == 200
    res = await _register(client, random_email)
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "email_taken"


async def test_me_requires_authentication(client):
    res = await client.get("/api/v1/auth/me")
    assert res.status_code == 401


async def test_refresh_rotates_access_token(client, db_session, random_email):
    await _register(client, random_email)
    await _approve(db_session, random_email)
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": random_email, "password": _PASSWORD, "remember": True},
    )
    assert login.status_code == 200
    # Refresh cookie is scoped to /api/v1/auth; the test client retains it.
    res = await client.post("/api/v1/auth/refresh")
    assert res.status_code == 200, res.text
    assert res.json()["data"]["access_token"]


async def test_invalid_credentials_rejected(client, db_session, random_email):
    await _register(client, random_email)
    await _approve(db_session, random_email)
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": random_email, "password": "wrong-password", "remember": False},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_credentials"


async def test_unknown_uuid_me_unauthorized(client):
    """A well-formed token for a non-existent user is rejected (defensive)."""
    from src.modules.auth.security import make_access_token

    token = make_access_token(user_id=str(uuid.uuid4()), role="seeker")
    res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
