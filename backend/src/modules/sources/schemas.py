"""Pydantic request/response schemas for the `sources` module.

Format validation only - business rules live in `domain/` (CONVENTIONS §3).
See docs/api/sources.md for the contract.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SourceSearchRequest(BaseModel):
    """POST /sources/search body - normalised cross-source criteria (TZ §8)."""

    source: str = Field(min_length=1, max_length=64)
    role: str | None = Field(default=None, max_length=255)
    stack: list[str] = Field(default_factory=list)
    salary_from: int | None = Field(default=None, ge=0)
    location: str | None = Field(default=None, max_length=128)
    is_remote: bool | None = None


class VacancyView(BaseModel):
    """A normalised vacancy returned by a connector (TZ §8)."""

    source: str
    external_id: str
    title: str
    company: str | None = None
    url: str | None = None


class SourceCapabilitiesView(BaseModel):
    """What a registered source supports (TZ §8.1)."""

    can_read: bool
    can_apply: bool
    requires_oauth: bool
    rate_limit_per_min: int | None = None


class SourceOnboardingView(BaseModel):
    """Connection instructions surfaced to the UI (TZ §8.5)."""

    auth_type: str
    setup_url: str | None
    docs_url: str | None
    required_fields: list[str]
    instructions: str | None


class SourceView(BaseModel):
    """GET /sources item - a registered source with its metadata (TZ §8.5)."""

    name: str
    capabilities: SourceCapabilitiesView
    onboarding: SourceOnboardingView
