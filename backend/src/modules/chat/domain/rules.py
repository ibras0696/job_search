"""Pure business rules for chat - no I/O, no DB, no framework (CONVENTIONS §1).

These functions answer "what rule?": how a persisted message stream maps to the
ordered turns handed to the LLM boundary, with no side effects so they are unit
testable without a database.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.modules.chat.assistant import HistoryTurn

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.modules.chat.models import ChatMessage


def to_history(messages: Sequence[ChatMessage]) -> list[HistoryTurn]:
    """Map persisted messages to provider turns, preserving their order.

    The caller passes messages already ordered oldest-first; we keep that order
    so the model sees the conversation as it unfolded.
    """
    return [HistoryTurn(role=str(m.role), content=m.content) for m in messages]
