"""Application service for the `compliance` module - use-case orchestration.

Coordinates the consent domain rules + repository inside a UnitOfWork
(CONVENTIONS §1). One business op = one commit. No SQL and no pure rules here.

``record_event`` is the append-only audit use-case; it is importable so other
modules can journal their actions later (not wired in here - out of zone).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.compliance.domain.rules import ConsentState, ensure_consent
from src.modules.compliance.models import AuditEvent, Consent
from src.modules.compliance.repository import ComplianceRepository
from src.modules.compliance.schemas import (
    AuditEventView,
    ConsentGrant,
    ConsentView,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Iterable, Sequence

    from src.modules.compliance.domain.consent_types import ConsentType

_DEFAULT_AUDIT_LIMIT = 50
_MAX_AUDIT_LIMIT = 200


def _is_active(consent: Consent) -> bool:
    return consent.granted and consent.revoked_at is None


def _consent_view(consent: Consent) -> ConsentView:
    return ConsentView(
        consent_type=consent.consent_type,
        granted=consent.granted,
        version=consent.version,
        active=_is_active(consent),
        granted_at=consent.granted_at,
        revoked_at=consent.revoked_at,
    )


def _audit_view(event: AuditEvent) -> AuditEventView:
    return AuditEventView(
        id=str(event.id),
        action=event.action,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        meta=event.meta,
        created_at=event.created_at,
    )


def _states(consents: Iterable[Consent]) -> list[ConsentState]:
    """Project ORM consent rows to pure domain states (no I/O downstream)."""
    return [
        ConsentState(
            consent_type=c.consent_type,
            granted=c.granted,
            revoked=c.revoked_at is not None,
        )
        for c in consents
    ]


class ComplianceService:
    """Use-cases: list / grant / revoke consents, record + read audit events."""

    async def list_consents(self, owner_id: uuid.UUID) -> list[ConsentView]:
        async with UnitOfWork() as uow:
            rows = await ComplianceRepository(uow.session).list_consents(owner_id)
            return [_consent_view(c) for c in rows]

    async def grant_consent(
        self, owner_id: uuid.UUID, payload: ConsentGrant
    ) -> ConsentView:
        """Grant or update a consent, stamping version + timestamp (TZ §5.12).

        A prior record of the same type is superseded in place so there is one
        current record per type; the audit journal preserves the change history.
        """
        async with UnitOfWork() as uow:
            repo = ComplianceRepository(uow.session)
            consent = await repo.get_consent(owner_id, payload.consent_type)
            now = datetime.now(UTC)
            if consent is None:
                consent = Consent(
                    owner_id=owner_id,
                    consent_type=payload.consent_type,
                    granted=payload.granted,
                    version=payload.version,
                    granted_at=now,
                    revoked_at=None,
                )
                await repo.add_consent(consent)
            else:
                consent.granted = payload.granted
                consent.version = payload.version
                consent.granted_at = now
                consent.revoked_at = None
                await uow.session.flush()
            await repo.add_audit_event(
                self._event(
                    owner_id,
                    action="consent.granted",
                    entity_type="consent",
                    entity_id=payload.consent_type.value,
                    meta={"version": payload.version, "granted": payload.granted},
                )
            )
            return _consent_view(consent)

    async def revoke_consent(
        self, owner_id: uuid.UUID, consent_type: ConsentType
    ) -> ConsentView:
        """Revoke an owner's consent of a type (TZ §5.12). 404 if none exists."""
        async with UnitOfWork() as uow:
            repo = ComplianceRepository(uow.session)
            consent = await repo.get_consent(owner_id, consent_type)
            if consent is None:
                raise NotFoundError("Consent not found.", code="consent_not_found")
            consent.granted = False
            consent.revoked_at = datetime.now(UTC)
            await uow.session.flush()
            await repo.add_audit_event(
                self._event(
                    owner_id,
                    action="consent.revoked",
                    entity_type="consent",
                    entity_id=consent_type.value,
                    meta={},
                )
            )
            return _consent_view(consent)

    async def list_audit(
        self, owner_id: uuid.UUID, *, limit: int = _DEFAULT_AUDIT_LIMIT, offset: int = 0
    ) -> list[AuditEventView]:
        """Owner-scoped audit page, newest first (TZ §10, §11.4)."""
        bounded = max(1, min(limit, _MAX_AUDIT_LIMIT))
        async with UnitOfWork() as uow:
            rows: Sequence[AuditEvent] = await ComplianceRepository(
                uow.session
            ).list_audit_events(owner_id, limit=bounded, offset=max(0, offset))
            return [_audit_view(e) for e in rows]

    async def ensure_action_allowed(self, owner_id: uuid.UUID, action: str) -> None:
        """Gate ``action`` behind an active consent (TZ §10).

        Loads the owner's consents, projects them to pure states, and delegates
        the decision to the domain. Importable by other modules before sensitive
        operations. Raises ``ForbiddenError`` (``consent_required``) when missing.
        """
        async with UnitOfWork() as uow:
            rows = await ComplianceRepository(uow.session).list_consents(owner_id)
        ensure_consent(_states(rows), action)

    async def record_event(
        self,
        owner_id: uuid.UUID | None,
        action: str,
        entity_type: str,
        entity_id: str | None = None,
        meta: dict | None = None,
    ) -> AuditEventView:
        """Append one audit event (TZ §10, §11.4). One commit, append-only.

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
