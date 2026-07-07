"""Application service for the `compliance` module - audit journal only.

Coordinates the audit repository inside a UnitOfWork (CONVENTIONS §1). One
business op = one commit. No SQL and no pure rules here.

``record_event`` is the append-only audit use-case; it is importable so other
modules (apply pipeline, superadmin) can journal their actions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.compliance.models import AuditEvent
from src.modules.compliance.repository import ComplianceRepository
from src.modules.compliance.schemas import AuditEventView

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

_DEFAULT_AUDIT_LIMIT = 50
_MAX_AUDIT_LIMIT = 200


def _audit_view(event: AuditEvent) -> AuditEventView:
    return AuditEventView(
        id=str(event.id),
        action=event.action,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        meta=event.meta,
        created_at=event.created_at,
    )


class ComplianceService:
    """Use-cases: record + read append-only audit events."""

    async def list_audit(
        self, owner_id: uuid.UUID, *, limit: int = _DEFAULT_AUDIT_LIMIT, offset: int = 0
    ) -> list[AuditEventView]:
        """Owner-scoped audit page, newest first (TZ §11.4)."""
        bounded = max(1, min(limit, _MAX_AUDIT_LIMIT))
        async with UnitOfWork() as uow:
            rows: Sequence[AuditEvent] = await ComplianceRepository(
                uow.session
            ).list_audit_events(owner_id, limit=bounded, offset=max(0, offset))
            return [_audit_view(e) for e in rows]

    async def record_event(
        self,
        owner_id: uuid.UUID | None,
        action: str,
        entity_type: str,
        entity_id: str | None = None,
        meta: dict | None = None,
    ) -> AuditEventView:
        """Append one audit event (TZ §11.4). One commit, append-only.

        Importable by other modules to journal their actions. ``owner_id`` is
        ``None`` for system-originated events.
        """
        async with UnitOfWork() as uow:
            event = await ComplianceRepository(uow.session).add_audit_event(
                self._event(owner_id, action, entity_type, entity_id, meta or {})
            )
            return _audit_view(event)

    @staticmethod
    def _event(
        owner_id: uuid.UUID | None,
        action: str,
        entity_type: str,
        entity_id: str | None,
        meta: dict,
    ) -> AuditEvent:
        return AuditEvent(
            owner_id=owner_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            meta=meta,
        )
