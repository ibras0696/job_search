"""hh.ru connector via the cookie-session web client - no OAuth app needed.

Both ``search`` and ``apply`` go through ``HhWebClient``, the reverse-engineered
cookie-authenticated endpoints (docs/research/hh_web_api.md §3.1, §3.2) - this
is the point of this connector: it lets an owner search and auto-apply with
just a pasted curl (cookies), without an hh.ru-reviewed OAuth application.

Search does NOT use the anonymous public ``api.hh.ru`` API. That was tried
first and found to fail independently of the cookie session (hh.ru's anti-bot
treats anonymous API traffic differently from a real logged-in session - a
plain IP-reputation ban does not explain why the same account's cookie-backed
chat/apply calls succeed while anonymous ``api.hh.ru`` calls do not). Instead
``search`` fetches the same server-rendered results page a logged-in browser
would (``hh.ru/search/vacancy``) and parses the vacancy list out of its
embedded JSON state (``hh_web/domain/search_parser.py``).

A vacancy that comes back from hh.ru requiring extra screening questions
("тест") is reported as a normal failed apply (``requires_test``) rather than
guessed at - the question/test format was not confirmed live (see the doc's
warning), so answering it automatically would risk sending garbage to a real
employer.
"""

from __future__ import annotations

import asyncio
import json
import random
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.hh_web.client import HhWebClient
from src.modules.hh_web.domain.negotiations import parse_negotiation_states
from src.modules.hh_web.domain.search_parser import extract_vacancies
from src.modules.hh_web.domain.vacancy_detail_parser import extract_vacancy_description
from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

_ITEMS_ON_PAGE = 20
# Hard cap on pages walked per search, so a wide request can never hammer hh.ru.
# 10 pages x 20 = up to 200 fresh vacancies per scan (the autopilot then processes
# them in batches), since after dedup most of a small pool is already-applied.
_MAX_PAGES = 10
# Hard cap on negotiation pages read for the applied-dedup (20 chats/page).
_MAX_CHAT_PAGES = 15
# Anti-ban pause between page fetches (seconds).
_PAGE_PACING = (0.3, 0.9)


