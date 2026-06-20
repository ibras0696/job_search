"""Pydantic request/response schemas for the `compliance` module (CONVENTIONS §3).

Format validation only - consent validity and gating live in `domain/`.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from src.modules.compliance.domain.consent_types import ConsentType


class ConsentGrant(BaseModel):
    """POST /compliance/consents body - grant or update a consent (TZ §5.12)."""

    consent_type: ConsentType
    version: str = Field(min_length=1, max_length=64)
    granted: bool = True


class ConsentView(BaseModel):
    """A consent record projected to the owner (TZ §10)."""

    consent_type: ConsentType
    granted: bool
    version: str
    active: bool
    granted_at: datetime
    revoked_at: datetime | None


class AuditEventView(BaseModel):
    """An audit-journal entry projected to the owner (TZ §10, §11.4)."""

    id: str
    action: str
    entity_type: str
    entity_id: str | None
    meta: dict
    created_at: datetime
