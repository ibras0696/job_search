"""Repository for the `monitoring` module - SQLAlchemy queries only (CONVENTIONS §1).

Two sources: the ``agent_run`` journal this module owns, and ``ai_usage_event``
(owned by the ai module) which it reads for the AI-agent panel - the same
cross-module read pattern analytics uses over ``application``. No aggregation
logic beyond SQL; rates/labels live in ``domain/health.py``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Float, cast, func, select

from src.modules.ai.models import AiUsageEvent
from src.modules.monitoring.models import AgentRun

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession


class MonitoringRepository:
    """Owner-scoped reads over the run journal + AI usage telemetry."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ─── agent_run journal ────────────────────────────────────────────────────

    async def add_run(self, run: AgentRun) -> AgentRun:
        self.session.add(run)
        await self.session.flush()
        return run

    async def list_runs(
        self, owner_id: uuid.UUID, *, kind: str | None, limit: int, offset: int
    ) -> tuple[int, Sequence[AgentRun]]:
        base = select(AgentRun).where(
            AgentRun.owner_id == owner_id, AgentRun.is_deleted.is_(False)
        )
        if kind is not None:
            base = base.where(AgentRun.kind == kind)
        total = await self.session.scalar(
            select(func.count()).select_from(base.subquery())
        )
        rows = await self.session.execute(
            base.order_by(AgentRun.created_at.desc()).limit(limit).offset(offset)
        )
        return int(total or 0), rows.scalars().all()

    async def get_run(self, owner_id: uuid.UUID, run_id: uuid.UUID) -> AgentRun | None:
        return await self.session.scalar(
            select(AgentRun).where(
                AgentRun.id == run_id,
                AgentRun.owner_id == owner_id,
                AgentRun.is_deleted.is_(False),
            )
        )

    async def runs_since(
        self, owner_id: uuid.UUID, *, kinds: Sequence[str], since: datetime
    ) -> Sequence[AgentRun]:
        """Recent runs of the given kinds for Python-side aggregation (small volume)."""
        rows = await self.session.execute(
            select(AgentRun)
            .where(
                AgentRun.owner_id == owner_id,
                AgentRun.is_deleted.is_(False),
                AgentRun.kind.in_(list(kinds)),
                AgentRun.created_at >= since,
            )
            .order_by(AgentRun.created_at.desc())
        )
        return rows.scalars().all()

    async def last_run(self, owner_id: uuid.UUID, *, kinds: Sequence[str]) -> AgentRun | None:
        return await self.session.scalar(
            select(AgentRun)
            .where(
                AgentRun.owner_id == owner_id,
                AgentRun.is_deleted.is_(False),
                AgentRun.kind.in_(list(kinds)),
            )
            .order_by(AgentRun.created_at.desc())
            .limit(1)
        )

    async def last_status_sync_at(self, owner_id: uuid.UUID, *, status: str) -> datetime | None:
        """When the last status-sync run with ``status`` happened (session health)."""
        return await self.session.scalar(
            select(AgentRun.created_at)
            .where(
                AgentRun.owner_id == owner_id,
                AgentRun.is_deleted.is_(False),
                AgentRun.kind == "status_sync",
                AgentRun.status == status,
            )
            .order_by(AgentRun.created_at.desc())
            .limit(1)
        )

    # ─── ai_usage_event telemetry ─────────────────────────────────────────────

    async def ai_totals(
        self, owner_id: uuid.UUID, *, since: datetime
    ) -> tuple[int, int, int, int]:
        """``(calls, ok_calls, tokens_in, tokens_out)`` since ``since``."""
        ok_calls = func.count(AiUsageEvent.id).filter(AiUsageEvent.ok.is_(True))
        row = (
            await self.session.execute(
                select(
                    func.count(AiUsageEvent.id),
                    ok_calls,
                    func.coalesce(func.sum(AiUsageEvent.tokens_in), 0),
                    func.coalesce(func.sum(AiUsageEvent.tokens_out), 0),
                ).where(
                    AiUsageEvent.user_id == owner_id,
                    AiUsageEvent.created_at >= since,
                )
            )
        ).one()
        return int(row[0]), int(row[1]), int(row[2]), int(row[3])

    async def ai_calls_since(self, owner_id: uuid.UUID, *, since: datetime) -> int:
        return int(
            await self.session.scalar(
                select(func.count(AiUsageEvent.id)).where(
                    AiUsageEvent.user_id == owner_id, AiUsageEvent.created_at >= since
                )
            )
            or 0
        )

    async def ai_latency_percentiles(
        self, owner_id: uuid.UUID, *, since: datetime
    ) -> tuple[int, int]:
        """``(p50, p95)`` latency_ms across all AI calls since ``since``."""
        p50 = func.percentile_cont(0.5).within_group(AiUsageEvent.latency_ms.asc())
        p95 = func.percentile_cont(0.95).within_group(AiUsageEvent.latency_ms.asc())
        row = (
            await self.session.execute(
                select(p50, p95).where(
                    AiUsageEvent.user_id == owner_id, AiUsageEvent.created_at >= since
                )
            )
        ).one()
        return int(row[0] or 0), int(row[1] or 0)

    async def ai_by_task(
        self, owner_id: uuid.UUID, *, since: datetime
    ) -> Sequence[tuple[str, int, float, int, int, int, int]]:
        """Per-task ``(task, calls, ok_rate, p50, p95, tokens_in, tokens_out)``."""
        calls = func.count(AiUsageEvent.id)
        ok_rate = cast(
            func.count(AiUsageEvent.id).filter(AiUsageEvent.ok.is_(True)), Float
        ) / func.nullif(calls, 0)
        p50 = func.percentile_cont(0.5).within_group(AiUsageEvent.latency_ms.asc())
        p95 = func.percentile_cont(0.95).within_group(AiUsageEvent.latency_ms.asc())
        rows = await self.session.execute(
            select(
                AiUsageEvent.task,
                calls,
                func.coalesce(ok_rate, 1.0),
                p50,
                p95,
                func.coalesce(func.sum(AiUsageEvent.tokens_in), 0),
                func.coalesce(func.sum(AiUsageEvent.tokens_out), 0),
            )
            .where(AiUsageEvent.user_id == owner_id, AiUsageEvent.created_at >= since)
            .group_by(AiUsageEvent.task)
            .order_by(calls.desc())
        )
        return [
            (r[0], int(r[1]), round(float(r[2]), 4), int(r[3] or 0), int(r[4] or 0), int(r[5]), int(r[6]))
            for r in rows.all()
        ]

    async def ai_by_day(
        self, owner_id: uuid.UUID, *, since: datetime
    ) -> Sequence[tuple[object, int, int, int, int, int, int]]:
        """Daily ``(date, calls, errors, tokens_in, tokens_out, in_chars, out_chars)``.

        Tokens are 0 for providers that don't report them (e.g. the Timeweb agent);
        the char sums let the UI show an estimate instead of a misleading zero.
        """
        day = func.date(AiUsageEvent.created_at)
        errors = func.count(AiUsageEvent.id).filter(AiUsageEvent.ok.is_(False))
        _sum = lambda col: func.coalesce(func.sum(col), 0)  # noqa: E731
        rows = await self.session.execute(
            select(
                day,
                func.count(AiUsageEvent.id),
                errors,
                _sum(AiUsageEvent.tokens_in),
                _sum(AiUsageEvent.tokens_out),
                _sum(AiUsageEvent.input_chars),
                _sum(AiUsageEvent.output_chars),
            )
            .where(AiUsageEvent.user_id == owner_id, AiUsageEvent.created_at >= since)
            .group_by(day)
            .order_by(day)
        )
        return [
            (r[0], int(r[1]), int(r[2]), int(r[3]), int(r[4]), int(r[5]), int(r[6]))
            for r in rows.all()
        ]

    async def ai_error_codes(
        self, owner_id: uuid.UUID, *, since: datetime
    ) -> dict[str, int]:
        """``{error_code: count}`` for failed AI calls since ``since``."""
        rows = await self.session.execute(
            select(AiUsageEvent.error_code, func.count(AiUsageEvent.id))
            .where(
                AiUsageEvent.user_id == owner_id,
                AiUsageEvent.created_at >= since,
                AiUsageEvent.ok.is_(False),
            )
            .group_by(AiUsageEvent.error_code)
        )
        return {(code or "unknown"): int(count) for code, count in rows.all()}
