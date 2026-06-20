"""Repository for the `compliance` module - SQLAlchemy queries only (CONVENTIONS §1).

Consent rows are owner-scoped and mutable (grant/revoke). Audit rows are
append-only: this repository exposes ``add``/read paths only, never update or
delete (CONVENTIONS §8).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.modules.compliance.models import AuditEvent, Consent

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.modules.compliance.domain.consent_types import ConsentType


class ComplianceRepository:
    """All DB access for compliance (consents + append-only audit)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_consents(self, owner_id: uuid.UUID) -> Sequence[Consent]:
        """Latest-first consent records for one owner (TZ §10)."""
        result = await self.session.execute(
            select(Consent)
            .where(Consent.owner_id == owner_id, Consent.is_deleted.is_(False))
            .order_by(Consent.granted_at.desc())
        )
        return result.scalars().all()

    async def get_consent(
        self, owner_id: uuid.UUID, consent_type: ConsentType
    ) -> Consent | None:
        """The current consent record of a type for an owner, if any."""
        result = await self.session.execute(
            select(Consent).where(
                Consent.owner_id == owner_id,
                Consent.consent_type == consent_type,
                Consent.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add_consent(self, consent: Consent) -> Consent:
        self.session.add(consent)
        await self.session.flush()
        return consent

    async def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        """Append one audit row. No update/delete path exists (CONVENTIONS §8)."""
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_audit_events(
        self, owner_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[AuditEvent]:
        """Owner-scoped audit page, newest first (TZ §10, §11.4)."""
        result = await self.session.execute(
            select(AuditEvent)
            .where(AuditEvent.owner_id == owner_id, AuditEvent.is_deleted.is_(False))
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()
