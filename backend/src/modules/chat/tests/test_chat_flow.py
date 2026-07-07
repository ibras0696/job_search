"""Scenario tests for `chat` on a real DB (TZ §18, CONVENTIONS §5).

Full chain through every layer: an active user with an LLM credential starts a
conversation -> posts a user message -> the assistant reply is generated (LLM
mocked at the ``assistant`` boundary, per CONVENTIONS §5) and persisted ->
fetching the conversation returns both messages in order. Owner scoping and the
auth gate are checked too.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.models import User, UserStatus
from src.modules.chat.assistant import AssistantReply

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


async def _llm_credential(client, auth) -> None:
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={
            "kind": "llm",
            "provider": "anthropic",
            "payload": {"api_key": "sk-test-ABCDWXYZ1234"},
        },
    )
    assert res.status_code == 200, res.text


async def _start_conversation(client, auth, title: str = "Job hunt") -> str:
    res = await client.post(
        "/api/v1/chat/conversations", headers=auth, json={"title": title}
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def test_start_post_message_and_history(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)
    conversation_id = await _start_conversation(client, auth, "Senior backend roles")

    async def _fake_reply(
        *, history, provider, api_key, base_url=None, resume_context=None  # noqa: ARG001
    ):
        # The user turn we just posted is the last item in the history.
        assert history[-1].role == "user"
        assert history[-1].content == "Find me Python backend roles."
        assert provider == "anthropic"
        assert api_key  # resolved credential key passed through
        assert base_url is None
        return AssistantReply(text="Here are three strong matches.", model="claude-sonnet-4-5")

    monkeypatch.setattr("src.modules.chat.service.generate_reply", _fake_reply)

    res = await client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        headers=auth,
        json={"content": "Find me Python backend roles."},
    )
    assert res.status_code == 200, res.text
    reply = res.json()["data"]
    assert reply["role"] == "assistant"
    assert reply["content"] == "Here are three strong matches."

    # Fetching the conversation shows both turns, user first then assistant.
    res = await client.get(
        f"/api/v1/chat/conversations/{conversation_id}", headers=auth
    )
    assert res.status_code == 200
    messages = res.json()["data"]["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "Find me Python backend roles."
    assert messages[1]["content"] == "Here are three strong matches."

    # The list rolls up the message count.
    res = await client.get("/api/v1/chat/conversations", headers=auth)
    assert res.status_code == 200
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["message_count"] == 2


async def test_post_message_without_llm_credential_fails(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    conversation_id = await _start_conversation(client, auth)
    res = await client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        headers=auth,
        json={"content": "Hello?"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "llm_credential_missing"

    res = await client.get(
        f"/api/v1/chat/conversations/{conversation_id}", headers=auth
    )
    assert res.status_code == 200
    messages = res.json()["data"]["messages"]
    assert [m["role"] for m in messages] == ["user"]
    assert messages[0]["content"] == "Hello?"


async def test_delete_soft_deletes_conversation(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    conversation_id = await _start_conversation(client, auth)

    res = await client.delete(
        f"/api/v1/chat/conversations/{conversation_id}", headers=auth
    )
    assert res.status_code == 200
    assert res.json()["data"]["deleted"] is True

    # It is gone from listing and fetching.
    res = await client.get("/api/v1/chat/conversations", headers=auth)
    assert res.json()["data"] == []
    res = await client.get(
        f"/api/v1/chat/conversations/{conversation_id}", headers=auth
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "chat_conversation_not_found"


async def test_owner_scoping_hides_other_users_conversation(client, db_session):
    token_a = await _active_token(client, db_session, "chat_a@example.com")
    token_b = await _active_token(client, db_session, "chat_b@example.com")
    auth_a = {"Authorization": f"Bearer {token_a}"}
    conversation_id = await _start_conversation(client, auth_a)

    res = await client.get(
        f"/api/v1/chat/conversations/{conversation_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "chat_conversation_not_found"


async def test_chat_requires_auth(client):
    assert (await client.get("/api/v1/chat/conversations")).status_code == 401
