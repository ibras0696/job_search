"""ResumePlatform contract + DTOs (CONVENTIONS §4, mirrors sources/connectors).

A resume platform is an external place a user keeps a resume (hh.ru, and later
others). JobPilot's canonical resume is the source of truth; a platform can be
*read* (Pull - show what's there / import it) and *written* (Push - overwrite the
platform's resume from the canonical one). New platform = one adapter file + a
registry line, no core changes (OCP).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(slots=True)
class ResumePlatformCapabilities:
    """What a resume platform supports."""

    can_read: bool = True
    can_write: bool = False


@dataclass(slots=True)
class PlatformResume:
    """A resume as it exists on a platform, normalised to the canonical shape.

    ``fields`` is ready for ``resumes.domain.rules.normalize_meta`` (keys:
    ``role, contacts, skills, experience[], education[], experience_years``) so
    importing it into the canonical resume needs no translation. ``hash`` is the
    platform's own id for the resume (hh resume hash), used for Push/re-read.
    """

    platform: str
    hash: str | None
    title: str
    fields: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PlatformResumeRef:
    """A pointer to one of the owner's resumes on a platform (for a picker).

    A user can keep several resumes on hh.ru; ``hash`` identifies which one to
    Pull, ``title`` is what they see when choosing.
    """

    hash: str
    title: str


@dataclass(slots=True)
class WriteResult:
    """Outcome of pushing the canonical resume to a platform."""

    ok: bool
    hash: str | None = None
    detail: str | None = None


@runtime_checkable
class ResumePlatform(Protocol):
    """Pluggable resume-platform contract."""

    name: str
    label: str
    capabilities: ResumePlatformCapabilities

    async def list_resumes(self, *, credential: Any) -> list[PlatformResumeRef]: ...

    async def read_resume(
        self, *, credential: Any, resume_hash: str | None = None
    ) -> PlatformResume: ...

    async def write_resume(
        self,
        *,
        credential: Any,
        title: str,
        meta: dict[str, Any],
        resume_hash: str | None = None,
    ) -> WriteResult: ...
