"""Unit tests for the monitoring health math (CONVENTIONS §5).

Pure branchy logic (rates, run/session classification) - no DB, no network.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from src.modules.monitoring.domain.health import (
    classify_run_status,
    keep_rate,
    ratio,
    session_status,
)


def test_ratio_treats_no_attempts_as_clean():
    assert ratio(0, 0) == 1.0  # nothing attempted -> not a failure
    assert ratio(3, 4) == 0.75
    assert ratio(2, 2) == 1.0


def test_keep_rate_no_screening_is_zero():
    assert keep_rate(0, 0) == 0.0
    assert keep_rate(5, 15) == 0.25


def test_classify_run_status_branches():
    assert classify_run_status(searched=0, sent=0, failed=0, error=False) == "empty"
    assert classify_run_status(searched=5, sent=2, failed=0, error=False) == "ok"
    assert classify_run_status(searched=5, sent=0, failed=3, error=False) == "failed"
    assert classify_run_status(searched=5, sent=2, failed=1, error=False) == "partial"
    assert classify_run_status(searched=5, sent=2, failed=0, error=True) == "failed"
    # Found candidates but nothing sendable (all duplicates / need a test) -> empty,
    # NOT failed: the run isn't broken, there was just nothing to send.
    assert classify_run_status(searched=8, sent=0, failed=0, error=False) == "empty"


def test_session_status_from_last_signals():
    now = datetime.now(UTC)
    earlier = now - timedelta(hours=1)
    assert session_status(None, None) == "unknown"
    assert session_status(now, None) == "ok"
    assert session_status(None, now) == "expired"
    # Most recent signal wins: a failure after the last ok -> expired.
    assert session_status(earlier, now) == "expired"
    assert session_status(now, earlier) == "ok"
