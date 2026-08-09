"""Pure algorithmic pre-filters for the autopilot pipeline (no I/O, CONVENTIONS §1).

Applied before (and instead of, in the algorithmic engine) the AI stage:
keyword include/exclude on the vacancy title+description, dropping vacancies that
require an employer test, and a minimum match-score gate for the no-AI engine.
Each returns ``(kept, dropped)`` where ``dropped`` is ``[(vacancy, reason)]`` so
the run journal can explain every skip with a link.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.modules.search.schemas import ScoredVacancy


def _clean(words: Sequence[str] | None) -> list[str]:
    return [w.strip().lower() for w in (words or []) if w and w.strip()]


def _haystack(vacancy: ScoredVacancy) -> str:
    return f"{vacancy.title}\n{vacancy.description}".lower()


def keyword_filter(
    candidates: Sequence[ScoredVacancy],
    include: Sequence[str] | None,
    exclude: Sequence[str] | None,
) -> tuple[list[ScoredVacancy], list[tuple[ScoredVacancy, str]]]:
    """Keep vacancies that match include keywords and avoid exclude keywords.

    Matching is substring, case-insensitive, over title + description. When
    ``include`` is empty every vacancy passes the include check; ``exclude``
    always wins (an excluded keyword drops the vacancy even if included).
    """
    inc = _clean(include)
    exc = _clean(exclude)
    kept: list[ScoredVacancy] = []
    dropped: list[tuple[ScoredVacancy, str]] = []
    for vacancy in candidates:
        text = _haystack(vacancy)
        if exc and any(word in text for word in exc):
            dropped.append((vacancy, "excluded_keyword"))
        elif inc and not any(word in text for word in inc):
            dropped.append((vacancy, "no_include_match"))
        else:
            kept.append(vacancy)
    return kept, dropped


def drop_test_required(
    candidates: Sequence[ScoredVacancy], skip_tests: bool
) -> tuple[list[ScoredVacancy], list[tuple[ScoredVacancy, str]]]:
    """Drop vacancies that require an employer test/questionnaire (when enabled)."""
    if not skip_tests:
        return list(candidates), []
    kept: list[ScoredVacancy] = []
    dropped: list[tuple[ScoredVacancy, str]] = []
    for vacancy in candidates:
        if getattr(vacancy, "test_required", False):
            dropped.append((vacancy, "requires_test"))
        else:
            kept.append(vacancy)
    return kept, dropped


def min_score_filter(
    candidates: Sequence[ScoredVacancy], threshold: int
) -> tuple[list[ScoredVacancy], list[tuple[ScoredVacancy, str]]]:
    """Keep vacancies whose resume↔vacancy match score meets ``threshold``.

    This is the no-AI (algorithmic) engine's relevance gate: the search score
    already reflects skills/title/experience overlap, so a threshold on it is the
    algorithmic "does the resume fit this vacancy" decision.
    """
    kept: list[ScoredVacancy] = []
    dropped: list[tuple[ScoredVacancy, str]] = []
    for vacancy in candidates:
        if vacancy.score >= threshold:
            kept.append(vacancy)
        else:
            dropped.append((vacancy, "low_match"))
    return kept, dropped
