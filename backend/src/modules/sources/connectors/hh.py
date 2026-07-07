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
_ME_PATH = "/me"
_DEFAULT_PER_PAGE = 20
_TIMEOUT_SECONDS = 15.0


class HHConnector(SourceConnector):
    """hh.ru adapter implementing the ``SourceConnector`` protocol."""

    name = "hh"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=True, requires_oauth=True, rate_limit_per_min=30
    )
    onboarding = SourceOnboarding(
        auth_type="oauth2",
        setup_url="https://dev.hh.ru/admin",
        docs_url="https://github.com/hhru/api/blob/master/docs/authorization.md",
        required_fields=["api_key", "hh_resume_id"],
        instructions=(
            "Нужен OAuth access_token соискателя (не работодателя) и ID резюме.\n"
            "1. Зарегистрируйте приложение на dev.hh.ru → «Мои приложения»\n"
            "2. Пройдите OAuth-авторизацию: GET /oauth/authorize?client_id=...&response_type=code\n"
            "   затем POST /oauth/token с code + client_secret\n"
            "3. Скопируйте access_token из ответа (действует 14 дней)\n"
            "4. ID резюме — последняя часть URL вашего резюме: hh.ru/resume/{ID}"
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
        resume_id = _resume_id(credential)
        if not resume_id:
            raise BadRequestError(
                "Add hh_resume_id from your hh.ru applicant resume before applying.",
                code="hh_resume_id_missing",
            )
        body: dict[str, Any] = {"vacancy_id": vacancy_id, "resume_id": resume_id}
        if cover:
            body["message"] = cover
        payload = await self._post_form(_NEGOTIATIONS_PATH, data=body, credential=credential)
        return ApplyResult(ok=True, external_ref=str(payload.get("id") or vacancy_id))

    async def healthcheck(self, *, api_key: str) -> tuple[bool, str]:
        """Validate that the token belongs to an hh.ru applicant-compatible account."""
        credential = type("HHHealthCredential", (), {"api_key": api_key})()
        payload = await self._get(_ME_PATH, params={}, credential=credential)
        user_type = str(payload.get("user_type") or payload.get("type") or "").lower()
        if user_type and user_type not in {"applicant", "соискатель"}:
            return False, "HH token is not an applicant token."
        return True, "HH token accepted."

    async def _get(
        self, path: str, *, params: dict[str, Any], credential: Any
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=_API_BASE_URL, timeout=_TIMEOUT_SECONDS
        ) as http:
            response = await http.get(path, params=params, headers=_auth_headers(credential))
        return _parse_json(response)

    async def _post_form(self, path: str, *, data: dict[str, Any], credential: Any) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=_API_BASE_URL, timeout=_TIMEOUT_SECONDS
        ) as http:
            response = await http.post(path, data=data, headers=_auth_headers(credential))
        return _parse_json(response)


def _auth_headers(credential: Any) -> dict[str, str]:
    """Bearer header from the resolved access token (anonymous search if absent)."""
    headers = {"User-Agent": "JobPilot/1.0"}
    token = getattr(credential, "api_key", None)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _resume_id(credential: Any) -> str:
    """Read the hh resume id from encrypted payload or public meta."""
    payload = getattr(credential, "payload", {}) or {}
    meta = getattr(credential, "meta", {}) or {}
    return str(
        payload.get("hh_resume_id")
        or payload.get("resume_id")
        or meta.get("hh_resume_id")
        or meta.get("resume_id")
        or ""
    ).strip()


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
    salary = item.get("salary") or {}
    return VacancyDTO(
        source="hh",
        external_id=str(item.get("id", "")),
        title=str(item.get("name", "")),
        company=employer.get("name"),
        url=item.get("alternate_url") or item.get("url"),
        salary_from=salary.get("from"),
        salary_to=salary.get("to"),
        currency=salary.get("currency"),
        raw=item,
    )


def _parse_json(response: httpx.Response) -> dict[str, Any]:
    """Raise a typed error on a non-2xx hh.ru response, else return the JSON body."""
    if response.status_code >= 400:
        detail = _error_detail(response)
        raise BadRequestError(
            f"hh.ru request failed with status {response.status_code}: {detail}",
            code="source_request_failed",
        )
    if response.headers.get("Location"):
        return {"id": response.headers["Location"].rstrip("/").split("/")[-1]}
    if not response.content:
        return {}
    try:
        return response.json()
    except ValueError:
        return {"id": response.text.strip()}


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:240] or "empty response"
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        first = errors[0]
        if isinstance(first, dict):
            return str(first.get("value") or first.get("type") or first)
    return str(payload.get("description") or payload.get("message") or payload)[:240]
