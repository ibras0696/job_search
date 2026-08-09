"""Unit tests for SuperJob cabinet-resume and chat parsers."""

from __future__ import annotations

from src.modules.sj_web.domain.chats_parser import parse_chat_list, parse_chat_messages
from src.modules.sj_web.domain.resume_parser import extract_resume_ids


def test_extract_resume_ids_from_cabinet_markup():
    html = (
        '<a href="/rezume/backend-python-56636149.html">'
        'x</a> data-resume="56636149" &quot;resume&quot;:56636149 '
        '<a href="/rezume/other-70000001.html">y</a>'
    )
    assert extract_resume_ids(html) == ["56636149", "70000001"]


def test_extract_resume_ids_empty_when_none():
    assert extract_resume_ids("<html>no resumes</html>") == []


def test_parse_chat_list_joins_company_and_last_message():
    payload = {
        "data": [
            {
                "id": "74134845",
                "type": "chat",
                "attributes": {"updatedAt": "2026-07-14T14:55:16+03:00"},
                "relationships": {
                    "company": {"data": {"id": "11714", "type": "company"}},
                    "lastMessage": {"data": {"id": "m1", "type": "lastChatMessage"}},
                    "unreadMessageCounter": {"data": {"id": "c1", "type": "chatCounter"}},
                },
            }
        ],
        "included": [
            {"type": "company", "id": "11714", "attributes": {"title": "Налог-Сервис"}},
            {"type": "lastChatMessage", "id": "m1", "attributes": {"message": "Резюме отклонено"}},
            {"type": "chatCounter", "id": "c1", "attributes": {"unread": 2}},
        ],
    }
    rows = parse_chat_list(payload)
    assert rows[0]["id"] == "74134845"
    assert rows[0]["title"] == "Налог-Сервис"
    assert rows[0]["last_message_text"] == "Резюме отклонено"
    assert rows[0]["unread_count"] == 2


def test_parse_chat_messages_resolves_text_and_ownership():
    payload = {
        "data": [
            {
                "id": "msg-sys",
                "type": "chatMessage",
                "attributes": {"isCreatedByApplicant": False, "createdAt": "t2"},
                "relationships": {
                    "rejectMessage": {"data": {"id": "r1", "type": "rejectChatMessage"}},
                    "messageType": {"data": {"id": "reject", "type": "chatMessageTypeDictionary"}},
                    "hr": {"data": {"id": "hr1", "type": "hr"}},
                },
            },
            {
                "id": "msg-own",
                "type": "chatMessage",
                "attributes": {"isCreatedByApplicant": True, "createdAt": "t1"},
                "relationships": {
                    "simpleMessage": {"data": {"id": "s1", "type": "simpleChatMessage"}},
                },
            },
        ],
        "included": [
            {"type": "rejectChatMessage", "id": "r1", "attributes": {"message": None}},
            {"type": "chatMessageTypeDictionary", "id": "reject", "attributes": {"defaultLabel": "Отказ"}},
            {"type": "hr", "id": "hr1", "attributes": {"firstName": "Ирина", "lastName": "Венидиктова"}},
            {"type": "simpleChatMessage", "id": "s1", "attributes": {"message": "Здравствуйте!"}},
        ],
    }
    detail = parse_chat_messages(payload, "74134845")
    assert detail["id"] == "74134845"
    # data is newest-first; parser reverses to chronological order.
    assert [m["id"] for m in detail["messages"]] == ["msg-own", "msg-sys"]
    own, system = detail["messages"]
    assert own["text"] == "Здравствуйте!"
    assert own["is_own"] is True
    assert system["text"] == "Отказ"  # system message falls back to type label
    assert system["author_name"] == "Ирина Венидиктова"
