"""Scenario tests for the `hh_web` module on a real DB (CONVENTIONS §5).

Full chain with hh.ru's HTTP mocked at the client boundary (never the
network): import a session from a pasted curl, list chats, read one, send a
message (blocked when not writable), and submit an application.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.common.exceptions import BadRequestError, ConflictError
from src.modules.auth.models import User, UserStatus
from src.modules.hh_web.client import HhWebApplyResult, HhWebClient
from src.modules.hh_web.domain.curl_parser import parse_curl
from src.modules.hh_web.service import HhWebService

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"
_FAKE_CURL = (
    "curl 'https://hh.ru/' "
    "-H 'cookie: hhtoken=tok-1; hhrole=anonymous; hhuid=uid-1; _xsrf=xsrf-1' "
    "-H 'user-agent: TestAgent/1.0'"
)


async def _active_user(client, db_session, email: str) -> tuple[str, str]:
    """Register + activate a user, return (access_token, user_id)."""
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
    return res.json()["data"]["access_token"], str(user.id)


async def test_import_session_stores_masked_credential(client, db_session, random_email):
    token, _ = await _active_user(client, db_session, random_email)

    res = await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["provider"] == "hh_web"
    assert data["auth_type"] == "hh_cookie_session"
    assert data["masked"].startswith("••••")


async def test_reimporting_session_updates_in_place_and_keeps_resume_id(
    client, db_session, random_email
):
    """Re-pasting a curl (fresh cookies) must not orphan an already-saved
    hh_resume_id in a second, newly-"current" row - it should update the same
    credential (TZ: this was the actual bug behind a resume-id "reset")."""
    token, _ = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    first = await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL, "hh_resume_id": "abc123"},
        headers=auth,
    )
    assert first.status_code == 200, first.text
    first_id = first.json()["data"]["id"]
    assert first.json()["data"]["meta"]["hh_resume_id"] == "abc123"

    # Re-connect with a fresh curl, resume id left blank (as users naturally do).
    second_curl = (
        "curl 'https://hh.ru/' "
        "-H 'cookie: hhtoken=tok-2; hhrole=anonymous; hhuid=uid-2; _xsrf=xsrf-2' "
        "-H 'user-agent: TestAgent/2.0'"
    )
    second = await client.post(
        "/api/v1/hh-web/session",
        json={"raw": second_curl},
        headers=auth,
    )
    assert second.status_code == 200, second.text
    assert second.json()["data"]["id"] == first_id  # same row, not a new one
    assert second.json()["data"]["meta"]["hh_resume_id"] == "abc123"  # preserved

    listed = await client.get("/api/v1/credentials", headers=auth)
    hh_web_rows = [c for c in listed.json()["data"] if c["provider"] == "hh_web"]
    assert len(hh_web_rows) == 1


async def test_list_resumes_lets_owner_pick_by_title(
    client, db_session, random_email, monkeypatch
):
    """List + select spares the owner from copying a hash out of a URL by hand."""
    token, _ = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/hh-web/session", json={"raw": _FAKE_CURL}, headers=auth
    )

    fake_html = (
        '<html><body><div data-qa="resume" data-qa-id="281123064" '
        'data-qa-title="Backend-разработчик">'
        '<a data-qa="resume-card-link-38c5ce08ff10c198">open</a></div></body></html>'
    )

    async def _fake_list_resumes(self):  # noqa: ARG001 - bound as HhWebClient.list_resumes
        return fake_html

    monkeypatch.setattr(HhWebClient, "list_resumes", _fake_list_resumes)

    res = await client.get("/api/v1/hh-web/resumes", headers=auth)
    assert res.status_code == 200, res.text
    items = res.json()["data"]["items"]
    assert items == [
        {"id": "281123064", "title": "Backend-разработчик", "hash": "38c5ce08ff10c198"}
    ]

    selected = await client.post(
        "/api/v1/hh-web/resumes/select",
        json={"resume_hash": "38c5ce08ff10c198"},
        headers=auth,
    )
    assert selected.status_code == 200, selected.text
    assert selected.json()["data"]["meta"]["hh_resume_id"] == "38c5ce08ff10c198"


async def test_select_resume_without_a_session_fails_clearly(
    client, db_session, random_email
):
    token, _ = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    res = await client.post(
        "/api/v1/hh-web/resumes/select",
        json={"resume_hash": "abc"},
        headers=auth,
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "hh_web_session_missing"


async def test_import_session_rejects_curl_without_auth_cookies():
    with pytest.raises(BadRequestError) as exc:
        parse_curl("curl 'https://hh.ru/' -H 'cookie: guest_id=abc'")
    assert exc.value.code == "hh_web_curl_not_authenticated"


async def test_delete_resume_clears_matching_stored_id(
    client, db_session, random_email, monkeypatch
):
    """Deleting the currently-selected resume must not leave a dangling hash
    behind for search/autopilot to keep trying to apply with."""
    token, _ = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL, "hh_resume_id": "abc123"},
        headers=auth,
    )

    deleted_hash = None

    async def _fake_delete_resume(self, resume_hash):  # noqa: ARG001
        nonlocal deleted_hash
        deleted_hash = resume_hash

    monkeypatch.setattr(HhWebClient, "delete_resume", _fake_delete_resume)

    res = await client.delete("/api/v1/hh-web/resumes/abc123", headers=auth)
    assert res.status_code == 200, res.text
    assert res.json()["data"] == {"deleted": True}
    assert deleted_hash == "abc123"

    listed = await client.get("/api/v1/credentials", headers=auth)
    hh_web = next(c for c in listed.json()["data"] if c["provider"] == "hh_web")
    assert "hh_resume_id" not in (hh_web["meta"] or {})


async def test_delete_resume_keeps_stored_id_when_a_different_resume_is_deleted(
    client, db_session, random_email, monkeypatch
):
    token, _ = await _active_user(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL, "hh_resume_id": "abc123"},
        headers=auth,
    )

    async def _fake_delete_resume(self, resume_hash):  # noqa: ARG001
        return None

    monkeypatch.setattr(HhWebClient, "delete_resume", _fake_delete_resume)

    res = await client.delete("/api/v1/hh-web/resumes/other-hash", headers=auth)
    assert res.status_code == 200, res.text

    listed = await client.get("/api/v1/credentials", headers=auth)
    hh_web = next(c for c in listed.json()["data"] if c["provider"] == "hh_web")
    assert hh_web["meta"]["hh_resume_id"] == "abc123"


async def test_list_and_read_chat(client, db_session, random_email, monkeypatch):
    token, _ = await _active_user(client, db_session, random_email)
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL},
        headers={"Authorization": f"Bearer {token}"},
    )

    async def _fake_list_chats(self):  # noqa: ARG001 - bound as HhWebClient.list_chats
        return {
            "chats": {"items": [{"id": 111, "unreadCount": 1, "lastMessage": {"text": "hi"}}]},
            "chatsDisplayInfo": {"111": {"title": "Backend dev", "subtitle": "Acme"}},
        }

    async def _fake_get_chat(self, chat_id):  # noqa: ARG001 - bound as HhWebClient.get_chat
        return {
            "chat": {
                "id": int(chat_id),
                "currentParticipantId": "me-1",
                "writePossibility": {"name": "ENABLED_FOR_ALL"},
                "messages": {
                    "items": [
                        {"id": 1, "text": "hello", "participantId": "them-2", "participantDisplay": {"name": "Acme"}},
                        {"id": 2, "text": "hi back", "participantId": "me-1", "participantDisplay": {"name": "Me"}},
                    ]
                },
            }
        }

    monkeypatch.setattr(HhWebClient, "list_chats", _fake_list_chats)
    monkeypatch.setattr(HhWebClient, "get_chat", _fake_get_chat)

    res = await client.get("/api/v1/hh-web/chats", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200, res.text
    items = res.json()["data"]["items"]
    assert items == [
        {
            "id": "111",
            "title": "Backend dev",
            "subtitle": "Acme",
            "unread_count": 1,
            "last_message_text": "hi",
            "last_activity_time": None,
        }
    ]

    res = await client.get(
        "/api/v1/hh-web/chats/111", headers={"Authorization": f"Bearer {token}"}
    )
    assert res.status_code == 200, res.text
    detail = res.json()["data"]
    assert detail["can_write"] is True
    assert detail["messages"][0]["text"] == "hello"
    assert detail["messages"][0]["is_own"] is False
    assert detail["messages"][1]["is_own"] is True


async def test_send_message_blocked_when_not_writable(client, db_session, random_email, monkeypatch):
    token, _ = await _active_user(client, db_session, random_email)
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL},
        headers={"Authorization": f"Bearer {token}"},
    )

    async def _fake_get_chat(self, chat_id):  # noqa: ARG001 - bound as HhWebClient.get_chat
        return {
            "chat": {
                "id": int(chat_id),
                "writePossibility": {
                    "name": "DISABLED_FOR_APPLICANT",
                    "writeDisabledReason": "WITHOUT_INVITATION",
                },
                "messages": {"items": []},
            }
        }

    sent = False

    async def _fake_send(self, chat_id, text):  # noqa: ARG001 - bound as HhWebClient.send_message
        nonlocal sent
        sent = True
        return {}

    monkeypatch.setattr(HhWebClient, "get_chat", _fake_get_chat)
    monkeypatch.setattr(HhWebClient, "send_message", _fake_send)

    service = HhWebService()
    user = (
        await db_session.execute(select(User).where(User.email == random_email))
    ).scalar_one()

    with pytest.raises(ConflictError) as exc:
        await service.send_message(user.id, "111", "hello")
    assert exc.value.code == "hh_web_chat_not_writable"
    assert sent is False


async def test_apply_reports_success(client, db_session, random_email, monkeypatch):
    token, _ = await _active_user(client, db_session, random_email)
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _FAKE_CURL},
        headers={"Authorization": f"Bearer {token}"},
    )

    async def _fake_apply(self, vacancy_id, resume_hash, cover_letter):  # noqa: ARG001 - bound as HhWebClient.apply
        assert vacancy_id == "12345"
        assert resume_hash == "abc123"
        assert cover_letter == "Hello!"
        return HhWebApplyResult(ok=True)

    monkeypatch.setattr(HhWebClient, "apply", _fake_apply)

    res = await client.post(
        "/api/v1/hh-web/applications/apply",
        json={"vacancy_id": "12345", "resume_hash": "abc123", "cover_letter": "Hello!"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"] == {"ok": True, "needs_additional_info": False, "detail": None}


async def test_interpret_apply_response_flags_non_success_for_review():
    import httpx

    from src.modules.hh_web.client import _interpret_apply_response

    ok = _interpret_apply_response(httpx.Response(200, text=""))
    assert ok.ok is True
    assert ok.needs_additional_info is False

    unexpected = _interpret_apply_response(httpx.Response(200, text='{"error": "some form"}'))
    assert unexpected.ok is False
    assert unexpected.needs_additional_info is True
    assert unexpected.raw_snippet
