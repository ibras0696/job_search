"""SuperJob connector via the cookie-session web client - job-seeker perspective.

Rewritten from the old employer-facing ``api.superjob.ru`` Secret-Key API to a
cookie-session PARSING connector, mirroring ``hh_web``: an applicant connects by
pasting a logged-in superjob.ru browser session (cookies) and searches the same
private endpoints the site's own frontend calls. This is the point - a regular
job-seeker has no employer API key, and the official API only exposes the
employer view.

Data model (verified live, see ``docs/research/superjob_web_api.md``): the
internal ``jsapi3`` search returns title/city/company only - salary, publish date
and the canonical link are recovered on demand from the vacancy page's ``og:``
meta tags (``sj_web/domain/vacancy_meta_parser.py``). The full requirements body
lives in an obfuscated React DOM and is intentionally NOT scraped; the screener
falls back to title + the meta summary, which is thin but honest.

``apply`` is real (reverse-engineered live and validated end-to-end): it POSTs a
``cvApplication`` linking the owner's resume to the vacancy, then delivers the
cover letter into the employer chat that applying opens (``chatMessage``).
Requires the owner's SuperJob resume id (``sj_resume_id`` in credential meta) -
SuperJob rejects a response without a resume. Dedup is available via
``fetch_applied_vacancy_ids`` (the owner's ``vacancyResponse`` list).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import random
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.sj_web.client import SjWebClient
from src.modules.sj_web.domain.search_parser import SjSearchResult, parse_search
from src.modules.sj_web.domain.vacancy_meta_parser import parse_vacancy_meta
from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

_PAGE_SIZE = 20
# Hard cap on pages walked per search, so a wide request can never hammer SuperJob.
_MAX_PAGES = 10
# Anti-ban pause between page fetches (seconds).
_PAGE_PACING = (0.3, 0.9)
# The id-only page url redirects to the canonical slug, so it is a valid link and
# lets the pipeline enrich a vacancy from just its id (no slug needed at search).
_VACANCY_URL = "https://www.superjob.ru/vakansii/x-{vacancy_id}.html"


class SuperJobConnector:
    """SuperJob adapter for the reverse-engineered cookie-session web flow."""

    name = "superjob"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=True, requires_oauth=False, rate_limit_per_min=20
    )
    onboarding = SourceOnboarding(
        auth_type="cookie_session",
        setup_url=None,
        docs_url=None,
        required_fields=["cookies_json", "sj_resume_id"],
        instructions=(
            "Вставьте curl-команду с cookie авторизованной сессии superjob.ru "
            "(devtools → Network → любой запрос к superjob.ru → Copy as cURL) и "
            "укажите id своего резюме на SuperJob. Парсинг и отклик идут от лица "
            "соискателя — API-ключ работодателя не нужен."
        ),
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        """Search via the cookie-session jsapi3 endpoint, paginating to ``limit``.

        Keeps the keyword string SHORT (role + at most 2 stack terms): SuperJob,
        like hh, treats extra terms as narrowing, so dumping the whole stack
        collapses the pool. Precise matching happens in the pipeline's filters,
        not the query - here we just want a wide fresh pool.
        """
        client = SjWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        keywords = _keywords(query)
        filters = _filters(query)
        wanted = max(query.limit, _PAGE_SIZE)
        pages = min(-(-wanted // _PAGE_SIZE), _MAX_PAGES)  # ceil division

        rows: list[SjSearchResult] = []
        for page in range(pages):
            if page > 0:
                await asyncio.sleep(random.uniform(*_PAGE_PACING))
            payload = await client.search_vacancies(
                keywords, limit=_PAGE_SIZE, offset=page * _PAGE_SIZE, filters=filters
            )
            page_rows = parse_search(payload)
            rows.extend(page_rows)
            if len(page_rows) < _PAGE_SIZE:
                break  # last page reached
        return [_to_vacancy(row) for row in rows]

    async def fetch_applied_vacancy_ids(self, *, credential: Any) -> set[str]:
        """Vacancy ids the owner already applied to on SuperJob (for dedup).

        Walks the owner's ``vacancyResponse`` list (ids ``<resumeId>_<vacancyId>``)
        so the autopilot never re-applies or re-screens an already-answered
        vacancy. Best-effort: a partial set on error is still useful.
        """
        client = SjWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        ids: set[str] = set()
        try:
            for page in range(_MAX_PAGES):
                if page > 0:
                    await asyncio.sleep(random.uniform(*_PAGE_PACING))
                payload = await client.list_responses(limit=_PAGE_SIZE, offset=page * _PAGE_SIZE)
                rows = payload.get("data") or []
                for row in rows:
                    ext = str((row or {}).get("id") or "")
                    if "_" in ext:
                        ids.add(ext.split("_", 1)[1])  # drop the resume-id prefix
                if len(rows) < _PAGE_SIZE:
                    break
        except BadRequestError:
            pass  # partial set still helps
        return ids

    async def fetch_description(self, vacancy_id: str, *, credential: Any) -> str | None:
        """Best-effort vacancy summary for the screener (salary + meta summary).

        The search row carries no description; the vacancy page's meta gives a
        short summary line (title/company/salary). Thin compared with hh's full
        body, but better than the title alone. Best-effort: on any error return
        ``None`` and let the caller keep the thin row.
        """
        try:
            client = SjWebClient(
                cookies=_cookies(credential), user_agent=_user_agent(credential)
            )
            html = await client.get_vacancy_page(vacancy_id)
            return parse_vacancy_meta(html).description or None
        except BadRequestError:
            return None

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        """Submit a real application via ``POST /jsapi3/0.1/cvApplication/``.

        Needs the owner's SuperJob resume id (``sj_resume_id`` in credential meta):
        SuperJob rejects a response without a resume. Applying opens an employer
        chat; the cover letter is delivered there afterwards (``send_message``).
        """
        resume_id = _resume_id(credential)
        if not resume_id:
            raise BadRequestError(
                "Add sj_resume_id (from your SuperJob resume) before applying.",
                code="sj_web_resume_id_missing",
            )
        client = SjWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        result = await client.create_application(vacancy_id, resume_id)
        if result.ok:
            if cover and result.chat_id:
                # Best-effort: deliver the cover letter into the freshly-opened chat.
                with contextlib.suppress(BadRequestError):
                    await client.send_chat_message(result.chat_id, cover)
            return ApplyResult(ok=True, external_ref=result.response_id or result.chat_id)
        if result.already_applied:
            return ApplyResult(ok=False, error="already_applied")
        return ApplyResult(ok=False, error=result.detail or "apply_rejected")

    async def healthcheck(self, *, api_key: str) -> tuple[bool, str]:
        """Confirm the cookie session works via a cheap 1-item search.

        ``api_key`` here is the credential's ``cookies_json`` string (the generic
        test plumbing passes whatever ``credentials/service.py`` resolves as the
        secret for this auth_type).
        """
        if not api_key:
            return False, "Сессия не подключена — вставьте curl-команду."
        try:
            cookies = json.loads(api_key)
        except ValueError:
            return False, "Cookies повреждены — переподключите сессию."
        client = SjWebClient(cookies=cookies)
        try:
            await client.search_vacancies("python", limit=1, offset=0)
        except BadRequestError as exc:
            return False, str(exc)
        return True, "Сессия SuperJob действительна."


# ── helpers ───────────────────────────────────────────────────────────────────

def _cookies(credential: Any) -> dict[str, str]:
    payload = getattr(credential, "payload", {}) or {}
    raw = payload.get("cookies_json") or "{}"
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def _user_agent(credential: Any) -> str | None:
    payload = getattr(credential, "payload", {}) or {}
    return payload.get("user_agent")


def _resume_id(credential: Any) -> str:
    meta = getattr(credential, "meta", {}) or {}
    return str(meta.get("sj_resume_id") or "").strip()


def _keywords(query: SearchQuery) -> str:
    terms = [p for p in (query.role, *list(query.stack)[:2]) if p]
    return " ".join(terms) if terms else "python"


def _filters(query: SearchQuery) -> dict[str, Any]:
    """Map the normalised query onto SuperJob's verified ``filters[...]`` names.

    Only names confirmed live are used: ``payment`` (minimum salary) and ``town``
    (numeric city id). Experience / remote have no registered jsapi3 filter, so
    those refinements are left to the pipeline's own matching, not the query.
    """
    filters: dict[str, Any] = {}
    if query.salary_from is not None:
        filters["payment"] = query.salary_from
    # SuperJob's town filter is a numeric id; only forward a numeric location.
    if query.location and str(query.location).isdigit():
        filters["town"] = query.location
    return filters


def _to_vacancy(row: SjSearchResult) -> VacancyDTO:
    return VacancyDTO(
        source="superjob",
        external_id=row.external_id,
        title=row.title,
        company=row.company,
        url=_VACANCY_URL.format(vacancy_id=row.external_id),
        salary_from=None,  # not in the search response; enriched from the page meta
        salary_to=None,
        currency=None,
        raw={
            "id": row.external_id,
            "city": row.city,
            "company": row.company,
            "company_description": row.company_description,
        },
    )
