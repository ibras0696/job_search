"""Scenario tests for `notifications` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: ``notify()`` persists an unread notification ->
``GET /notifications`` shows it -> ``read-all`` clears it -> ``unread-count`` is
0. Owner scoping is enforced, and email fan-out is asserted at the EmailSender
boundary (mocked, never a real network call).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import select, update

from src.modules.auth.domain.rules import CURRENT_POLICY_VERSION
from src.modules.auth.models import User, UserStatus
from src.modules.notifications.models import NotificationType
from src.modules.notifications.service import NotificationsService

if TYPE_CHECKING:
    from src.modules.notifications.email.base import EmailMessage

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _active_user(client, db_session, email: str):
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
    return user.id, res.json()["data"]["access_token"]


class _SpyBroadcaster:
    """Fake Broadcaster capturing pushes instead of touching a live socket."""

    def __init__(self) -> None:
        self.pushes: list[tuple[str, dict]] = []

    async def send_to_owner(self, owner_id: str, payload: dict) -> None:
        self.pushes.append((owner_id, payload))


class _SpyEmailSender:
    """Fake EmailSender capturing messages at the adapter boundary."""

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> None:
        self.sent.append(message)


async def test_notify_persist_list_read_all_flow(client, db_session, random_email):
    user_id, token = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    broadcaster = _SpyBroadcaster()
    email = _SpyEmailSender()
    service = NotificationsService(broadcaster=broadcaster, email_sender=email)

    # notify() persists an unread row AND pushes via the broadcaster + email.
    view = await service.notify(
        user_id,
        NotificationType.APPLICATION_STATUS_CHANGED,
        title="Your application moved",
        body="draft -> sent",
        payload={"application_id": "abc", "stage": "sent"},
        email=True,
    )
    assert view.is_read is False
    assert broadcaster.pushes == [(str(user_id), view.model_dump(mode="json"))]
    assert len(email.sent) == 1
    assert email.sent[0].subject == "Your application moved"

    # GET /notifications shows it, newest first, with the payload intact.
    res = await client.get("/api/v1/notifications", headers=auth)
    assert res.status_code == 200, res.text
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["type"] == "application.status_changed"
    assert items[0]["payload"]["stage"] == "sent"
    assert items[0]["is_read"] is False

    # unread-count reflects the single unread notification.
    res = await client.get("/api/v1/notifications/unread-count", headers=auth)
    assert res.json()["data"]["count"] == 1

    # read-all clears everything; unread-count drops to 0.
    res = await client.post("/api/v1/notifications/read-all", headers=auth)
    assert res.status_code == 200
    assert res.json()["data"]["count"] == 0

    res = await client.get("/api/v1/notifications/unread-count", headers=auth)
    assert res.json()["data"]["count"] == 0

    # The unread filter now returns nothing; the full list still has the read row.
    unread = await client.get("/api/v1/notifications?unread=true", headers=auth)
    assert unread.json()["data"] == []
    full = await client.get("/api/v1/notifications", headers=auth)
    assert len(full.json()["data"]) == 1
    assert full.json()["data"][0]["is_read"] is True


async def test_mark_single_read_and_owner_scoping(client, db_session):
    owner_a, token_a = await _active_user(client, db_session, "notifa@example.com")
    _owner_b, token_b = await _active_user(client, db_session, "notifb@example.com")
    service = NotificationsService(broadcaster=_SpyBroadcaster(), email_sender=_SpyEmailSender())

    view = await service.notify(owner_a, NotificationType.SYSTEM_ALERT, title="Heads up")

    # User B cannot read user A's notification, and does not see it in the feed.
    res = await client.post(
        f"/api/v1/notifications/{view.id}/read",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "notification_not_found"

    res = await client.get(
        "/api/v1/notifications", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res.json()["data"] == []

    # User A marks it read via the single-item endpoint.
    res = await client.post(
        f"/api/v1/notifications/{view.id}/read",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 200
    assert res.json()["data"]["is_read"] is True


async def test_list_requires_auth(client):
    res = await client.get("/api/v1/notifications")
    assert res.status_code == 401
