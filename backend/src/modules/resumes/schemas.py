"""Pydantic request/response schemas for the `resumes` module (CONVENTIONS §3).

Format validation only - business rules (source consistency) live in `domain/`.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.modules.resumes.models import ResumeSourceKind


class ResumeCreate(BaseModel):
    """POST /resumes body (TZ §5.5)."""

    title: str = Field(min_length=1, max_length=255)
    source_kind: ResumeSourceKind
    file_ref: str | None = Field(default=None, max_length=512)
    raw_text: str | None = None
    meta: dict = Field(default_factory=dict)
    is_default: bool = False


class ResumeUpdate(BaseModel):
    """PATCH /resumes/{id} body - partial."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    raw_text: str | None = None
    file_ref: str | None = Field(default=None, max_length=512)
    meta: dict | None = None
    is_default: bool | None = None


class ResumeView(BaseModel):
    """Safe projection returned to the owner (TZ §5.5)."""

    id: str
    title: str
    source_kind: ResumeSourceKind
    file_ref: str | None
    raw_text: str | None
    meta: dict
    is_default: bool


class ResumeAnalysisResult(BaseModel):
    """POST /resumes/{id}/analyze result (TZ §5.5, §24.3)."""

    id: str
    model: str
    fields: dict


class ResumeAuthorRequest(BaseModel):
    """POST /resumes/author body - free text about the candidate that the AI
    turns into the structured canonical resume (TZ §5.5)."""

    free_text: str = Field(min_length=20, max_length=20000)
    # Which resume to write into; omit to target (or create) the default one.
    resume_id: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)


class ResumePlatformStatus(BaseModel):
    """One resume platform + whether the owner has it connected (GET /resumes/platforms)."""

    name: str
    label: str
    can_read: bool
    can_write: bool
    connected: bool


class PlatformResumeView(BaseModel):
    """A resume as it exists on a platform (POST /resumes/platforms/{name}/pull)."""

    platform: str
    label: str
    hash: str | None
    title: str
    role: str
    skills: list[str]
    experience: list[dict]
    education: list[dict]
    experience_years: int


class PlatformResumeRefView(BaseModel):
    """One of the owner's resumes on a platform (GET /resumes/platforms/{name}/resumes)."""

    hash: str
    title: str


class PlatformPullRequest(BaseModel):
    """Body for platform pull - which platform resume to read (default if omitted)."""

    resume_hash: str | None = None


class PlatformSyncRequest(BaseModel):
    """Body for platform import/push - which canonical resume to sync (default if
    omitted) and, for import, which platform resume to read from."""

    resume_id: str | None = None
    resume_hash: str | None = None


class PlatformPushResult(BaseModel):
    """POST /resumes/platforms/{name}/push result."""

    ok: bool
    hash: str | None = None
    detail: str | None = None
