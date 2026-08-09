"""ORM models for the `applications` module (TZ §5.8, §9, §6). Extend `BaseDBModel`.

An application ("otklik") records a job application: a vacancy reference, the
resume used, an optional cover letter, and the current funnel stage. Owner-scoped.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import Mapped, mapped_column

from src.common.base_model import BaseDBModel
from src.modules.applications.domain.stages import FunnelStage


class Application(BaseDBModel):
    """A job application in the funnel - owner-scoped (TZ §5.8, §9)."""

    __tablename__ = "application"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("resume.id"), index=True, nullable=False
    )
    # Opaque reference to a vacancy from a source connector (TZ §8). Not an FK:
    # vacancies are external and not persisted as rows in this slice.
    vacancy_ref: Mapped[str] = mapped_column(String(512), nullable=False)
    cover_letter: Mapped[str | None] = mapped_column(Text, nullable=True)
    # External id returned by the source connector when the application was sent
    # (used later to sync status from the source). Null until sent (TZ §9).
    external_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stage: Mapped[FunnelStage] = mapped_column(
        SAEnum(
            FunnelStage,
            name="funnel_stage",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=FunnelStage.DRAFT,
        nullable=False,
        index=True,
    )
    source: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    vacancy_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Which autopilot task (campaign) produced this application, if any - used to
    # count a task's progress toward its target. Nullable: manual/continuous applies.
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), nullable=True, index=True
    )
