"""ORM models for the `autopilot` module. Extend `BaseDBModel`."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel


class AutopilotSettings(BaseDBModel):
    """One owner-scoped settings row for auto-search and auto-apply."""

    __tablename__ = "autopilot_settings"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, unique=True, nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resume_id: Mapped[uuid.UUID | None] = mapped_column(PgUUID(as_uuid=True), nullable=True)
    role: Mapped[str | None] = mapped_column(String(255), nullable=True)
    salary_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # hh location code (area) and required-experience code (noExperience /
    # between1And3 / between3And6 / moreThan6), applied as search filters.
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    experience: Mapped[str | None] = mapped_column(String(32), nullable=True)
    stack: Mapped[list[str]] = mapped_column(ARRAY(String(128)), default=list, nullable=False)
    # Free-text extra preferences ("доп-промт") the AI screener weighs on top of
    # the structured filters (e.g. "продуктовые компании, без крипты, только remote").
    preferences: Mapped[str | None] = mapped_column(Text, nullable=True)
    remote_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_limit: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    cover_tone: Mapped[str] = mapped_column(String(32), default="business", nullable=False)
    sources: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    followup_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    followup_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    followup_max_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    followup_mode: Mapped[str] = mapped_column(String(32), default="suggest", nullable=False)

