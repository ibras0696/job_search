"""Pydantic request/response schemas for the `compliance` module (CONVENTIONS §3).

Format validation only. The module exposes the append-only audit journal.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AuditEventView(BaseModel):
    """An audit-journal entry projected to the owner (TZ §11.4)."""

    id: str
    action: str
    entity_type: str
    entity_id: str | None
    meta: dict
    created_at: datetime
