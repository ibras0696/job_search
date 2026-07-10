"""ORM models for the `monitoring` module (TZ §6). Extend `BaseDBModel`.

One ``AgentRun`` row is written per autonomous operation: each owner processed by
an autopilot scan (or a manual run), and each status-sync sweep of a session.
It turns work that used to be ephemeral (returned from the task and lost) into a
queryable journal - the backbone of the monitoring surface.

Reads (aggregations for the dashboard) live in the repository; this file only
declares the row. AI-call telemetry is NOT duplicated here - it already lives in
``ai.models.AiUsageEvent`` and monitoring reads it directly.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class AgentRun(BaseDBModel):
    """One recorded run of an autonomous agent operation (owner-scoped)."""

    __tablename__ = "agent_run"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    # What ran: "autopilot_scan" (scheduled), "autopilot_manual" (user pressed
    # run), or "status_sync" (reconcile funnel from the platform).
    kind: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    # How it was triggered: "beat" (scheduled) or "manual" (API/user).
    trigger: Mapped[str] = mapped_column(String(16), nullable=False)
    # Outcome: "ok" | "partial" | "failed" | "empty".
    status: Mapped[str] = mapped_column(String(16), index=True, nullable=False)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Counters describing the pipeline outcome (all default 0 so a status_sync run,
    # which only uses a subset, is still valid).
    searched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    screened_kept: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    screened_rejected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Free-form detail: skip-reason breakdown, per-source counts, session_ok, the
    # AI-kept vacancy titles, etc. Kept as JSONB so the drill-down is rich without
    # a column per fact.
    breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    error: Mapped[str | None] = mapped_column(String(512), nullable=True)
