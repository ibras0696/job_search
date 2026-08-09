"""ORM models for the `autopilot` module. Extend `BaseDBModel`."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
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
    # Pipeline strategy (engine): how the autopilot decides + applies.
    #   algorithmic        - no AI: keyword filter + resume↔vacancy stack match + template letter
    #   ai_screening       - AI screens vacancies + writes letters (default, current behaviour)
    #   ai_tailored_resume - AI builds a resume tailored to each vacancy, pushes it to hh, applies with it
    engine_mode: Mapped[str] = mapped_column(String(32), default="ai_screening", nullable=False)
    # Keyword include (also added to the search query) and exclude filters, applied
    # algorithmically against the vacancy title + description in every mode.
    include_keywords: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    exclude_keywords: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    # Drop vacancies that require an employer test/questionnaire BEFORE the AI stage.
    skip_tests: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Template cover letter for the algorithmic mode (placeholders
    # {vacancy_title} {company} {role} {skills}); when empty a sane default is used.
    cover_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Dedicated hh resume the platform OWNS for engine ``ai_tailored_resume`` -
    # Mode 3 rewrites and applies with THIS resume per vacancy, so the user's own
    # resumes are never touched. Empty -> Mode 3 falls back to the selected resume.
    autopilot_hh_resume_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    remote_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_limit: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    cover_tone: Mapped[str] = mapped_column(String(32), default="business", nullable=False)
    sources: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    followup_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    followup_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    followup_max_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    followup_mode: Mapped[str] = mapped_column(String(32), default="suggest", nullable=False)


class AutopilotTask(BaseDBModel):
    """A discrete auto-apply campaign: apply until ``target_count`` is reached.

    Unlike ``AutopilotSettings`` (one continuous config per owner), a task is a
    bounded campaign - the owner can run several, each with its own target,
    platforms and a resume PER platform. Search filters (role/stack/keywords) are
    taken from the owner's ``AutopilotSettings``; the task owns the campaign bits.
    Progress is counted from ``Application.task_id``; the scan marks it ``done``
    once ``sent_count >= target_count``.
    """

    __tablename__ = "autopilot_task"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), default="Задача", nullable=False)
    target_count: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    sent_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # active | paused | done
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False, index=True)
    sources: Mapped[list[str]] = mapped_column(ARRAY(String(64)), default=list, nullable=False)
    # {source: resume_id} - a resume chosen per platform.
    source_resumes: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    engine_mode: Mapped[str] = mapped_column(String(32), default="ai_screening", nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

