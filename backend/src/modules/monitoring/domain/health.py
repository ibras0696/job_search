"""Pure monitoring math - rates and status derivation (CONVENTIONS §1).

No I/O: the service hands in numbers/timestamps, this returns rates and labels.
Unit-testable without a DB.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

# Run kinds grouped for aggregation.
AUTOPILOT_KINDS = ("autopilot_scan", "autopilot_manual")
STATUS_SYNC_KIND = "status_sync"


def ratio(numerator: int, denominator: int) -> float:
    """Safe ratio in [0, 1]; a zero denominator reads as 1.0 (nothing went wrong).

    Used for success/keep rates where "no attempts" should not look like failure.
    """
    if denominator <= 0:
        return 1.0
    return round(numerator / denominator, 4)


def keep_rate(kept: int, rejected: int) -> float:
    """Share of screened vacancies the AI kept. No screening yet -> 0.0."""
    total = kept + rejected
    if total <= 0:
        return 0.0
    return round(kept / total, 4)


def classify_run_status(*, searched: int, sent: int, failed: int, error: bool) -> str:
    """Derive an AgentRun status from its counters (pure, used at record time).

    ``empty`` - nothing found OR nothing to send (all duplicates / not-relevant /
    require a manual test - not a breakage); ``failed`` - errored or every send
    failed; ``partial`` - some sends failed alongside successes; ``ok`` - clean.
    """
    if error:
        return "failed"
    if searched == 0:
        return "empty"
    if failed and sent == 0:
        return "failed"
    if failed:
        return "partial"
    if sent == 0:
        return "empty"  # found candidates but nothing was sendable - not a failure
    return "ok"


def session_status(last_ok_at: datetime | None, last_failed_at: datetime | None) -> str:
    """hh session health from the last successful vs. failed status-sync read.

    ``expired`` when the most recent signal is a failure (session likely dropped
    or hit anti-bot), ``ok`` when the last read worked, ``unknown`` with no data.
    """
    if last_failed_at and (last_ok_at is None or last_failed_at > last_ok_at):
        return "expired"
    if last_ok_at is not None:
        return "ok"
    return "unknown"
