"""Pydantic request/response schemas for the `search` module (CONVENTIONS §3).

Format validation only - the match-score business rule lives in
``domain/match.py``. See docs/api/search.md for the contract (TZ §5.7).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """POST /search body - query criteria + the resume to score against (TZ §5.7)."""

    resume_id: str
    source: str = Field(min_length=1, max_length=64)
    role: str | None = Field(default=None, max_length=255)
    stack: list[str] = Field(default_factory=list)
    salary_from: int | None = Field(default=None, ge=0)
    location: str | None = Field(default=None, max_length=255)
    is_remote: bool | None = None
    limit: int = Field(default=20, ge=1, le=100)


class ScoredVacancy(BaseModel):
    """One vacancy with its match score and reasons (TZ §5.7)."""

    source: str
    external_id: str
    title: str
    company: str | None
    url: str | None
    score: int = Field(ge=0, le=100)
    reasons: list[str]


class SearchResult(BaseModel):
    """POST /search response - vacancies ranked high-to-low by score (TZ §5.7)."""

    resume_id: str
    source: str
    total: int
    items: list[ScoredVacancy]
