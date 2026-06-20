"""ORM models for the `compliance` module (TZ §6, §10). Extend `BaseDBModel`.

Two tables: ``Consent`` records versioned 152-FZ consents (owner-scoped), and
``AuditEvent`` is an append-only journal of compliance-relevant actions. Audit
rows are never updated or deleted (CONVENTIONS §0, §8).

Tables are namespaced (``compliance_consent``, ``audit_event``) so they do not
collide with the auth module's registration-time ``consent`` table.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel
from src.modules.compliance.domain.consent_types import ConsentType


def _enum_values(e: type[ConsentType]) -> list[str]:
    return [m.value for m in e]


class Consent(BaseDBModel):
    """A versioned 152-FZ consent owned by a user (TZ §10, §5.12).

    One active record per type and owner; granting again supersedes the prior
    record. ``revoked_at`` flips the record inactive without deleting history.
    """

    __tablename__ = "compliance_consent"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    consent_type: Mapped[ConsentType] = mapped_column(
        SAEnum(
            ConsentType,
            name="compliance_consent_type",
            values_callable=_enum_values,
        ),
        nullable=False,
        index=True,
    )
    granted: Mapped[bool] = mapped_column(nullable=False, default=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class AuditEvent(BaseDBModel):
    """An append-only audit-journal entry (TZ §10, §5.12, §11.4).

    ``owner_id`` is nullable for system-originated events. Rows are written once
    and never mutated; there is no update or hard-delete path (CONVENTIONS §8).
    """

    __tablename__ = "audit_event"

    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
