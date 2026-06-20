"""Pydantic request/response schemas for the `interview` module.

Format validation only - business rules live in `domain/` (CONVENTIONS §3).
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class InterviewPrepRequest(BaseModel):
    """POST /interview/prep body (TZ §7.6)."""

    resume_id: str
    vacancy_title: str = Field(min_length=1, max_length=255)
    vacancy_text: str = Field(min_length=1)


class InterviewFeedbackRequest(BaseModel):
    """POST /interview/sessions/{id}/feedback body (TZ §7.6)."""

    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)


class InterviewSessionSummary(BaseModel):
    """Compact projection for the sessions list (TZ §7.6)."""

    id: str
    resume_id: str
    vacancy_title: str
    model: str
    question_count: int


class InterviewSessionView(BaseModel):
    """Full session projection with its generated questions (TZ §7.6)."""

    id: str
    resume_id: str
    vacancy_title: str
    vacancy_text: str
    model: str
    questions: list[dict]


class InterviewFeedbackResult(BaseModel):
    """POST /interview/sessions/{id}/feedback result (TZ §7.6)."""

    id: str
    model: str
    feedback: str
