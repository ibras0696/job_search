"""Unit tests for the KPI trend math (CONVENTIONS §5).

``pct_change`` has branchy edge cases (no prior activity, growth, decline) that
earn a pure unit test - no DB, no network.
"""

from __future__ import annotations

from src.modules.analytics.domain.funnel import build_overview, pct_change


def test_pct_change_no_prior_activity_reads_as_new_momentum():
    assert pct_change(0, 0) == 0.0  # nothing then, nothing now -> flat
    assert pct_change(5, 0) == 1.0  # new activity vs a zero baseline -> +100%


def test_pct_change_growth_and_decline():
    assert pct_change(6, 3) == 1.0  # doubled -> +100%
    assert pct_change(3, 6) == -0.5  # halved -> -50%
    assert pct_change(9, 3) == 2.0  # tripled, not clamped -> +200%


def test_build_overview_wires_window_deltas():
    kpis = build_overview(
        {"sent": 10, "replied": 3},
        active_searches=1,
        current_window=(8, 2),
        previous_window=(4, 4),
    )
    assert kpis.applications_delta == 1.0  # 8 vs 4 sent
    assert kpis.responses_delta == -0.5  # 2 vs 4 responses


def test_build_overview_defaults_to_flat_deltas():
    kpis = build_overview({"sent": 5}, active_searches=0)
    assert kpis.applications_delta == 0.0
    assert kpis.responses_delta == 0.0
