"""Pure timeseries math - no I/O (CONVENTIONS §1, §5).

Answers "what are the daily application counts for the last N days?" given raw
per-date counts from the repository. Zero-fills missing dates so the client
always receives a complete, contiguous series. Pure functions.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from src.modules.analytics.schemas import TimeseriesPoint


def build_timeseries(
    raw: list[tuple[date, int, int]],
    days: int,
) -> list[TimeseriesPoint]:
    """Zero-fill ``raw`` repo rows into a contiguous ``days``-long series.

    ``raw`` contains ``(date, sent_count, replied_count)`` tuples covering only
    dates that actually have rows. Missing dates are filled with zeros. The
    returned list is ordered oldest-first, length == ``days``.
    """
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    lookup: dict[date, tuple[int, int]] = {d: (s, r) for d, s, r in raw}
    points: list[TimeseriesPoint] = []
    for offset in range(days):
        current = start + timedelta(days=offset)
        sent, replied = lookup.get(current, (0, 0))
        points.append(TimeseriesPoint(date=current.isoformat(), sent=sent, replied=replied))
    return points