class HhWebSourceConnector:
    """hh.ru adapter for the reverse-engineered cookie-session web flow."""

    name = "hh_web"
    capabilities = SourceCapabilities(
        can_read=True, can_apply=True, requires_oauth=False, rate_limit_per_min=20
    )
    onboarding = SourceOnboarding(
        auth_type="cookie_session",
        setup_url=None,
        docs_url=None,
        required_fields=["cookies_json", "hh_resume_id"],
        instructions=(
            "Вставьте curl-команду с cookie авторизованной сессии hh.ru "
            "(devtools -> Network -> любой запрос -> Copy as cURL) и укажите "
            "ID своего резюме на странице «hh.ru (веб-сессия)». Не требует "
            "одобрения OAuth-приложения на dev.hh.ru."
        ),
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        """Search via the cookie-session results page, sorted newest-first.

        Walks as many pages as needed to reach ``query.limit`` (capped at
        ``_MAX_PAGES``), so a scan sees a wide, fresh pool instead of the same
        first page every time (which, after applying, is all duplicates). Pages
        are paced to stay gentle on hh.ru's anti-bot.
        """
        client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        base_params = _build_search_params(query)
        wanted = max(query.limit, _ITEMS_ON_PAGE)
        pages = min(-(-wanted // _ITEMS_ON_PAGE), _MAX_PAGES)  # ceil division

        items: list[dict[str, Any]] = []
        for page in range(pages):
            if page > 0:
                await asyncio.sleep(random.uniform(*_PAGE_PACING))
            html = await client.search_vacancies({**base_params, "page": page})
            raw_items = extract_vacancies(html)
            items.extend(item for item in raw_items if isinstance(item, dict))
            if len(raw_items) < _ITEMS_ON_PAGE:
                break  # last page reached
        return [_to_vacancy(item) for item in items]

    async def fetch_applied_vacancy_ids(self, *, credential: Any) -> set[str]:
        """Vacancy ids the owner already has an hh negotiation on (applied / rejected).

        Reads the hh chat list - the source of truth for what the user really
        applied to on hh, INCLUDING applications made outside JobPilot and ones the
        employer rejected. Walks ALL pages (not just the recent 20) so the autopilot
        never re-screens or re-applies to a vacancy with an existing response - which
        otherwise wastes AI tokens and hits hh's "alreadyApplied". Best-effort.
        """
        client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        ids: set[str] = set()
        try:
            for page in range(_MAX_CHAT_PAGES):
                if page > 0:
                    await asyncio.sleep(random.uniform(*_PAGE_PACING))
                payload = await client.list_chats(page=page)
                ids.update(state.vacancy_id for state in parse_negotiation_states(payload))
                if not (payload.get("chats") or {}).get("hasNextPage"):
                    break
        except BadRequestError:
            pass  # partial set is still useful; degrade gracefully
        return ids

    async def fetch_description(self, vacancy_id: str, *, credential: Any) -> str | None:
        """Full vacancy description (requirements/stack) for the AI screener.

        The search list carries no description, so the screener would otherwise
        judge on the title alone and reject genuine matches. Best-effort: on any
        error return ``None`` and let the caller keep the thin description.
        """
        try:
            client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
            html = await client.get_vacancy_detail(vacancy_id)
            return extract_vacancy_description(html) or None
        except BadRequestError:
            return None

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        """Submit an application through the hh.ru web (cookie) endpoint."""
        resume_hash = _resume_hash(credential)
        if not resume_hash:
            raise BadRequestError(
                "Add hh_resume_id (from hh.ru/resume/<id>) before applying via hh_web.",
                code="hh_web_resume_id_missing",
            )
        client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        result = await client.apply(vacancy_id, resume_hash, cover)
        if result.ok:
            return ApplyResult(ok=True)
        if result.detail == "already_applied":
            return ApplyResult(ok=False, error="already_applied")
        if result.detail == "anti_bot":
            return ApplyResult(ok=False, error="anti_bot")
        if result.needs_additional_info:
            return ApplyResult(ok=False, error="requires_test")
        return ApplyResult(ok=False, error="apply_rejected")

    async def healthcheck(self, *, api_key: str) -> tuple[bool, str]:
        """Confirm the cookie session still works via a cheap chat-list call.

        ``api_key`` here is the credential's ``cookies_json`` string (the
        generic test plumbing passes whatever ``credentials/service.py``
        resolves as "the secret" for this auth_type - see its ``test()``).
        """
        if not api_key:
            return False, "Сессия не подключена - вставьте curl-команду."
        try:
            cookies = json.loads(api_key)
        except ValueError:
            return False, "Cookies повреждены - переподключите сессию."
        client = HhWebClient(cookies=cookies)
        try:
            await client.list_chats()
        except BadRequestError as exc:
            return False, str(exc)
        return True, "Сессия hh.ru действительна."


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


def _resume_hash(credential: Any) -> str:
    meta = getattr(credential, "meta", {}) or {}
    return str(meta.get("hh_resume_id") or "").strip()


def _build_search_params(query: SearchQuery) -> dict[str, Any]:
    """Map the normalised query onto hh.ru/search/vacancy's query params.

    Same field names as the public API for the ones the research doc
    confirmed (``text``, ``experience``, ``schedule``, ``order_by``) - salary
    and area are the API's field names too (docs/research/hh_web_api.md §3.1
    notes they were not click-verified for the web page, but hh.ru's search
    backend is shared between both surfaces). ``items_on_page`` is the web
    page's own param - the API's ``per_page`` is silently ignored here.
    """
    # Keep the search text SHORT: hh treats the query as AND-ish, so dumping the
    # whole stack (role + 10 tech words) collapses the result set to almost nothing
    # (measured: full stack -> ~20 vacancies, role + 2 -> ~200). Precise stack /
    # keyword matching happens in the pipeline's filters, NOT in the query - here we
    # just want a WIDE fresh pool. So use the role plus at most 2 stack terms.
    text_parts = [p for p in (query.role, *list(query.stack)[:2]) if p]
    # Sort newest-first so each scan surfaces freshly-published vacancies rather
    # than the same relevance-ranked first page (which becomes all duplicates
    # once the owner has applied to it).
    params: dict[str, Any] = {"items_on_page": _ITEMS_ON_PAGE, "order_by": "publication_time"}
    if text_parts:
        params["text"] = " ".join(text_parts)
    if query.salary_from is not None:
        params["salary"] = query.salary_from
        params["only_with_salary"] = "true"
    if query.location:
        params["area"] = query.location
    if query.experience:
        params["experience"] = query.experience
    if query.is_remote:
        params["schedule"] = "remote"
    return params


def _to_vacancy(item: dict[str, Any]) -> VacancyDTO:
    company = item.get("company") or {}
    compensation = item.get("compensation") or {}
    vacancy_id = item.get("vacancyId")
    return VacancyDTO(
        source="hh_web",
        external_id=str(vacancy_id or ""),
        title=str(item.get("name", "")),
        company=company.get("visibleName") or company.get("name"),
        url=f"https://hh.ru/vacancy/{vacancy_id}" if vacancy_id else None,
        salary_from=compensation.get("from"),
        salary_to=compensation.get("to"),
        currency=compensation.get("currencyCode"),
        raw=item,
    )
