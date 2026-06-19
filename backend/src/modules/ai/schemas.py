"""Pydantic request/response schemas for the `ai` module (CONVENTIONS §3).

Format validation only - prompt assembly and routing live in the service +
``llm/`` layers. See docs/api/ai.md for the contract.
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class CoverLetterRequest(BaseModel):
    """POST /ai/cover-letter body (TZ §5.4, §24.3).

    Resume content comes from an owned ``resume_id`` OR inline ``resume_text``;
    the "exactly one source" rule is enforced as a business rule in the service.
    """

    resume_id: uuid.UUID | None = None
    resume_text: str | None = Field(default=None, max_length=20000)
    vacancy_title: str = Field(min_length=1, max_length=255)
    vacancy_text: str = Field(min_length=1, max_length=20000)


class CoverLetterResult(BaseModel):
    """POST /ai/cover-letter result (TZ §5.4)."""

    text: str
    model: str


class AnalyzeResumeRequest(BaseModel):
    """POST /ai/analyze-resume body - an owned resume to analyze (TZ §5.5)."""

    resume_id: uuid.UUID


class AnalyzeResumeResult(BaseModel):
    """POST /ai/analyze-resume result (TZ §5.5, §24.3)."""

    id: str
    model: str
    fields: dict


class ProviderView(BaseModel):
    """GET /ai/providers item - a configured provider + its model classes (TZ §24)."""

    provider: str
    models: dict[str, str]
