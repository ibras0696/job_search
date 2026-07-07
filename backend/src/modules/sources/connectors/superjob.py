"""SuperJob connector - official API v2.

API key (Secret Key) required. GET /2.0/vacancies/ for search.
No public apply endpoint — only read. Rate limit: 5 req/min on free tier.
Docs: https://api.superjob.ru/info/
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

_API_BASE = "https://api.superjob.ru/2.0"
_VACANCIES_PATH = "/vacancies/"
_TIMEOUT = 15.0
_DEFAULT_COUNT = 20

# place_of_work=2 means remote in SuperJob taxonomy
_REMOTE_PLACE = 2


class SuperJobConnector:
    """SuperJob API v2 adapter."""

    name = "superjob"
    capabilities = SourceCapabilities(
        can_read=True,
        can_apply=False,
        requires_oauth=False,
        rate_limit_per_min=5,
    )
    onboarding = SourceOnboarding(
        auth_type="api_key",
        setup_url="https://api.superjob.ru/",
        docs_url="https://api.superjob.ru/info/",
        required_fields=["api_key"],
        instructions=(
            "Нужен Secret Key приложения SuperJob API.\n"
            "1. Зарегистрируйтесь на api.superjob.ru\n"
            "2. Создайте новое приложение в личном кабинете\n"
            "3. Скопируйте значение поля «Secret key» из карточки приложения"
        ),
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        params = _build_params(query)
        data = await _get(_VACANCIES_PATH, params=params, api_key=_key(credential))
        return [_to_vacancy(v) for v in data.get("objects", []) if isinstance(v, dict)]

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        return ApplyResult(ok=False, error="SuperJob не предоставляет публичный API для откликов.")

    async def healthcheck(self, *, api_key: str) -> tuple[bool, str]:
        try:
            data = await _get(_VACANCIES_PATH, params={"count": 1, "keyword": "python"}, api_key=api_key)
            if isinstance(data.get("objects"), list):
                return True, "SuperJob Secret Key принят."
            return False, "Неожиданный ответ от SuperJob."
        except BadRequestError as exc:
            return False, str(exc)
        except Exception as exc:
            return False, f"Ошибка соединения: {exc}"


# ── helpers ───────────────────────────────────────────────────────────────────

def _key(credential: Any) -> str:
    return str(getattr(credential, "api_key", "") or "")


def _build_params(query: SearchQuery) -> dict[str, Any]:
    terms = [p for p in (query.role, *(query.stack or [])) if p]
    params: dict[str, Any] = {"count": _DEFAULT_COUNT, "page": 0}
    if terms:
        params["keyword"] = " ".join(terms[:4])
    if query.salary_from is not None:
        params["payment_from"] = query.salary_from
        params["no_agreement"] = 1
    if query.is_remote:
        params["place_of_work"] = _REMOTE_PLACE
    if query.location:
        params["town"] = query.location
    return params


def _to_vacancy(item: dict[str, Any]) -> VacancyDTO:
    # SuperJob API: payment_from / payment_to + currency object
    sal_from = item.get("payment_from") or None
    sal_to = item.get("payment_to") or None
    currency_obj = item.get("currency") or {}
    currency = (
        currency_obj.get("id") if isinstance(currency_obj, dict)
        else str(currency_obj) if currency_obj
        else None
    )
    return VacancyDTO(
        source="superjob",
        external_id=str(item.get("id", "")),
        title=str(item.get("profession", "")),
        company=item.get("firm_name") or None,
        url=item.get("link") or None,
        salary_from=int(sal_from) if sal_from else None,
        salary_to=int(sal_to) if sal_to else None,
        currency=currency or ("RUB" if (sal_from or sal_to) else None),
        raw=item,
    )


async def _get(path: str, *, params: dict[str, Any], api_key: str) -> dict[str, Any]:
    headers = {"X-Api-App-Id": api_key, "User-Agent": "JobPilot/1.0"}
    async with httpx.AsyncClient(base_url=_API_BASE, timeout=_TIMEOUT) as client:
        resp = await client.get(path, params=params, headers=headers)
    if resp.status_code == 403:
        raise BadRequestError("Неверный SuperJob Secret Key — доступ запрещён.", code="sj_auth_error")
    if resp.status_code >= 400:
        raise BadRequestError(
            f"SuperJob вернул {resp.status_code}: {resp.text[:200]}",
            code="source_request_failed",
        )
    return resp.json()
