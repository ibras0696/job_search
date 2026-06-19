"""ORM models for the `auth` module (TZ §6). Extend `BaseDBModel`.

Holds the identity + moderation + consent tables: ``User``, ``ModerationRequest``
and ``Consent``. Enum values mirror TZ §6 exactly.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


def _enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    """Persist enum *values* (lowercase per TZ §6), not member names."""
    return [member.value for member in enum_cls]


class UserRole(enum.StrEnum):
    """Account role (TZ §3, §6)."""

    SEEKER = "seeker"
    SUPERADMIN = "superadmin"


class UserStatus(enum.StrEnum):
    """Account lifecycle status, gated by moderation (TZ §3, §6)."""

    PENDING = "pending"
    ACTIVE = "active"
    BLOCKED = "blocked"


class ModerationStatus(enum.StrEnum):
    """Moderation decision states (TZ §6, §11.1)."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    BLACKLISTED = "blacklisted"


class ConsentType(enum.StrEnum):
    """Consent kinds tracked for 152-FZ (TZ §6, §10)."""

    PDN_PROCESSING = "pdn_processing"
    PRIVACY_POLICY = "privacy_policy"


class User(BaseDBModel):
    """A platform account (TZ §6)."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role", values_callable=_enum_values),
        default=UserRole.SEEKER,
        nullable=False,
    )
    status: Mapped[UserStatus] = mapped_column(
        SAEnum(UserStatus, name="user_status", values_callable=_enum_values),
        default=UserStatus.PENDING,
        nullable=False,
    )
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ModerationRequest(BaseDBModel):
    """A registration awaiting superadmin decision (TZ §6, §11.1)."""

    __tablename__ = "moderation_request"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    status: Mapped[ModerationStatus] = mapped_column(
        SAEnum(ModerationStatus, name="moderation_status", values_callable=_enum_values),
        default=ModerationStatus.PENDING,
        nullable=False,
    )
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)


class Consent(BaseDBModel):
    """A versioned consent record for 152-FZ (TZ §6, §10)."""

    __tablename__ = "consent"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    type: Mapped[ConsentType] = mapped_column(
        SAEnum(ConsentType, name="consent_type", values_callable=_enum_values), nullable=False
    )
    policy_version: Mapped[str] = mapped_column(String(64), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
