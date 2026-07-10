"""Write an ``AgentRun`` for one autonomous operation (best-effort telemetry).

Called by the autopilot pipeline and the status-sync service after they finish.
Runs in its own UnitOfWork and NEVER raises into the caller: monitoring is
observability, so a failed journal write must not roll back a real send or sync
(mirrors ``ai.usage.track_ai_usage``).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.monitoring.domain.health import classify_run_status
from src.modules.monitoring.models import AgentRun
from src.modules.monitoring.repository import MonitoringRepository

if TYPE_CHECKING:
    import uuid
    from datetime import datetime

logger = logging.getLogger(__name__)


async def record_run(
    *,
    owner_id: uuid.UUID,
    kind: str,
    trigger: str,
    started_at: datetime,
    finished_at: datetime,
    searched: int = 0,
    screened_kept: int = 0,
    screened_rejected: int = 0,
    sent: int = 0,
    skipped: int = 0,
    failed: int = 0,
    breakdown: dict | None = None,
    error: str | None = None,
    status: str | None = None,
) -> None:
    """Persist one AgentRun. Swallows any error - telemetry must not break work."""
    resolved_status = status or classify_run_status(
        searched=searched, sent=sent, failed=failed, error=bool(error)
    )
    duration_ms = max(int((finished_at - started_at).total_seconds() * 1000), 0)
    try:
        async with UnitOfWork() as uow:
            await MonitoringRepository(uow.session).add_run(
                AgentRun(
                    owner_id=owner_id,
                    kind=kind,
                    trigger=trigger,
                    status=resolved_status,
                    started_at=started_at,
                    finished_at=finished_at,
                    duration_ms=duration_ms,
                    searched=searched,
                    screened_kept=screened_kept,
                    screened_rejected=screened_rejected,
                    sent=sent,
                    skipped=skipped,
                    failed=failed,
                    breakdown=breakdown or {},
                    error=error,
                )
            )
    except Exception:  # telemetry is best-effort, never fatal to the caller
        logger.warning("failed to record agent run (owner=%s kind=%s)", owner_id, kind)
