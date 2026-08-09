"""Parse SuperJob chat list + messages into hh-compatible shapes.

The SuperJob web-session module mirrors ``hh_web`` one-to-one, so its chats must
come back in the SAME shape the hh chat UI already consumes
(``HhChatSummary`` / ``HhChatDetail`` / ``HhChatMessage``) - that lets the
frontend render both sources with one messenger component.

Both endpoints are JSON:API compound docs:
* ``GET chat/?include=company,lastMessage,unreadMessageCounter,status`` -> list.
* ``GET chatMessage/?filters[chat]=<id>&include=<message-subtypes>,hr`` -> thread.

A chatMessage's text lives in whichever sub-message relationship is set
(``simpleChatMessage.message`` for user text; system messages like reject /
vacancy_response carry a null message, so fall back to the message type's
``defaultLabel``, e.g. "Отказ"). Pure parsing, no I/O (CONVENTIONS §1).
"""

from __future__ import annotations

from typing import Any


def parse_chat_list(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten ``chat/`` into hh-style summaries (title/last message/unread)."""
    index = _index(payload.get("included"))
    out: list[dict[str, Any]] = []
    for item in payload.get("data") or []:
        if not isinstance(item, dict) or item.get("type") != "chat":
            continue
        rels = item.get("relationships") or {}
        company = _related(index, rels, "company")
        last = _related(index, rels, "lastMessage")
        counter = _related(index, rels, "unreadMessageCounter")
        out.append(
            {
                "id": str(item.get("id") or ""),
                "title": (company or {}).get("title"),
                "subtitle": (last or {}).get("message"),
                "unread_count": _unread(counter),
                "last_message_text": (last or {}).get("message"),
                "last_activity_time": (item.get("attributes") or {}).get("updatedAt"),
            }
        )
    return out


def parse_chat_messages(payload: dict[str, Any], chat_id: str) -> dict[str, Any]:
    """Flatten ``chatMessage/`` into an hh-style chat detail (messages + writable)."""
    index = _index(payload.get("included"))
    messages: list[dict[str, Any]] = []
    for item in reversed(payload.get("data") or []):  # API serves newest-first
        if not isinstance(item, dict) or item.get("type") != "chatMessage":
            continue
        attrs = item.get("attributes") or {}
        rels = item.get("relationships") or {}
        hr = _related(index, rels, "hr")
        messages.append(
            {
                "id": str(item.get("id") or ""),
                "text": _message_text(index, rels),
                "creation_time": attrs.get("createdAt"),
                "author_name": _hr_name(hr),
                "is_own": bool(attrs.get("isCreatedByApplicant")),
            }
        )
    return {
        "id": str(chat_id),
        "can_write": True,  # writability is enforced by the send call itself
        "write_disabled_reason": None,
        "messages": messages,
    }


# ── helpers ───────────────────────────────────────────────────────────────────

# Message sub-type relationships that may carry the text, in priority order.
_MESSAGE_SUBTYPES = (
    "simpleMessage",
    "companyResponseMessage",
    "newLetterMessage",
    "inviteMessage",
    "rejectMessage",
    "vacancyResponseMessage",
)


def _message_text(index: dict[tuple[str, str], dict[str, Any]], rels: dict[str, Any]) -> str:
    for name in _MESSAGE_SUBTYPES:
        sub = _related(index, rels, name)
        if sub and sub.get("message"):
            return str(sub["message"])
    # System message with no free text - use the human label of its type.
    mtype = _related(index, rels, "messageType")
    return str((mtype or {}).get("defaultLabel") or "")


def _hr_name(hr: dict[str, Any] | None) -> str | None:
    if not hr:
        return None
    name = " ".join(p for p in (hr.get("firstName"), hr.get("lastName")) if p).strip()
    return name or (hr.get("position") or None)


def _unread(counter: dict[str, Any] | None) -> int:
    if not counter:
        return 0
    for key in ("unread", "newMessages", "unreadMessages", "totalUnread"):
        value = counter.get(key)
        if isinstance(value, int):
            return value
    return 0


def _index(included: Any) -> dict[tuple[str, str], dict[str, Any]]:
    index: dict[tuple[str, str], dict[str, Any]] = {}
    if not isinstance(included, list):
        return index
    for res in included:
        if isinstance(res, dict) and res.get("type") and res.get("id") is not None:
            attrs = dict(res.get("attributes") or {})
            attrs["_relationships"] = res.get("relationships") or {}
            index[(str(res["type"]), str(res["id"]))] = attrs
    return index


def _related(
    index: dict[tuple[str, str], dict[str, Any]], rels: dict[str, Any], name: str
) -> dict[str, Any] | None:
    rel = rels.get(name)
    if not isinstance(rel, dict):
        return None
    data = rel.get("data")
    if not isinstance(data, dict):
        return None
    return index.get((str(data.get("type") or name), str(data.get("id") or "")))
