"""Pydantic request/response schemas for the `ai` module (CONVENTIONS §3).

Format validation only - prompt assembly and routing live in the service +
``llm/`` layers. See docs/api/ai.md for the contract.
"""

from __future__ import annotations

import uuid
from datetime import datetime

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


class VacancyInsightsRequest(BaseModel):
    """POST /ai/vacancy-insights body (TZ §24.3)."""

    vacancy_title: str = Field(min_length=1, max_length=255)
    vacancy_text: str = Field(min_length=1, max_length=20000)
    resume_id: uuid.UUID | None = None


class VacancyInsightsResult(BaseModel):
    """POST /ai/vacancy-insights result (TZ §24.3)."""

    key_requirements: list[str]
    red_flags: list[str]
    culture_signals: list[str]
    fit_notes: str
    model: str


class AiLimitSettingsView(BaseModel):
    """Global AI usage limits visible to superadmin."""

    enabled: bool
    daily_calls_per_user: int
    daily_input_chars_per_user: int
    daily_output_chars_per_user: int


class AiLimitSettingsPatch(BaseModel):
    """PATCH body for global AI usage limits."""

    enabled: bool | None = None
    daily_calls_per_user: int | None = Field(default=None, ge=0)
    daily_input_chars_per_user: int | None = Field(default=None, ge=0)
    daily_output_chars_per_user: int | None = Field(default=None, ge=0)


class UserAiLimitSettingsView(BaseModel):
    """Owner-controlled guardrails for calls made with the owner's own key."""

    enabled: bool
    daily_calls: int
    daily_input_chars: int
    daily_output_chars: int
    has_user_llm_key: bool


class UserAiLimitSettingsPatch(BaseModel):
    """PATCH body for owner-controlled AI limits."""

    enabled: bool | None = None
    daily_calls: int | None = Field(default=None, ge=0)
    daily_input_chars: int | None = Field(default=None, ge=0)
    daily_output_chars: int | None = Field(default=None, ge=0)


class AiUsageOverview(BaseModel):
    """Platform-wide AI usage totals."""

    total_calls: int
    ok_calls: int
    failed_calls: int
    input_chars: int
    output_chars: int
    tokens_in: int
    tokens_out: int
    platform_key_calls: int
    by_task: dict[str, int]
    by_provider: dict[str, int]


class AiUserUsage(BaseModel):
    """AI usage grouped by user."""

    user_id: str | None
    email: str | None
    calls: int
    input_chars: int
    output_chars: int
    tokens_in: int
    tokens_out: int
    last_used_at: datetime | None


class AiUsageEventView(BaseModel):
    """Recent AI usage event row for superadmin diagnostics."""

    id: str
    user_id: str | None
    email: str | None
    task: str
    provider: str
    model: str
    input_chars: int
    output_chars: int
    tokens_in: int | None
    tokens_out: int | None
    latency_ms: int
    ok: bool
    error_code: str | None
    used_platform_key: bool
    created_at: datetime
