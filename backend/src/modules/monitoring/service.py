"""Application service for the `monitoring` module - use-case orchestration.

Reads the run journal + AI telemetry via the repository, shapes the health tiles
and run history the dashboard renders. Aggregation of small run sets happens here
in Python (the repository returns rows); the pure rate/label math is delegated to
``domain/health.py``. No SQL here (CONVENTIONS §1).
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.monitoring.domain import health
from src.modules.monitoring.repository import MonitoringRepository
from src.modules.monitoring.schemas import (
    AgentRunListView,
    AgentRunView,
    AiDayPoint,
    AiHealth,
    AiStatsView,
    AiTaskStat,
    ClickerHealth,
    MonitoringOverview,
    ScreeningHealth,
    SessionHealth,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from src.modules.monitoring.models import AgentRun

_WINDOW_DAYS = 7
_TOP_REASONS = 6


class MonitoringService:
    """Use-cases: health overview, run history + detail, AI-agent stats."""

    async def overview(self, owner_id: uuid.UUID) -> MonitoringOverview:
        now = datetime.now(UTC)
        since = now - timedelta(days=_WINDOW_DAYS)
        async with UnitOfWork() as uow:
            repo = MonitoringRepository(uow.session)
            autopilot_runs = await repo.runs_since(
                owner_id, kinds=health.AUTOPILOT_KINDS, since=since
            )
            last_autopilot = await repo.last_run(owner_id, kinds=health.AUTOPILOT_KINDS)
            calls_7d, ok_calls, tokens_in, tokens_out = await repo.ai_totals(
                owner_id, since=since
            )
            calls_today = await repo.ai_calls_since(
                owner_id, since=now.replace(hour=0, minute=0, second=0, microsecond=0)
            )
            p50, p95 = await repo.ai_latency_percentiles(owner_id, since=since)
            by_task = await repo.ai_by_task(owner_id, since=since)
            errors = await repo.ai_error_codes(owner_id, since=since)
            last_ok = await repo.last_status_sync_at(owner_id, status="ok")
            last_fail = await repo.last_status_sync_at(owner_id, status="failed")

        return MonitoringOverview(
            clicker=_clicker_health(autopilot_runs, last_autopilot, today=now.date()),
            screening=_screening_health(autopilot_runs),
            ai=AiHealth(
                calls_today=calls_today,
                calls_7d=calls_7d,
                ok_rate=health.ratio(ok_calls, calls_7d),
                p50_latency_ms=p50,
                p95_latency_ms=p95,
                tokens_in_7d=tokens_in,
                tokens_out_7d=tokens_out,
                by_task=[_task_stat(t) for t in by_task],
                top_errors=errors,
            ),
            session=SessionHealth(
                status=health.session_status(last_ok, last_fail),
                last_ok_at=last_ok,
                last_failed_at=last_fail,
            ),
        )

    async def runs(
        self, owner_id: uuid.UUID, *, kind: str | None, limit: int, offset: int
    ) -> AgentRunListView:
        async with UnitOfWork() as uow:
            total, rows = await MonitoringRepository(uow.session).list_runs(
                owner_id, kind=kind, limit=limit, offset=offset
            )
            return AgentRunListView(total=total, runs=[_run_view(r) for r in rows])

    async def run_detail(self, owner_id: uuid.UUID, run_id: uuid.UUID) -> AgentRunView:
        async with UnitOfWork() as uow:
            run = await MonitoringRepository(uow.session).get_run(owner_id, run_id)
            if run is None:
                raise NotFoundError("Run not found.", code="agent_run_not_found")
            return _run_view(run)

    async def ai_stats(self, owner_id: uuid.UUID) -> AiStatsView:
        now = datetime.now(UTC)
        since = now - timedelta(days=_WINDOW_DAYS)
        async with UnitOfWork() as uow:
            repo = MonitoringRepository(uow.session)
            by_task = await repo.ai_by_task(owner_id, since=since)
            by_day = await repo.ai_by_day(owner_id, since=since)
            errors = await repo.ai_error_codes(owner_id, since=since)
        return AiStatsView(
            by_task=[_task_stat(t) for t in by_task],
            by_day=[
                AiDayPoint(
                    date=str(d),
                    calls=c,
                    errors=e,
                    tokens_in=tin,
                    tokens_out=tout,
                    input_chars=ic,
                    output_chars=oc,
                )
                for d, c, e, tin, tout, ic, oc in by_day
            ],
            top_errors=errors,
        )


def _clicker_health(
    runs: Sequence[AgentRun], last: AgentRun | None, *, today: object
) -> ClickerHealth:
    sent_7d = sum(r.sent for r in runs)
    failed_7d = sum(r.failed for r in runs)
    sent_today = sum(r.sent for r in runs if r.started_at.date() == today)
    reasons: Counter[str] = Counter()
    for run in runs:
        for reason, count in (run.breakdown.get("skip_reasons") or {}).items():
            reasons[reason] += int(count)
    return ClickerHealth(
        runs_7d=len(runs),
        sent_today=sent_today,
        sent_7d=sent_7d,
        success_rate=health.ratio(sent_7d, sent_7d + failed_7d),
        last_run_at=last.started_at if last else None,
        last_run_status=last.status if last else None,
        top_skip_reasons=dict(reasons.most_common(_TOP_REASONS)),
    )


def _screening_health(runs: Sequence[AgentRun]) -> ScreeningHealth:
    kept = sum(r.screened_kept for r in runs)
    rejected = sum(r.screened_rejected for r in runs)
    return ScreeningHealth(kept=kept, rejected=rejected, keep_rate=health.keep_rate(kept, rejected))


def _task_stat(row: tuple[str, int, float, int, int, int, int]) -> AiTaskStat:
    task, calls, ok_rate, p50, p95, tin, tout = row
    return AiTaskStat(
        task=task,
        calls=calls,
        ok_rate=ok_rate,
        p50_latency_ms=p50,
        p95_latency_ms=p95,
        tokens_in=tin,
        tokens_out=tout,
    )


def _run_view(run: AgentRun) -> AgentRunView:
    return AgentRunView(
        id=str(run.id),
        kind=run.kind,
        trigger=run.trigger,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        duration_ms=run.duration_ms,
        searched=run.searched,
        screened_kept=run.screened_kept,
        screened_rejected=run.screened_rejected,
        sent=run.sent,
        skipped=run.skipped,
        failed=run.failed,
        breakdown=run.breakdown or {},
        error=run.error,
    )
