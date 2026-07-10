"""Pydantic schemas for the `autopilot` module."""

from __future__ import annotations

import enum
from datetime import datetime

from pydantic import BaseModel, Field

from src.modules.applications.domain.stages import FunnelStage


class CoverTone(enum.StrEnum):
    BUSINESS = "business"
    FRIENDLY = "friendly"
    BRIEF = "brief"


class FollowupMode(enum.StrEnum):
    SUGGEST = "suggest"
    AUTO = "auto"


class RunMode(enum.StrEnum):
    PREVIEW = "preview"
    DRAFT = "draft"
    SEND = "send"


class AutopilotSettingsView(BaseModel):
    enabled: bool
    resume_id: str | None
    role: str | None
    salary_from: int | None
    location: str | None
    experience: str | None
    preferences: str | None
    stack: list[str]
    remote_only: bool
    daily_limit: int
    cover_tone: CoverTone
    sources: list[str]
    followup_enabled: bool
    followup_days: int
    followup_max_attempts: int
    followup_mode: FollowupMode


class AutopilotSettingsPatch(BaseModel):
    enabled: bool | None = None
    resume_id: str | None = None
    role: str | None = Field(default=None, max_length=255)
    salary_from: int | None = Field(default=None, ge=0)
    location: str | None = Field(default=None, max_length=120)
    experience: str | None = Field(default=None, max_length=32)
    preferences: str | None = Field(default=None, max_length=2000)
    stack: list[str] | None = None
    remote_only: bool | None = None
    daily_limit: int | None = Field(default=None, ge=1, le=100)
    cover_tone: CoverTone | None = None
    sources: list[str] | None = None
    followup_enabled: bool | None = None
    followup_days: int | None = Field(default=None, ge=1, le=60)
    followup_max_attempts: int | None = Field(default=None, ge=1, le=10)
    followup_mode: FollowupMode | None = None


class AutopilotRunRequest(BaseModel):
    mode: RunMode
    limit: int | None = Field(default=None, ge=1, le=100)


class AutopilotCandidate(BaseModel):
    source: str
    external_id: str
    title: str
    company: str | None
    url: str | None
    score: int = Field(ge=0, le=100)
    reasons: list[str]


class AutopilotApplicationResult(BaseModel):
    source: str
    external_id: str
    vacancy_ref: str
    action: str
    application_id: str | None = None
    stage: FunnelStage | None = None


class AutopilotSkippedResult(BaseModel):
    source: str
    external_id: str
    vacancy_ref: str
    reason: str


class AutopilotRunResult(BaseModel):
    mode: RunMode
    resume_id: str
    daily_limit: int
    sent_today: int
    candidates: list[AutopilotCandidate]
    applications: list[AutopilotApplicationResult]
    skipped: list[AutopilotSkippedResult]


class AutopilotStatusView(BaseModel):
    """Live counters derived from the owner's real applications (TZ §9.2)."""

    enabled: bool
    daily_limit: int
    sent_today: int
    remaining_today: int
    applied_total: int
    by_stage: dict[str, int]
    last_application_at: datetime | None


class AutopilotLogEntry(BaseModel):
    """One dispatch in the autopilot feed - a real application row."""

    id: str
    vacancy_ref: str
    vacancy_title: str | None
    stage: FunnelStage
    external_ref: str | None
    created_at: datetime
