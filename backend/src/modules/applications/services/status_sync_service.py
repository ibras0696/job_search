"""Reconcile funnel stages from the platform's negotiation state (CONVENTIONS §2).

The funnel used to freeze at "sent": once JobPilot fired an application it had no
way to learn that the employer viewed it, replied, invited, or rejected it. This
service closes that loop for hh.ru by reading the owner's chat list back
(``chatik.hh.ru/chatik/api/chats`` - the same reverse-engineered session used to
apply) and advancing each matching application's stage.

Only *forward* moves are applied (``stages.advances``): a stale or reordered read
can never knock an application back down the funnel. The network read happens
outside the DB transaction (mirroring ``hh_web/service.py``) so we never hold a
row lock open across an HTTP round-trip. The chat-fetch is injectable so scenario
tests drive it with a captured payload and never touch the network.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.common.exceptions import AppError
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.domain.stages import FunnelStage, advances
from src.modules.applications.repository import ApplicationsRepository
from src.modules.applications.schemas import StageChange, StatusSyncResult
from src.modules.hh_web.client import HhWebClient
from src.modules.hh_web.domain.negotiations import parse_negotiation_states
from src.modules.monitoring.recorder import record_run
from src.modules.sources.source_credential import resolve_source_credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Awaitable, Callable

    ChatsProvider = Callable[[uuid.UUID], Awaitable[dict | None]]

logger = logging.getLogger(__name__)

_SOURCE = "hh_web"
# Stages worth re-reading: still in flight, not terminal.
_SYNCABLE = (FunnelStage.SENT, FunnelStage.VIEWED, FunnelStage.REPLIED)


class StatusSyncService:
    """Read a platform's negotiation state and advance matching funnel stages."""

    def __init__(self, chats_provider: ChatsProvider | None = None) -> None:
        # Seam for tests: returns the raw hh chat-list payload for an owner, or
        # None when no session is connected. Defaults to the live session read.
        self._chats_provider = chats_provider or self._live_chats

    async def sync_owner(self, owner_id: uuid.UUID, *, trigger: str = "manual") -> StatusSyncResult:
        """Reconcile one owner's hh applications against their live chat list."""
        started_at = datetime.now(UTC)
        try:
            payload = await self._chats_provider(owner_id)
        except AppError:
            # hh anti-bot / transient failure: degrade gracefully, don't crash a
            # scan or the user's request over it (the doc warns to expect these).
            logger.warning("status sync: chat read failed for owner %s", owner_id)
            # A failed read means the session likely expired / hit anti-bot -
            # journal it so the monitoring dashboard can show the session as down.
            await self._record(
                owner_id, trigger, started_at, status="failed", error="chat_read_failed"
            )
            return StatusSyncResult(connected=True, checked=0, updated=0)
        if payload is None:
            return StatusSyncResult(connected=False, checked=0, updated=0)

        states = {s.vacancy_id: s for s in parse_negotiation_states(payload)}
        async with UnitOfWork() as uow:
            repo = ApplicationsRepository(uow.session)
            apps = await repo.list_syncable(owner_id, _SOURCE, _SYNCABLE)
            changes: list[StageChange] = []
            for app in apps:
                state = states.get(app.vacancy_ref)
                if state is None or not advances(app.stage, state.stage):
                    continue
                changes.append(
                    StageChange(
                        application_id=str(app.id),
                        vacancy_title=app.vacancy_title,
                        from_stage=app.stage,
                        to_stage=state.stage,
                    )
                )
                app.stage = state.stage
            await uow.session.flush()
        await self._record(
            owner_id,
            trigger,
            started_at,
            status="ok",
            checked=len(apps),
            updated=len(changes),
        )
        return StatusSyncResult(
            connected=True, checked=len(apps), updated=len(changes), changes=changes
        )

    @staticmethod
    async def _record(
        owner_id: uuid.UUID,
        trigger: str,
        started_at: datetime,
        *,
        status: str,
        checked: int = 0,
        updated: int = 0,
        error: str | None = None,
    ) -> None:
        """Journal a status-sync run - drives the session-health tile."""
        await record_run(
            owner_id=owner_id,
            kind="status_sync",
            trigger=trigger,
            status=status,
            started_at=started_at,
            finished_at=datetime.now(UTC),
            searched=checked,
            breakdown={"checked": checked, "updated": updated},
            error=error,
        )

    @staticmethod
    async def _live_chats(owner_id: uuid.UUID) -> dict | None:
        async with UnitOfWork() as uow:
            cred = await resolve_source_credential(uow.session, owner_id, _SOURCE)
        if cred is None:
            return None
        cookies = json.loads(cred.payload.get("cookies_json", "{}"))
        client = HhWebClient(cookies=cookies, user_agent=cred.payload.get("user_agent"))
        return await client.list_chats()
