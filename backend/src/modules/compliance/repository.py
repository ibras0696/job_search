"""Repository for the `compliance` module - SQLAlchemy queries only (CONVENTIONS §1).

Audit rows are append-only: this repository exposes ``add``/read paths only,
never update or delete (CONVENTIONS §8).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.modules.compliance.models import AuditEvent

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class ComplianceRepository:
    """All DB access for the append-only audit journal."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        """Append one audit row. No update/delete path exists (CONVENTIONS §8)."""
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_audit_events(
        self, owner_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[AuditEvent]:
        """Owner-scoped audit page, newest first (TZ §11.4)."""
        result = await self.session.execute(
            select(AuditEvent)
            .where(AuditEvent.owner_id == owner_id, AuditEvent.is_deleted.is_(False))
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()
