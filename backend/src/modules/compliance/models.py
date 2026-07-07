"""ORM models for the `compliance` module (TZ §11.4). Extend `BaseDBModel`.

``AuditEvent`` is an append-only journal of relevant actions. Audit rows are
never updated or deleted (CONVENTIONS §0, §8).
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class AuditEvent(BaseDBModel):
    """An append-only audit-journal entry (TZ §11.4).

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
