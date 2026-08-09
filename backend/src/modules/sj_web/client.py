"""SuperJob "web" client - reverse-engineered, cookie-authenticated endpoints.

Not the official ``api.superjob.ru`` (see ``sources/connectors`` history for that
employer-facing key API). This talks to the same private endpoints the
superjob.ru frontend itself calls, captured in
``docs/research/superjob_web_api.md``. One adapter = one file (CONVENTIONS §4);
the real HTTP call lives only here and is mocked at this boundary in tests.

Two surfaces are used together, because SuperJob's internal API is deliberately
thin:

* **Search** - ``GET /jsapi3/0.1/vacancy/`` (a JSON:API endpoint). It returns
  vacancy ids plus ``profession`` (title), ``town`` (city) and ``company``
  (name) as *included* related resources. It carries NO salary, description or
  canonical link (verified live) - those simply are not in this response.
* **Detail** - the server-rendered vacancy page. Its ``og:``/``meta`` tags carry
  the salary, publish date and canonical url in a clean, stable form
  (``sj_web/domain/vacancy_meta_parser.py``). The page can be fetched by id
  alone: ``/vakansii/x-<id>.html`` 301-redirects to the canonical slug.

Uses ``curl_cffi`` (not plain httpx) for the same reason as ``hh_web``: a bare
client's TLS fingerprint is flagged by anti-bot systems; ``curl_cffi``
impersonates a real browser handshake. Fragile by nature - callers should treat
failures as expected and degrade gracefully.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from curl_cffi.requests import AsyncSession

from src.common.exceptions import BadRequestError

_SJ_BASE_URL = "https://www.superjob.ru"
_SEARCH_PATH = "/jsapi3/0.1/vacancy/"
# Apply endpoint (reverse-engineered live, docs/research/superjob_web_api.md §3).
# A JSON:API "cvApplication" mutation that wraps a "vacancyResponse" linking the
# owner's resume to the vacancy; auth is by cookie (no CSRF token needed).
_APPLY_PATH = "/jsapi3/0.1/cvApplication/"
_APPLY_INCLUDE = "vacancyResponse,vacancyResponse.chat,vacancyResponse.resume"
# Sending a message into an employer chat (reverse-engineered live).
_MESSAGE_PATH = "/jsapi3/0.1/chatMessage/"
# The owner's own applications - ids are "<resumeId>_<vacancyId>" (for dedup).
_RESPONSES_PATH = "/jsapi3/0.1/vacancyResponse/"
# One jsapi3 resource per own resume (attributes carry ``position`` = its title).
_RESUME_PATH = "/jsapi3/0.1/resume/{resume_id}/"
# The applicant's own-resumes cabinet - the resume ids are server-rendered here.
_RESUME_CABINET_PATH = "/user/resume/"
# Skill catalog: resume skills are catalog entries (professionalSkill by id), not
# free text - resolve a skill name to its catalog id before writing it.
_SKILL_SEARCH_PATH = "/jsapi3/0.1/professionalSkill/"
# Institute (university) catalog - education institute is a catalog reference too.
_INSTITUTE_SEARCH_PATH = "/jsapi3/0.1/institute/"
# Employer chats (the messenger). List + per-chat message thread.
_CHAT_LIST_PATH = "/jsapi3/0.1/chat/"
_CHAT_MESSAGES_PATH = "/jsapi3/0.1/chatMessage/"
_CHAT_LIST_INCLUDE = "company,lastMessage,unreadMessageCounter,status"
_CHAT_MESSAGES_INCLUDE = (
    "simpleMessage,rejectMessage,inviteMessage,companyResponseMessage,"
    "vacancyResponseMessage,newLetterMessage,hr,messageType"
)
# Any slug works - SuperJob redirects to the canonical one, so the id is enough.
_VACANCY_PAGE_PATH = "/vakansii/x-{vacancy_id}.html"
_TIMEOUT_SECONDS = 25.0
_IMPERSONATE = "safari"
_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Safari/605.1.15"
)
# The internal JSON:API returns bare resources unless related data is requested.
# These three are the only relationships that resolve (verified live) - they give
# title / city / company; everything else 400s with "Связь не найдена".
_INCLUDE = "profession,town,company"


class SjWebClient:
    """Thin async wrapper around the cookie-authenticated superjob.ru endpoints."""

    def __init__(self, cookies: dict[str, str], user_agent: str | None = None) -> None:
        self._cookies = cookies
        self._user_agent = user_agent or _DEFAULT_USER_AGENT

    def _session(self) -> AsyncSession:
        return AsyncSession(
            base_url=_SJ_BASE_URL,
            cookies=self._cookies,
            timeout=_TIMEOUT_SECONDS,
            impersonate=_IMPERSONATE,
        )

    def _json_headers(self) -> dict[str, str]:
        # Headers the SuperJob SPA sends on its jsapi3 XHRs; without the
        # x-frontend-project / x-subdomain pair the API answers 400.
        return {
            "Accept": "application/json",
            "Accept-Language": "ru",
            "User-Agent": self._user_agent,
            "Referer": f"{_SJ_BASE_URL}/vacancy/search/",
            "x-frontend-project": "desktop",
            "x-subdomain": "www",
            "X-Requested-With": "XMLHttpRequest",
        }

    async def create_application(self, vacancy_id: str, resume_id: str) -> dict[str, Any]:
        """Apply to a vacancy: ``POST /jsapi3/0.1/cvApplication/``.

        Reconstructs the JSON:API compound body captured live: a ``cvApplication``
        referencing a ``vacancyResponse`` that links the resume + vacancy +
        ``cvApplicationType`` (responseType ``default``). All ids except the
        resume/vacancy are client-generated uuids. Cookie auth only.
        """
        vr_id, ct_id, app_id = (str(uuid.uuid4()) for _ in range(3))
        body = {
            "data": {
                "id": app_id,
                "type": "cvApplication",
                "attributes": {},
                "relationships": {
                    "vacancyResponse": {"data": {"id": vr_id, "type": "vacancyResponse"}}
                },
            },
            "included": [
                {
                    "id": vr_id,
                    "type": "vacancyResponse",
                    "attributes": {"noWorkExperience": False},
                    "relationships": {
                        "resume": {"data": {"id": str(resume_id), "type": "resume"}},
                        "vacancy": {"data": {"id": str(vacancy_id), "type": "vacancy"}},
                        "cvApplicationType": {
                            "data": {"id": ct_id, "type": "cvApplicationType"}
                        },
                    },
                },
                {"id": str(vacancy_id), "type": "vacancy", "attributes": {}},
                {"id": str(resume_id), "type": "resume", "attributes": {}},
                {
                    "id": ct_id,
                    "type": "cvApplicationType",
                    "attributes": {},
                    "relationships": {
                        "responseType": {
                            "data": {"id": "default", "type": "cvApplicationTypeDictionary"}
                        }
                    },
                },
                {"id": "default", "type": "cvApplicationTypeDictionary", "attributes": {}},
            ],
        }
        headers = {**self._json_headers(), "Content-Type": "application/json"}
        async with self._session() as http:
            response = await http.post(
                _APPLY_PATH, params={"include": _APPLY_INCLUDE}, json=body, headers=headers
            )
        return _parse_apply_response(response)

    async def send_chat_message(self, chat_id: str, text: str) -> dict[str, Any]:
        """Send a message into an employer chat: ``POST /jsapi3/0.1/chatMessage/``.

        Used to deliver the cover letter after applying (applying opens the chat).
        JSON:API body captured live: a ``chatMessage`` linking the chat to a
        ``simpleChatMessage`` that carries the text; client-generated uuids and a
        client timestamp. Cookie auth only.
        """
        msg_id, simple_id = str(uuid.uuid4()), str(uuid.uuid4())
        body = {
            "data": {
                "id": msg_id,
                "type": "chatMessage",
                "attributes": {
                    "createdOnClientAt": datetime.now(UTC).isoformat(timespec="seconds")
                },
                "relationships": {
                    "chat": {"data": {"id": str(chat_id), "type": "chat"}},
                    "simpleMessage": {
                        "data": {"id": simple_id, "type": "simpleChatMessage"}
                    },
                },
            },
            "included": [
                {"id": str(chat_id), "type": "chat", "attributes": {}},
                {
                    "id": simple_id,
                    "type": "simpleChatMessage",
                    "attributes": {"message": text},
                },
            ],
        }
        headers = {**self._json_headers(), "Content-Type": "application/json"}
        async with self._session() as http:
            response = await http.post(_MESSAGE_PATH, json=body, headers=headers)
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob message send failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    def _html_headers(self) -> dict[str, str]:
        return {
            "Accept": "text/html",
            "Accept-Language": "ru",
            "User-Agent": self._user_agent,
            "x-subdomain": "www",
        }

    async def search_vacancies(
        self,
        keywords: str,
        *,
        limit: int,
        offset: int,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """One page of the internal vacancy search (JSON:API compound document).

        The caller paginates by ``offset``; the parser turns the compound
        ``data`` + ``included`` document into flat vacancy dicts. ``filters`` are
        extra ``filters[...]`` names verified live (``payment`` = min salary,
        ``town`` = city id, ``period`` = days, ``catalogues`` = rubric); unknown
        names are rejected by the API with a ``qs-validation`` 400.
        """
        params = {
            "filters[keywords]": keywords,
            "page[limit]": limit,
            "page[offset]": offset,
            "include": _INCLUDE,
        }
        for name, value in (filters or {}).items():
            if value is not None:
                params[f"filters[{name}]"] = value
        async with self._session() as http:
            response = await http.get(
                _SEARCH_PATH, params=params, headers=self._json_headers()
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob search failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError as exc:
            raise BadRequestError(
                "SuperJob search returned a non-JSON response "
                "(session likely expired - reconnect).",
                code="sj_web_bad_response",
            ) from exc

    async def list_responses(
        self, *, limit: int = 50, offset: int = 0, include: str | None = None
    ) -> dict[str, Any]:
        """One page of the owner's own applications (``GET vacancyResponse/``).

        Each ``data`` id is ``<resumeId>_<vacancyId>`` - the source of truth for
        which vacancies the owner already responded to, used to dedup before
        re-applying (SuperJob rejects duplicates anyway, but this saves the call).
        ``include`` (e.g. ``vacancy.profession,vacancy.company,chat``) inlines the
        vacancy title/company/chat so the UI can show a rich list in one call.
        """
        params: dict[str, Any] = {"page[limit]": limit, "page[offset]": offset}
        if include:
            params["include"] = include
        async with self._session() as http:
            response = await http.get(
                _RESPONSES_PATH, params=params, headers=self._json_headers()
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob responses request failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    async def get_resume(self, resume_id: str, *, include: str | None = None) -> dict[str, Any]:
        """One own resume (``GET resume/<id>/``) - ``attributes.position`` = title.

        ``include`` (e.g. ``experience.resumeCompany,education,town``) pulls the
        full resume for a read/import.
        """
        params = {"include": include} if include else None
        async with self._session() as http:
            response = await http.get(
                _RESUME_PATH.format(resume_id=resume_id),
                params=params,
                headers=self._json_headers(),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob resume request failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    async def update_resume(
        self, resume_id: str, body: dict[str, Any], *, include: str | None = None
    ) -> dict[str, Any]:
        """Partial resume update: ``PATCH resume/<id>/`` with a JSON:API body.

        Attribute fields (``position`` / ``additionalInformation``) and the
        ``experience`` relationship persist (verified live); a body may set either
        or both. ``include`` mirrors the field the relationship writes back.
        Cookie auth only.
        """
        headers = {**self._json_headers(), "Content-Type": "application/json"}
        params = {"include": include} if include else None
        async with self._session() as http:
            response = await http.patch(
                _RESUME_PATH.format(resume_id=resume_id),
                params=params,
                json=body,
                headers=headers,
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob resume update failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    async def list_chats(self, *, limit: int = 50) -> dict[str, Any]:
        """The owner's employer chats (``GET chat/``) with company + last message."""
        async with self._session() as http:
            response = await http.get(
                _CHAT_LIST_PATH,
                params={"page[limit]": limit, "include": _CHAT_LIST_INCLUDE},
                headers=self._json_headers(),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob chat list failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    async def get_chat_messages(self, chat_id: str, *, limit: int = 50) -> dict[str, Any]:
        """One chat's message thread (``GET chatMessage/?filters[chat]=<id>``)."""
        async with self._session() as http:
            response = await http.get(
                _CHAT_MESSAGES_PATH,
                params={
                    "page[limit]": limit,
                    "filters[chat]": chat_id,
                    "include": _CHAT_MESSAGES_INCLUDE,
                },
                headers=self._json_headers(),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob chat messages failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        try:
            return response.json()
        except ValueError:
            return {}

    async def search_skills(self, keyword: str, *, limit: int = 5) -> list[dict[str, Any]]:
        """Resolve a skill name to catalog entries (``GET professionalSkill/``).

        Resume skills on SuperJob are catalog references, not free text, so a
        skill must be matched to a ``professionalSkill`` id before it can be
        written. Returns ``[{id, name}, ...]`` best-match first.
        """
        async with self._session() as http:
            response = await http.get(
                _SKILL_SEARCH_PATH,
                params={"filters[keywords]": keyword, "page[limit]": limit},
                headers=self._json_headers(),
            )
        if response.status_code >= 400:
            return []
        try:
            data = response.json().get("data") or []
        except ValueError:
            return []
        return [
            {"id": str(item.get("id")), "name": str((item.get("attributes") or {}).get("name") or "")}
            for item in data
            if isinstance(item, dict) and item.get("id")
        ]

    async def search_institute(self, keyword: str) -> str | None:
        """Resolve a university name to an ``institute`` catalog id (education).

        Education's institute is a catalog reference, so the school name must be
        matched to an id before writing. Returns the top hit's id or ``None``.
        """
        async with self._session() as http:
            response = await http.get(
                _INSTITUTE_SEARCH_PATH,
                params={"filters[keywords]": keyword, "page[limit]": 1},
                headers=self._json_headers(),
            )
        if response.status_code >= 400:
            return None
        try:
            data = response.json().get("data") or []
        except ValueError:
            return None
        return str(data[0]["id"]) if data and data[0].get("id") else None

    async def get_resume_cabinet(self) -> str:
        """The applicant's own-resumes cabinet HTML (resume ids are rendered in it)."""
        async with self._session() as http:
            response = await http.get(
                _RESUME_CABINET_PATH, headers=self._html_headers()
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob resume cabinet failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        return response.text

    async def get_vacancy_page(self, vacancy_id: str) -> str:
        """The server-rendered vacancy page HTML (for salary/description/url).

        Fetched by id alone; SuperJob redirects the throwaway slug to the
        canonical page. ``curl_cffi`` follows the redirect by default.
        """
        async with self._session() as http:
            response = await http.get(
                _VACANCY_PAGE_PATH.format(vacancy_id=vacancy_id),
                headers=self._html_headers(),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"SuperJob vacancy page failed with status {response.status_code}.",
                code="sj_web_request_failed",
            )
        return response.text


@dataclass(slots=True)
class SjApplyResult:
    """Outcome of a cvApplication POST."""

    ok: bool
    already_applied: bool = False
    chat_id: str | None = None
    response_id: str | None = None
    detail: str | None = None


def _parse_apply_response(response: Any) -> SjApplyResult:
    """Interpret the cvApplication response: success, already-applied, or error.

    A fresh apply returns 200/201; the created ``vacancyResponse`` id is
    ``<resumeId>_<vacancyId>`` and its ``chat`` (where the cover letter goes) is
    resolved through the ``data -> vacancyResponse -> chat`` relationship chain -
    NOT by grabbing the first ``chat`` in ``included`` (the response can carry
    several, so that would target the wrong employer). Re-applying to the same
    vacancy is rejected (4xx) and surfaced as ``already_applied`` so the pipeline
    dedups gracefully instead of hard-failing.
    """
    body = response.text or ""
    if response.status_code in (200, 201):
        chat_id, response_id = _resolve_apply_chat(response)
        return SjApplyResult(ok=True, chat_id=chat_id, response_id=response_id)
    lowered = body.lower()
    if any(m in lowered for m in ("уже", "already", "existsresponse", "duplicate")):
        return SjApplyResult(ok=False, already_applied=True, detail="already_applied")
    return SjApplyResult(ok=False, detail=f"http_{response.status_code}")


def _resolve_apply_chat(response: Any) -> tuple[str | None, str | None]:
    """Follow data -> vacancyResponse -> chat to the right chat + response id."""
    try:
        payload = response.json()
    except ValueError:
        return None, None
    data = payload.get("data") or {}
    vr_ref = ((data.get("relationships") or {}).get("vacancyResponse") or {}).get("data") or {}
    vr_id = vr_ref.get("id")
    index = {
        (r.get("type"), str(r.get("id"))): r
        for r in (payload.get("included") or [])
        if isinstance(r, dict)
    }
    vr = index.get(("vacancyResponse", str(vr_id)))
    if not vr:
        return None, (str(vr_id) if vr_id else None)
    chat_ref = ((vr.get("relationships") or {}).get("chat") or {}).get("data") or {}
    chat_id = chat_ref.get("id")
    return (str(chat_id) if chat_id else None), (str(vr_id) if vr_id else None)
