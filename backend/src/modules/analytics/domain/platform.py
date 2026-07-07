"""Pure platform breakdown math - no I/O (CONVENTIONS §1, §5).

Answers "which job platforms perform best?" given raw per-source counts from the
repository. Computes reply_rate and sorts descending by total. Pure function.
"""

from __future__ import annotations

from src.modules.analytics.schemas import PlatformStat


def build_by_platform(raw: list[tuple[str, int, int]]) -> list[PlatformStat]:
    """Build per-platform stats from raw ``(source, total, replies)`` tuples.

    ``reply_rate`` = replies / total, clamped to [0.0, 1.0]. Result is sorted
    descending by total (most active platform first).
    """
    stats: list[PlatformStat] = []
    for source, total, replies in raw:
        rate = round(replies / total, 4) if total > 0 else 0.0
        stats.append(PlatformStat(source=source, total=total, replies=replies, reply_rate=rate))
    stats.sort(key=lambda s: s.total, reverse=True)
    return stats
