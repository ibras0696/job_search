"""ORM models for the `credentials` module (TZ §6). Extend `BaseDBModel`.

Encrypted platform/AI secrets. Only ciphertext is persisted; plaintext is never
stored and never returned (TZ §5.3, §10).
"""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, LargeBinary, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class CredentialKind(enum.StrEnum):
    """Whether the secret is for a job source or an AI provider (TZ §6)."""

    SOURCE = "source"
    LLM = "llm"


class Credential(BaseDBModel):
    """An encrypted secret owned by a user (TZ §6, §5.3)."""

    __tablename__ = "credential"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    kind: Mapped[CredentialKind] = mapped_column(
        SAEnum(
            CredentialKind,
            name="credential_kind",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(32), default="api_key", nullable=False)
    encrypted_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    last4: Mapped[str] = mapped_column(String(8), nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # meta: base_url, model, scopes, expires_at (TZ §6).
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PlatformAiProvider(BaseDBModel):
    """A platform-wide AI provider key managed by the superadmin (not owner-scoped).

    Users without their own LLM credential fall back to the enabled default here,
    so the platform can supply AI centrally while still letting a user override
    with a personal key (hybrid model). Only ciphertext is persisted.
    """

    __tablename__ = "platform_ai_provider"

    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(32), default="api_key", nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    encrypted_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    last4: Mapped[str] = mapped_column(String(8), nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # meta: base_url, model, agent_id (Timeweb), org (OpenAI).
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
