"""Pure business rules for the `interview` module - no I/O (CONVENTIONS §1).

Answers *"is this prep session usable?"*: a session is only worth persisting if
the AI returned at least one question across its categories.
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError


def count_questions(categories: list[dict]) -> int:
    """Count questions across all categories of a generated set (TZ §7.6)."""
    total = 0
    for category in categories:
        questions = category.get("questions", []) if isinstance(category, dict) else []
        if isinstance(questions, list):
            total += len(questions)
    return total


def ensure_has_questions(categories: list[dict]) -> None:
    """Reject an empty generation so we never persist a useless session (TZ §7.6)."""
    if count_questions(categories) == 0:
        raise BadRequestError(
            "The AI returned no interview questions; try again.",
            code="interview_no_questions",
        )
