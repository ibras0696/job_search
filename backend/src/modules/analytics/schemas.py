"""Pydantic response schemas for the `analytics` module (CONVENTIONS §3).

Format/shape only - the conversion math lives in ``domain/funnel.py``.
See docs/api/analytics.md for the contract (TZ §12.3).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class FunnelStageView(BaseModel):
    """One funnel stage with its count and conversion from funnel entry."""

    stage: str
    count: int
    conversion_rate: float = Field(ge=0.0, le=1.0)


class FunnelView(BaseModel):
    """GET /analytics/funnel - funnel counts + conversions (TZ §12.3)."""

    total: int
    stages: list[FunnelStageView]
    sent_to_replied: float = Field(ge=0.0, le=1.0)
    replied_to_invited: float = Field(ge=0.0, le=1.0)


class OverviewView(BaseModel):
    """GET /analytics/overview - top-line KPIs (TZ §12.3)."""

    total_applications: int
    responses: int
    response_rate: float = Field(ge=0.0, le=1.0)
    active_searches: int
