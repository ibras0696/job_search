"""Pydantic request/response schemas for the `applications` module (CONVENTIONS §3).

Format validation only - funnel transition rules live in `domain/rules.py`.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.modules.applications.domain.stages import FunnelStage


class ApplicationCreate(BaseModel):
    """POST /applications body - create an application ("otklik") (TZ §5.8, §9)."""

    resume_id: str
    vacancy_ref: str = Field(min_length=1, max_length=512)
    cover_letter: str | None = None


class ApplicationApply(BaseModel):
    """POST /applications/apply body - the end-to-end apply pipeline (TZ §9, §24).

    The owner picks a resume and a vacancy from a source. ``cover_letter`` is
    optional: when absent, the ai layer generates one from the resume + vacancy.
    ``auto_apply`` marks an autopilot send (recorded in the audit journal).
    """

    resume_id: str
    source: str = Field(min_length=1, max_length=64)
    vacancy_id: str = Field(min_length=1, max_length=512)
    vacancy_title: str = Field(min_length=1, max_length=255)
    vacancy_text: str = Field(min_length=1, max_length=20000)
    cover_letter: str | None = Field(default=None, max_length=20000)
    # Override the platform resume identity to apply with (Mode 3 uses the
    # dedicated platform resume). Empty -> the resume's own platform hash / default.
    resume_hash: str | None = Field(default=None, max_length=64)
    auto_apply: bool = False


class StageTransition(BaseModel):
    """POST /applications/{id}/transition body (TZ §9.2)."""

    target: FunnelStage


class ApplicationView(BaseModel):
    """Safe projection returned to the owner (TZ §5.8).

    ``external_ref`` carries the source's reference for a sent application (e.g.
    an hh negotiation id). It is part of the apply result; persisting it on the
    row needs a new ``application.external_ref`` column (flagged as a seam).
    """

    id: str
    resume_id: str
    vacancy_ref: str
    vacancy_title: str | None = None
    cover_letter: str | None
    stage: FunnelStage
    external_ref: str | None = None
    # Which source the application went through (hh_web / superjob / …) - lets the
    # funnel colour-tag and filter cards by platform.
    source: str | None = None


class FunnelSummary(BaseModel):
    """GET /applications/funnel - counts per stage (TZ §9.2, §12)."""

    counts: dict[str, int]
    total: int


class StageChange(BaseModel):
    """One application whose stage advanced during a status sync."""

    application_id: str
    vacancy_title: str | None
    from_stage: FunnelStage
    to_stage: FunnelStage


class StatusSyncResult(BaseModel):
    """POST /applications/sync - outcome of reconciling stages from the platform.

    ``connected`` is false when the owner has no platform session to read from;
    ``checked`` counts the non-terminal applications examined, ``updated`` how
    many advanced, and ``changes`` lists them for a toast/log.
    """

    connected: bool
    checked: int
    updated: int
    changes: list[StageChange] = Field(default_factory=list)
