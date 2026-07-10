"""Pydantic response schemas for the `monitoring` module (CONVENTIONS §3).

Shape only - all aggregation math lives in ``domain/health.py``. These types are
the contract the frontend Monitoring page renders.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AgentRunView(BaseModel):
    """One recorded agent run (list row + drill-down)."""

    id: str
    kind: str  # autopilot_scan | autopilot_manual | status_sync
    trigger: str  # beat | manual
    status: str  # ok | partial | failed | empty
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int
    searched: int
    screened_kept: int
    screened_rejected: int
    sent: int
    skipped: int
    failed: int
    breakdown: dict
    error: str | None


class ClickerHealth(BaseModel):
    """Auto-apply (clicker) health tile."""

    runs_7d: int
    sent_today: int
    sent_7d: int
    # sent / (sent + failed) over the last 7 days, 0-1. 1.0 when nothing failed.
    success_rate: float = Field(ge=0.0, le=1.0)
    last_run_at: datetime | None
    last_run_status: str | None
    # {reason: count} over the last 7 days of runs (not_relevant/duplicate/...).
    top_skip_reasons: dict[str, int] = Field(default_factory=dict)


class ScreeningHealth(BaseModel):
    """AI screening tile: how selective the agent was over the last 7 days."""

    kept: int
    rejected: int
    keep_rate: float = Field(ge=0.0, le=1.0)  # kept / (kept + rejected)


class AiTaskStat(BaseModel):
    """AI usage aggregated for one task kind."""

    task: str
    calls: int
    ok_rate: float = Field(ge=0.0, le=1.0)
    p50_latency_ms: int
    p95_latency_ms: int
    tokens_in: int
    tokens_out: int


class AiHealth(BaseModel):
    """AI-agent health tile (aggregated from ai_usage_event)."""

    calls_today: int
    calls_7d: int
    ok_rate: float = Field(ge=0.0, le=1.0)
    p50_latency_ms: int
    p95_latency_ms: int
    tokens_in_7d: int
    tokens_out_7d: int
    by_task: list[AiTaskStat] = Field(default_factory=list)
    top_errors: dict[str, int] = Field(default_factory=dict)


class SessionHealth(BaseModel):
    """hh.ru web-session health, derived from status-sync run outcomes."""

    status: str  # ok | expired | unknown
    last_ok_at: datetime | None
    last_failed_at: datetime | None


class MonitoringOverview(BaseModel):
    """GET /monitoring/overview - the dashboard's health tiles in one payload."""

    clicker: ClickerHealth
    screening: ScreeningHealth
    ai: AiHealth
    session: SessionHealth


class AgentRunListView(BaseModel):
    """GET /monitoring/runs - a page of recorded runs, newest first."""

    total: int
    runs: list[AgentRunView]


class AiDayPoint(BaseModel):
    """Daily AI call volume + token/char spend for the AI panel chart."""

    date: str
    calls: int
    errors: int
    tokens_in: int = 0
    tokens_out: int = 0
    input_chars: int = 0
    output_chars: int = 0


class AiStatsView(BaseModel):
    """GET /monitoring/ai - detailed AI-agent stats (panel + charts)."""

    by_task: list[AiTaskStat]
    by_day: list[AiDayPoint]
    top_errors: dict[str, int]


class LiveEventView(BaseModel):
    """One compact realtime monitoring event."""

    id: str
    ts: datetime
    kind: str
    stage: str
    level: str
    message: str
    meta: dict = Field(default_factory=dict)
