"""Habr Career connector - public scraping (no official API).

Uses the internal JSON endpoint career.habr.com/api/frontend/vacancies.
No auth required. Read-only: no apply capability.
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

_BASE = "https://career.habr.com"
_VACANCIES_PATH = "/api/frontend/vacancies"
_TIMEOUT = 15.0
_DEFAULT_LIMIT = 20

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JobPilot/1.0)",
    "Accept": "application/json",
    "Referer": "https://career.habr.com/vacancies",
}


class HabrConnector:
    """Habr Career — public JSON feed, no credentials required."""

    name = "habr"
    capabilities = SourceCapabilities(
        can_read=True,
        can_apply=False,
        requires_oauth=False,
        rate_limit_per_min=10,
    )
    onboarding = SourceOnboarding(
        auth_type="none",
        setup_url=None,
        docs_url="https://career.habr.com/vacancies",
        required_fields=[],
        instructions="Habr Career — открытый источник. Авторизация не требуется.",
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        params = _build_params(query)
        data = await _fetch(_VACANCIES_PATH, params)
        return [_to_vacancy(v) for v in data.get("list", []) if isinstance(v, dict)]

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        return ApplyResult(ok=False, error="Habr Career не поддерживает авто-отклики.")


# ── helpers ───────────────────────────────────────────────────────────────────

def _build_params(query: SearchQuery) -> dict[str, Any]:
    parts = [p for p in (query.role, *(query.stack or [])) if p]
    params: dict[str, Any] = {"page": 1}
    if parts:
        params["q"] = " ".join(parts[:3])
    if query.is_remote:
        params["type"] = "remote"
    if query.salary_from is not None:
        params["salary"] = query.salary_from
    return params


def _to_vacancy(item: dict[str, Any]) -> VacancyDTO:
    company = ""
    raw_company = item.get("company")
    if isinstance(raw_company, dict):
        company = str(raw_company.get("name", ""))

    # Habr Career API: salary_from / salary_to at top level, currency always RUB
    salary_from = item.get("salary_from") or item.get("salaryFrom")
    salary_to = item.get("salary_to") or item.get("salaryTo")
    # Some versions nest under "salary" dict
    if salary_from is None and isinstance(item.get("salary"), dict):
        salary_from = item["salary"].get("from")
        salary_to = item["salary"].get("to")

    vacancy_id = item.get("id", "")
    return VacancyDTO(
        source="habr",
        external_id=str(vacancy_id),
        title=str(item.get("title", "")),
        company=company or None,
        url=f"{_BASE}/vacancies/{vacancy_id}" if vacancy_id else None,
        salary_from=int(salary_from) if salary_from else None,
        salary_to=int(salary_to) if salary_to else None,
        currency="RUB" if (salary_from or salary_to) else None,
        raw=item,
    )


async def _fetch(path: str, params: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=_BASE, timeout=_TIMEOUT) as client:
        resp = await client.get(path, params=params, headers=_HEADERS)
    if resp.status_code >= 400:
        raise BadRequestError(
            f"Habr Career вернул {resp.status_code}.", code="source_request_failed"
        )
    return resp.json()
