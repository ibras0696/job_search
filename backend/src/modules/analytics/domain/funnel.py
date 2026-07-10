"""Pure funnel + KPI math - no I/O (CONVENTIONS §1, §5; TZ §12.3).

Answers *"what are the funnel counts, conversions and top-line KPIs?"* given raw
per-stage counts. Pure functions, unit-testable without a DB. The repository
supplies the counts; the service orchestrates; the math lives here.

Funnel stages are owned by ``applications.domain.stages.FunnelStage`` and imported
(DRY) - never redefined here.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.modules.applications.domain.stages import SENT_STAGES, FunnelStage

# Stages that count as a positive employer movement = a "lead" (TZ §12.1).
_POSITIVE_STAGES = (FunnelStage.REPLIED, FunnelStage.INVITED)


@dataclass(slots=True, frozen=True)
class FunnelStageStat:
    """One funnel stage: its count and conversion rate from the entry stage."""

    stage: str
    count: int
    conversion_rate: float  # 0-1, relative to total applications (entry of funnel)


@dataclass(slots=True, frozen=True)
class FunnelReport:
    """Funnel counts + per-stage conversions + headline conversion rates."""

    total: int
    stages: list[FunnelStageStat]
    sent_to_replied: float  # 0-1
    replied_to_invited: float  # 0-1


@dataclass(slots=True, frozen=True)
class OverviewKpis:
    """Top-line KPIs for the seeker dashboard (TZ §12.3)."""

    total_applications: int
    responses: int  # applications with a positive movement (replied/invited)
    response_rate: float  # 0-1, responses / total
    active_searches: int
    # Momentum: fractional change of the last 30 days vs the 30 days before it
    # (e.g. 0.25 = +25%, -0.4 = -40%). Powers the real up/down trend arrows on the
    # KPI cards - they used to be hardcoded. Zero when there is no prior activity.
    applications_delta: float = 0.0
    responses_delta: float = 0.0


def _rate(numerator: int, denominator: int) -> float:
    """Safe ratio in [0, 1]; zero denominator yields 0.0."""
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def pct_change(current: int, previous: int) -> float:
    """Fractional change ``current`` vs ``previous`` for a trend arrow.

    No prior activity (``previous == 0``) reads as +100% when something happened
    this window and flat otherwise - a clean "new momentum" signal rather than a
    divide-by-zero. Result is not clamped: a real 3x jump shows as 2.0 (+200%).
    """
    if previous <= 0:
        return 1.0 if current > 0 else 0.0
    return round((current - previous) / previous, 4)


def zero_filled_counts(raw: dict[str, int]) -> dict[str, int]:
    """Return per-stage counts with every funnel stage present (zero-filled)."""
    return {stage.value: int(raw.get(stage.value, 0)) for stage in FunnelStage}


def _reached(counts: dict[str, int], stage: FunnelStage) -> int:
    """Count of applications that *reached at least* ``stage``.

    The funnel is monotonic forward, but applications rest at the stage they
    currently sit in. A row at ``replied`` already passed ``sent`` and ``viewed``,
    so reach is the sum of its stage and every later stage on the main path.
    """
    main_path = [
        FunnelStage.SENT,
        FunnelStage.VIEWED,
        FunnelStage.REPLIED,
        FunnelStage.INVITED,
    ]
    if stage not in main_path:
        return counts.get(stage.value, 0)
    start = main_path.index(stage)
    return sum(counts.get(s.value, 0) for s in main_path[start:])


def build_funnel(raw_counts: dict[str, int]) -> FunnelReport:
    """Build the funnel report from raw per-stage counts (pure)."""
    counts = zero_filled_counts(raw_counts)
    total = sum(counts.values())
    stages = [
        FunnelStageStat(
            stage=stage.value,
            count=counts[stage.value],
            conversion_rate=_rate(counts[stage.value], total),
        )
        for stage in FunnelStage
    ]
    reached_sent = _reached(counts, FunnelStage.SENT)
    reached_replied = _reached(counts, FunnelStage.REPLIED)
    reached_invited = _reached(counts, FunnelStage.INVITED)
    return FunnelReport(
        total=total,
        stages=stages,
        sent_to_replied=_rate(reached_replied, reached_sent),
        replied_to_invited=_rate(reached_invited, reached_replied),
    )


def build_overview(
    raw_counts: dict[str, int],
    *,
    active_searches: int,
    current_window: tuple[int, int] = (0, 0),
    previous_window: tuple[int, int] = (0, 0),
) -> OverviewKpis:
    """Build top-line KPIs from raw per-stage counts + a search count (pure).

    ``total_applications`` counts applications actually sent to an employer, not
    every row: a ``draft`` (autopilot's draft mode creates these) was never sent
    and a ``failed`` send never reached anyone, so including them would inflate
    the total and dilute ``response_rate`` (a draft can never get a response).

    ``current_window`` / ``previous_window`` are ``(sent, responses)`` counts for
    the last 30 days and the 30 before them; they drive the real trend deltas.
    Default ``(0, 0)`` keeps callers that don't need momentum (e.g. the superadmin
    per-user summary) working with flat deltas.
    """
    counts = zero_filled_counts(raw_counts)
    sent_total = sum(counts.get(stage.value, 0) for stage in SENT_STAGES)
    responses = sum(_reached(counts, stage) for stage in (FunnelStage.REPLIED,))
    # Positive movement = reached replied (which includes invited on the main path).
    return OverviewKpis(
        total_applications=sent_total,
        responses=responses,
        response_rate=_rate(responses, sent_total),
        active_searches=max(active_searches, 0),
        applications_delta=pct_change(current_window[0], previous_window[0]),
        responses_delta=pct_change(current_window[1], previous_window[1]),
    )
