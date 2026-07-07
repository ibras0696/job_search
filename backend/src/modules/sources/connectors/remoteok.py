"""Remote OK public job connector.

Remote OK exposes public listings without a user token. We use it as a read-only
source: autopilot preview/draft can search it, while send/apply is deliberately
disabled by capabilities.
"""

from __future__ import annotations

from typing import Any

import httpx

from src.common.exceptions import BadRequestError
from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

_API_URL = "https://remoteok.com/api"
_TIMEOUT = 20.0


class RemoteOKConnector:
    """Read-only Remote OK adapter."""

    name = "remoteok"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=False, requires_oauth=False, rate_limit_per_min=20
    )
    onboarding = SourceOnboarding(
        auth_type="none",
        setup_url="https://remoteok.com",
        docs_url="https://remoteok.com/api",
        required_fields=[],
        instructions="Публичный поиск вакансий Remote OK, токен не нужен. Отклик отправляется вручную по ссылке.",
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        _ = credential
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
                response = await http.get(_API_URL, headers={"User-Agent": "JobPilot/0.1"})
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"remoteok request failed: {exc}", code="source_request_failed"
            ) from exc
        if response.status_code >= 400:
            raise BadRequestError(
                f"remoteok request failed with status {response.status_code}.",
                code="source_request_failed",
            )
        data = response.json()
        if not isinstance(data, list):
            return []
        terms = _terms(query)
        rows = []
        for item in data:
            if not isinstance(item, dict) or "id" not in item:
                continue
            vacancy = _map(item)
            if _matches(vacancy, terms, query):
                rows.append(vacancy)
        return rows

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        _ = (vacancy_id, cover, credential)
        return ApplyResult(ok=False, error="remoteok_apply_not_supported")


def _terms(query: SearchQuery) -> list[str]:
    terms = []
    if query.role:
        terms.extend(query.role.lower().split())
    terms.extend(term.lower() for term in query.stack)
    return [term for term in terms if len(term) >= 2]


def _matches(vacancy: VacancyDTO, terms: list[str], query: SearchQuery) -> bool:
    text = " ".join(
        str(part).lower()
        for part in (
            vacancy.title,
            vacancy.company,
            " ".join(vacancy.raw.get("tags") or []),
            vacancy.raw.get("description") or "",
        )
    )
    if terms and not any(term in text for term in terms):
        return False
    if query.salary_from:
        salary = vacancy.raw.get("salary_min") or 0
        try:
            if int(salary) < query.salary_from:
                return False
        except (TypeError, ValueError):
            pass
    return True


def _map(item: dict[str, Any]) -> VacancyDTO:
    title = str(item.get("position") or item.get("title") or "Remote job")
    external_id = str(item.get("id"))
    return VacancyDTO(
        source="remoteok",
        external_id=external_id,
        title=title,
        company=item.get("company"),
        url=item.get("url") or f"https://remoteok.com/remote-jobs/{external_id}",
        raw=item,
    )
