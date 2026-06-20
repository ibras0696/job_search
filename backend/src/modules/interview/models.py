"""ORM models for the `interview` module (TZ §6, §7.6). Extend `BaseDBModel`.

An interview-prep session is owner-scoped: it pins the resume it was built from,
the target vacancy (title + description) and the AI-generated questions grouped by
category (stored as JSON), so a candidate can revisit and train against them.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class InterviewSession(BaseDBModel):
    """A persisted AI interview-prep session, owner-scoped (TZ §7.6)."""

    __tablename__ = "interview_session"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("resume.id"), nullable=False
    )
    vacancy_title: Mapped[str] = mapped_column(String(255), nullable=False)
    vacancy_text: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    # AI-generated questions grouped by category (TZ §7.6).
    questions: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
