"""Pydantic request/response schemas for the `search` module (CONVENTIONS §3).

Format validation only - the match-score business rule lives in
``domain/match.py``. See docs/api/search.md for the contract (TZ §5.7).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """POST /search body - query criteria + the resume to score against (TZ §5.7).

    ``sources`` accepts one or more source names - results are fetched from
    each and merged into one ranked list.
    """

    resume_id: str
    sources: list[str] = Field(min_length=1)
    role: str | None = Field(default=None, max_length=255)
    stack: list[str] = Field(default_factory=list)
    salary_from: int | None = Field(default=None, ge=0)
    location: str | None = Field(default=None, max_length=255)
    # hh experience code: noExperience | between1And3 | between3And6 | moreThan6.
    experience: str | None = Field(default=None, max_length=32)
    is_remote: bool | None = None
    limit: int = Field(default=20, ge=1, le=200)


class ScoredVacancy(BaseModel):
    """One vacancy with its match score and reasons (TZ §5.7)."""

    source: str
    external_id: str
    title: str
    company: str | None
    url: str | None
    salary_from: int | None = None
    salary_to: int | None = None
    currency: str | None = None
    # Human-readable brief (requirements / responsibilities / conditions) the AI
    # screener and cover-letter writer read - empty when the source gives nothing.
    description: str = ""
    # hh flags a vacancy that requires an employer test/questionnaire before applying
    # (userTestPresent). The autopilot can drop these before the AI stage (skip_tests).
    test_required: bool = False
    score: int = Field(ge=0, le=100)
    reasons: list[str]


class SearchResult(BaseModel):
    """POST /search response - vacancies ranked high-to-low by score (TZ §5.7).

    ``failed_sources`` lists sources that were requested but errored while
    fetching (e.g. hh.ru's anti-bot) - the search still succeeds with whatever
    the other sources returned, so the UI can surface a soft warning instead of
    losing every result over one flaky source.
    """

    resume_id: str
    sources: list[str]
    failed_sources: list[str] = Field(default_factory=list)
    total: int
    items: list[ScoredVacancy]
