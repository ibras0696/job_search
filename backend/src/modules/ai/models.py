"""ORM models for the `ai` module (TZ §6). Extend `BaseDBModel`.

Models are defined here during the owning sprint. The import keeps the module's
metadata reachable by Alembic once tables are added.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class AiLimitSettings(BaseDBModel):
    """Global AI consumption limits controlled by the superadmin.

    A single non-deleted row is used as the platform-wide policy. Counts are
    enforced per user over the current UTC day before each LLM call.
    """

    __tablename__ = "ai_limit_settings"

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    daily_calls_per_user: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    daily_input_chars_per_user: Mapped[int] = mapped_column(Integer, default=200000, nullable=False)
    daily_output_chars_per_user: Mapped[int] = mapped_column(Integer, default=200000, nullable=False)


class UserAiLimitSettings(BaseDBModel):
    """Owner-controlled limits for AI calls made with the owner's own key.

    Platform limits never apply to user-paid keys. This row lets a user add a
    personal guardrail if they want one; by default it is disabled.
    """

    __tablename__ = "user_ai_limit_settings"
    __table_args__ = (UniqueConstraint("owner_id", name="uq_user_ai_limit_settings_owner"),)

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_calls: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    daily_input_chars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    daily_output_chars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class AiUsageEvent(BaseDBModel):
    """One AI call recorded for superadmin analytics (per user / task / tokens).

    Written at the service boundary after each LLM call so the platform can see
    who used AI, for what kind of request, and the input/output volume - whether
    the call ran on the user's own key or the platform's shared key.
    """

    __tablename__ = "ai_usage_event"

    # Null only for system-initiated calls with no owner in scope.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=True
    )
    task: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    tokens_in: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_out: Mapped[int | None] = mapped_column(Integer, nullable=True)
    input_chars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_chars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ok: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    used_platform_key: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
