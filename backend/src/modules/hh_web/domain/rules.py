"""Pure business rules for the hh_web module - no I/O (CONVENTIONS §1).

Documented against docs/research/hh_web_api.md (reverse-engineered hh.ru web
API captured 2026-07-05).
"""

from __future__ import annotations

from src.common.exceptions import ConflictError

# chat_data.chat.writePossibility.name values observed as actually writable.
WRITABLE_STATES = {"ENABLED_FOR_ALL", "ENABLED_FOR_ALL_BY_EMPLOYER"}


def ensure_writable(write_possibility: dict[str, object] | None) -> None:
    """Raise if the chat's writePossibility does not allow sending a message.

    hh.ru negotiation chats disable writing once the employer declines the
    application (``DISABLED_FOR_APPLICANT`` / reason ``WITHOUT_INVITATION``),
    or when the vacancy owner disabled applicant-initiated messages.
    """
    name = (write_possibility or {}).get("name")
    if name not in WRITABLE_STATES:
        reason = (write_possibility or {}).get("writeDisabledReason") or "unknown"
        raise ConflictError(
            f"This chat does not allow sending a message right now (reason: {reason}).",
            code="hh_web_chat_not_writable",
        )
