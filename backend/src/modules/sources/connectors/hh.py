"""hh.ru connector — core source (TZ §8.2).

OAuth2, `search` → /vacancies, `apply` → /negotiations. Stub for Sprint 0;
implemented in Sprint 1. One adapter = one file (CONVENTIONS §2).
"""

from __future__ import annotations

from typing import Any

from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceConnector,
    SourceOnboarding,
    VacancyDTO,
)


class HHConnector(SourceConnector):
    """hh.ru adapter. Methods raise until implemented in Sprint 1."""

    name = "hh"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=True, requires_oauth=True, rate_limit_per_min=30
    )
    onboarding = SourceOnboarding(
        auth_type="oauth2",
        setup_url="https://dev.hh.ru/admin",
        docs_url="https://github.com/hhru/api",
        required_fields=["client_id", "client_secret"],
        instructions="Create an app at dev.hh.ru, then authorise via OAuth.",
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        raise NotImplementedError("HHConnector.search — Sprint 1")

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        raise NotImplementedError("HHConnector.apply — Sprint 1")
