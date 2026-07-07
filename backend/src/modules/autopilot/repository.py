"""Repository for the `autopilot` module - SQLAlchemy queries only."""

from __future__ import annotations

from datetime import UTC, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.modules.applications.domain.stages import SENT_STAGES
from src.modules.applications.models import Application
from src.modules.autopilot.models import AutopilotSettings

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class AutopilotRepository:
    """All DB access needed by autopilot."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_settings(self, owner_id: uuid.UUID) -> AutopilotSettings | None:
        result = await self.session.execute(
            select(AutopilotSettings).where(
                AutopilotSettings.owner_id == owner_id,
                AutopilotSettings.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add_settings(self, settings: AutopilotSettings) -> AutopilotSettings:
        self.session.add(settings)
        await self.session.flush()
        return settings

    async def list_enabled_owner_ids(self) -> Sequence[uuid.UUID]:
        """Owners with autopilot switched on - the scheduled scan's work list."""
        result = await self.session.execute(
            select(AutopilotSettings.owner_id).where(
                AutopilotSettings.enabled.is_(True),
                AutopilotSettings.is_deleted.is_(False),
            )
        )
        return result.scalars().all()

    async def count_sent_today(self, owner_id: uuid.UUID) -> int:
        start = datetime.combine(datetime.now(UTC).date(), time.min, tzinfo=UTC)
        result = await self.session.execute(
            select(func.count())
            .select_from(Application)
            .where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
                Application.stage.in_(SENT_STAGES),
                Application.created_at >= start,
            )
        )
        return int(result.scalar_one())

    async def list_applied_identities(self, owner_id: uuid.UUID) -> set[str]:
        """Canonical ``source:external_id`` keys the owner has already applied to.

        Built from the ``source`` column + ``vacancy_ref`` so duplicate detection
        is source-aware. Each row contributes both ``f"{source}:{vacancy_ref}"``
        (the canonical key matching a fresh candidate's identity) and the raw
        ``vacancy_ref`` (so legacy rows that already stored a prefixed ref, or
        that predate the ``source`` column, still match).
        """
        result = await self.session.execute(
            select(Application.source, Application.vacancy_ref).where(
                Application.owner_id == owner_id,
                Application.is_deleted.is_(False),
            )
        )
        keys: set[str] = set()
        for source, ref in result.all():
            keys.add(ref)
            if source:
                keys.add(f"{source}:{ref}")
        return keys

