"""hh.ru connector - core source (TZ §8.2).

OAuth2; `search` maps a normalised `SearchQuery` to GET /vacancies and returns
normalised `VacancyDTO` items. The real HTTP call to hh.ru lives ONLY here and is
mocked at this boundary in tests (CONVENTIONS §4, §5). One adapter = one file.
"""

from __future__ import annotations

from typing import Any

import httpx

from src.common.exceptions import BadRequestError
from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceConnector,
    SourceOnboarding,
    VacancyDTO,
)

_API_BASE_URL = "https://api.hh.ru"
_SEARCH_PATH = "/vacancies"
_NEGOTIATIONS_PATH = "/negotiations"
_DEFAULT_PER_PAGE = 20
_TIMEOUT_SECONDS = 15.0


class HHConnector(SourceConnector):
    """hh.ru adapter implementing the ``SourceConnector`` protocol."""

    name = "hh"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=True, requires_oauth=True, rate_limit_per_min=30
    )
    onboarding = SourceOnboarding(
        auth_type="token",
        setup_url="https://dev.hh.ru/admin",
        docs_url="https://github.com/hhru/api/blob/master/docs/authorization.md",
        required_fields=["api_key"],
        instructions=(
            "Создайте приложение на dev.hh.ru, получите access token и вставьте его сюда. "
            "Токен хранится зашифрованным и используется для поиска и откликов."
        ),
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        """Run a vacancy search against hh.ru and normalise the result."""
        params = _build_search_params(query)
        payload = await self._get(_SEARCH_PATH, params=params, credential=credential)
        items = payload.get("items", [])
        return [_to_vacancy(item) for item in items if isinstance(item, dict)]

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        """Send a negotiation (application) to hh.ru for ``vacancy_id``."""
        body: dict[str, Any] = {"vacancy_id": vacancy_id}
        if cover:
            body["message"] = cover
        payload = await self._post(_NEGOTIATIONS_PATH, json=body, credential=credential)
        return ApplyResult(ok=True, external_ref=str(payload.get("id") or vacancy_id))

    async def _get(
        self, path: str, *, params: dict[str, Any], credential: Any
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=_API_BASE_URL, timeout=_TIMEOUT_SECONDS
        ) as http:
            response = await http.get(path, params=params, headers=_auth_headers(credential))
        return _parse_json(response)

    async def _post(self, path: str, *, json: dict[str, Any], credential: Any) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=_API_BASE_URL, timeout=_TIMEOUT_SECONDS
        ) as http:
            response = await http.post(path, json=json, headers=_auth_headers(credential))
        return _parse_json(response)


def _auth_headers(credential: Any) -> dict[str, str]:
    """Bearer header from the resolved access token (anonymous search if absent)."""
    headers = {"User-Agent": "JobPilot/1.0"}
    token = getattr(credential, "api_key", None)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _build_search_params(query: SearchQuery) -> dict[str, Any]:
    """Map the normalised query onto hh.ru search params (TZ §8.2)."""
    text_parts = [p for p in (query.role, *query.stack) if p]
    params: dict[str, Any] = {"per_page": _DEFAULT_PER_PAGE}
    if text_parts:
        params["text"] = " ".join(text_parts)
    if query.salary_from is not None:
        params["salary"] = query.salary_from
        params["only_with_salary"] = "true"
    if query.location:
        params["area"] = query.location
    if query.is_remote:
        params["schedule"] = "remote"
    return params


def _to_vacancy(item: dict[str, Any]) -> VacancyDTO:
    """Normalise one hh.ru vacancy item into a ``VacancyDTO``."""
    employer = item.get("employer") or {}
    return VacancyDTO(
        source="hh",
        external_id=str(item.get("id", "")),
        title=str(item.get("name", "")),
        company=employer.get("name"),
        url=item.get("alternate_url") or item.get("url"),
        raw=item,
    )


def _parse_json(response: httpx.Response) -> dict[str, Any]:
    """Raise a typed error on a non-2xx hh.ru response, else return the JSON body."""
    if response.status_code >= 400:
        raise BadRequestError(
            f"hh.ru request failed with status {response.status_code}.",
            code="source_request_failed",
        )
    return response.json()
