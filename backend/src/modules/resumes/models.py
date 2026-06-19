"""ORM models for the `resumes` module (TZ §5.5, §6). Extend `BaseDBModel`.

A resume is owner-scoped, canonical in the DB: it carries a title, a source
(an uploaded file ref OR pasted text), AI-parsed structured fields (`meta`), and
an `is_default` flag. Only one default per owner is enforced in the service layer.
"""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class ResumeSourceKind(enum.StrEnum):
    """Where the resume content comes from (TZ §5.5)."""

    UPLOAD = "upload"  # references an uploaded file (file_ref set)
    TEXT = "text"  # pasted plain text (raw_text set)


class Resume(BaseDBModel):
    """A user's resume - canonical, structured, owner-scoped (TZ §5.5)."""

    __tablename__ = "resume"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_kind: Mapped[ResumeSourceKind] = mapped_column(
        SAEnum(
            ResumeSourceKind,
            name="resume_source_kind",
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    # Exactly one of these is set, depending on source_kind (enforced in domain).
    file_ref: Mapped[str | None] = mapped_column(String(512), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    # AI-parsed / structured fields: skills, experience, summary, ats_notes (TZ §5.5).
    meta: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
