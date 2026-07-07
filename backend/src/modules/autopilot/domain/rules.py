"""Pure autopilot rules: no DB, no network, no framework."""

from __future__ import annotations


def vacancy_identity(source: str, external_id: str) -> str:
    """Canonical key identifying a vacancy for duplicate detection.

    Keyed on the (source, external_id) pair so the *same* numeric id coming from
    two different sources (e.g. hh vs remoteok) is treated as two distinct
    vacancies, while the same vacancy from the same source is deduplicated.
    """
    return f"{source}:{external_id}"


def remaining_daily_capacity(*, daily_limit: int, sent_today: int) -> int:
    """How many more applications may be sent today."""
    return max(0, daily_limit - sent_today)

