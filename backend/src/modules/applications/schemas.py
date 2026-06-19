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


class StageTransition(BaseModel):
    """POST /applications/{id}/transition body (TZ §9.2)."""

    target: FunnelStage


class ApplicationView(BaseModel):
    """Safe projection returned to the owner (TZ §5.8)."""

    id: str
    resume_id: str
    vacancy_ref: str
    cover_letter: str | None
    stage: FunnelStage


class FunnelSummary(BaseModel):
    """GET /applications/funnel - counts per stage (TZ §9.2, §12)."""

    counts: dict[str, int]
    total: int
