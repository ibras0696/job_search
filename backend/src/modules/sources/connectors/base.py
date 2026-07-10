"""SourceConnector contract + DTOs (TZ §8.1, CONVENTIONS §4).

Minimal interface every job source implements. The registry carries onboarding
metadata (auth_type, setup_url, docs_url, required_fields) per source (TZ §8.5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(slots=True)
class SourceCapabilities:
    """What a source supports."""

    can_read: bool = True
    can_apply: bool = False
    requires_oauth: bool = False
    rate_limit_per_min: int | None = None


@dataclass(slots=True)
class SourceOnboarding:
    """Connection instructions surfaced to the UI by `GET /sources` (TZ §8.5)."""

    auth_type: str  # oauth2 | api_key | none
    setup_url: str | None = None
    docs_url: str | None = None
    required_fields: list[str] = field(default_factory=list)
    instructions: str = ""


@dataclass(slots=True)
class SearchQuery:
    """Normalised search criteria across sources."""

    role: str | None = None
    stack: list[str] = field(default_factory=list)
    salary_from: int | None = None
    location: str | None = None
    experience: str | None = None
    is_remote: bool | None = None
    # How many vacancies the caller wants; connectors paginate to reach it.
    limit: int = 20


@dataclass(slots=True)
class VacancyDTO:
    """Normalised vacancy returned by a connector."""

    source: str
    external_id: str
    title: str
    company: str | None = None
    url: str | None = None
    salary_from: int | None = None
    salary_to: int | None = None
    currency: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ApplyResult:
    """Outcome of an `apply` call."""

    ok: bool
    external_ref: str | None = None
    error: str | None = None


@runtime_checkable
class SourceConnector(Protocol):
    """Pluggable job-source contract."""

    name: str
    capabilities: SourceCapabilities
    onboarding: SourceOnboarding

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]: ...

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult: ...
