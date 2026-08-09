"""hh.ru "web" client - reverse-engineered, cookie-authenticated endpoints.

Not the official OAuth API (see ``sources/connectors/hh.py`` for that). This
talks to the same private endpoints the hh.ru frontend itself calls, captured
and documented in ``docs/research/hh_web_api.md``. One adapter = one file
(CONVENTIONS §4); the real HTTP call lives only here and is mocked at this
boundary in tests.

Fragile by nature: hh.ru can change these endpoints without notice, and
aggressive automated traffic can trip its anti-bot challenge (see the doc's
"Наблюдение про антибот" note). Callers should treat failures as expected and
degrade gracefully, not retry aggressively.

Uses ``curl_cffi`` instead of plain ``httpx``: a bare httpx/requests client has
a TLS/HTTP2 fingerprint (JA3) that anti-bot systems like hh.ru's DDoS-Guard can
flag as "not a real browser" independently of the ``User-Agent`` header.
``curl_cffi`` impersonates a real Chrome TLS handshake, which helps against
that class of challenge - it does NOT help against a plain IP-reputation ban
(e.g. a datacenter/VPN exit IP), which hh.ru enforces before fingerprinting is
even considered.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from curl_cffi.requests import AsyncSession, Response

from src.common.exceptions import BadRequestError

_HH_BASE_URL = "https://hh.ru"
_CHATIK_BASE_URL = "https://chatik.hh.ru"
_RESUME_PROFILE_BASE_URL = "https://resume-profile-front.hh.ru"
_APPLY_PATH = "/applicant/vacancy_response/popup"
_SEARCH_PATH = "/search/vacancy"
_RESUMES_PATH = "/applicant/resumes"
_RESUME_DELETE_PATH = "/profile/shards/resume/delete"
_RESUME_CREATE_PATH = "/profile/shards/resume/create"
# Partial per-field save (works on draft + live resume) - see research §3.10.
_RESUME_EDIT_PATH = "/applicant/resume/edit"
_TIMEOUT_SECONDS = 20.0
_IMPERSONATE = "chrome131"
_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)


@dataclass(slots=True)
class HhWebApplyResult:
    """Outcome of POSTing an application through the web endpoint."""

    ok: bool
    needs_additional_info: bool = False
    detail: str | None = None
    raw_snippet: str | None = None


class HhWebClient:
    """Thin async wrapper around the cookie-authenticated hh.ru/chatik.hh.ru APIs."""

    def __init__(self, cookies: dict[str, str], user_agent: str | None = None) -> None:
        self._cookies = cookies
        self._user_agent = user_agent or _DEFAULT_USER_AGENT

    def _headers(self, referer: str) -> dict[str, str]:
        return {"User-Agent": self._user_agent, "Referer": referer}

    def _session(self, base_url: str) -> AsyncSession:
        return AsyncSession(
            base_url=base_url,
            cookies=self._cookies,
            timeout=_TIMEOUT_SECONDS,
            impersonate=_IMPERSONATE,
        )

    async def list_chats(self, page: int = 0) -> dict[str, Any]:
        """GET /chatik/api/chats - one page of the owner's negotiations/chats.

        The response is paginated (``chats.page`` / ``chats.hasNextPage``, 20 per
        page). Pass ``page`` to walk the full history - needed to dedup EVERY
        vacancy the owner already responded to, not just the ~20 most recent.
        """
        async with self._session(_CHATIK_BASE_URL) as http:
            response = await http.get(
                "/chatik/api/chats",
                params={"do_not_track_session_events": "true", "page": page},
                headers=self._headers(f"{_CHATIK_BASE_URL}/"),
            )
        return _parse_json(response, action="list hh.ru chats")

    async def get_chat(self, chat_id: str) -> dict[str, Any]:
        """GET /chatik/api/chat_data - one chat's metadata + message history."""
        async with self._session(_CHATIK_BASE_URL) as http:
            response = await http.get(
                "/chatik/api/chat_data",
                params={"chatId": chat_id, "do_not_track_session_events": "true"},
                headers=self._headers(f"{_CHATIK_BASE_URL}/"),
            )
        return _parse_json(response, action="load hh.ru chat")

    async def send_message(self, chat_id: str, text: str) -> dict[str, Any]:
        """POST /chatik/api/send - caller must check writePossibility first."""
        body = {"chatId": int(chat_id), "idempotencyKey": str(uuid.uuid4()), "text": text}
        async with self._session(_CHATIK_BASE_URL) as http:
            response = await http.post(
                "/chatik/api/send",
                params={"hhtmSourceLabel": "chat", "hhtmSource": "chat"},
                json=body,
                headers=self._headers(f"{_CHATIK_BASE_URL}/"),
            )
        return _parse_json(response, action="send hh.ru chat message")

    async def search_vacancies(self, params: dict[str, Any]) -> str:
        """GET the search-results page HTML (docs/research/hh_web_api.md §3.1).

        Uses the same cookie session as chat/apply rather than the anonymous
        public API - hh.ru's anti-bot appears to treat a real, logged-in
        session very differently from anonymous API traffic (see the module
        docstring's curl_cffi note; a datacenter IP alone does not explain the
        gap observed between this endpoint and ``api.hh.ru``).
        """
        async with self._session(_HH_BASE_URL) as http:
            response = await http.get(
                _SEARCH_PATH,
                params=params,
                headers=self._headers(f"{_HH_BASE_URL}/"),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"hh.ru search failed with status {response.status_code}.",
                code="hh_web_request_failed",
            )
        return response.text

    async def list_resumes(self) -> str:
        """GET the owner's own-resumes page HTML (redirects to the profile page).

        Lets the caller pick a real ``resume_hash`` from a titled list instead
        of typing one in blind - see ``hh_web/domain/resume_parser.py``.
        """
        async with self._session(_HH_BASE_URL) as http:
            response = await http.get(
                _RESUMES_PATH,
                headers=self._headers(f"{_HH_BASE_URL}/"),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"hh.ru resumes request failed with status {response.status_code}.",
                code="hh_web_request_failed",
            )
        return response.text

    async def delete_resume(self, resume_hash: str) -> None:
        """POST /profile/shards/resume/delete - permanently delete one resume.

        Captured from the real "Удалить" link on hh.ru/applicant/resumes
        (docs/research/hh_web_api.md). Unlike ``apply``, this endpoint wants
        the xsrf token as an ``x-xsrftoken`` header rather than a form field.
        """
        xsrf = self._require_xsrf()
        headers = self._headers(f"{_HH_BASE_URL}/applicant/resumes")
        headers["x-xsrftoken"] = xsrf
        headers["x-requested-with"] = "XMLHttpRequest"
        body = {"hash": resume_hash, "from": "resume-delete", "hhtmSource": "profile"}
        async with self._session(_RESUME_PROFILE_BASE_URL) as http:
            response = await http.post(_RESUME_DELETE_PATH, json=body, headers=headers)
        if response.status_code >= 400:
            raise BadRequestError(
                f"hh.ru resume delete failed with status {response.status_code}.",
                code="hh_web_request_failed",
            )

    async def create_resume_draft(
        self, *, professional_role_ids: list[str], title: str
    ) -> str:
        """POST .../shards/resume/create - make an unpublished draft, return its hash.

        The draft is ``not_finished`` and invisible to employers; its fields are
        then filled one-by-one via ``save_resume_field`` (see
        docs/research/hh_web_api.md §3.10). Returns the new resume's hash.
        """
        xsrf = self._require_xsrf()
        headers = self._headers(f"{_HH_BASE_URL}/")
        headers["x-xsrftoken"] = xsrf
        headers["x-requested-with"] = "XMLHttpRequest"
        body = {
            "resume": {
                "professionalRole": [str(r) for r in professional_role_ids] or ["96"],
                "title": [title[:100] or "Резюме"],
            },
            "profile": {},
            "currentScreenId": "professional_role",
            "entryPoint": None,
            "additionalProperties": {"anyJob": True},
            "userPrint": {"fingerprintIteration2": "0" * 32},
        }
        async with self._session(_RESUME_PROFILE_BASE_URL) as http:
            response = await http.post(_RESUME_CREATE_PATH, json=body, headers=headers)
        data = _parse_json(response, action="create hh.ru resume draft")
        resume_hash = ((data.get("resume") or {}).get("_attributes") or {}).get("hash")
        if not resume_hash:
            raise BadRequestError(
                "hh.ru не вернул hash нового резюме.", code="hh_web_resume_create_failed"
            )
        return str(resume_hash)

    async def save_resume_field(
        self, resume_hash: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """POST /applicant/resume/edit?resume=<hash> - save ONE resume field.

        ``payload`` is a partial resume object with just the field being changed,
        e.g. ``{"keySkills": [{"string": "Python"}]}`` (field shapes documented in
        docs/research/hh_web_api.md §3.10). Works on both a draft and a live
        published resume - changes persist immediately.
        """
        xsrf = self._require_xsrf()
        headers = self._headers(f"{_HH_BASE_URL}/resume/edit/{resume_hash}")
        headers["x-xsrftoken"] = xsrf
        headers["x-requested-with"] = "XMLHttpRequest"
        async with self._session(_HH_BASE_URL) as http:
            response = await http.post(
                _RESUME_EDIT_PATH,
                params={"resume": resume_hash, "hhtmSource": "resume_partial_edit"},
                json=payload,
                headers=headers,
            )
        return _parse_json(response, action="save hh.ru resume field")

    def _require_xsrf(self) -> str:
        xsrf = self._cookies.get("_xsrf")
        if not xsrf:
            raise BadRequestError(
                "Session is missing the _xsrf cookie - re-import the hh.ru session.",
                code="hh_web_xsrf_missing",
            )
        return xsrf

    async def get_resume_detail(self, resume_hash: str) -> str:
        """GET the resume-view page HTML for one of the owner's own resumes.

        The page embeds the full structured resume as JSON (see
        ``hh_web/domain/resume_detail_parser.py``) - that is what we read to pull
        the resume into the canonical JobPilot resume.
        """
        async with self._session(_HH_BASE_URL) as http:
            response = await http.get(
                f"/resume/{resume_hash}",
                headers=self._headers(f"{_HH_BASE_URL}/"),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"hh.ru resume request failed with status {response.status_code}.",
                code="hh_web_request_failed",
            )
        return response.text

    async def get_vacancy_detail(self, vacancy_id: str) -> str:
        """GET the vacancy page HTML (its embedded JSON carries the description).

        The search list has no description; the AI screener needs the real
        requirements/stack, so we read the full page (parsed by
        ``hh_web/domain/vacancy_detail_parser.py``).
        """
        async with self._session(_HH_BASE_URL) as http:
            response = await http.get(
                f"/vacancy/{vacancy_id}",
                headers=self._headers(f"{_HH_BASE_URL}/search/vacancy"),
            )
        if response.status_code >= 400:
            raise BadRequestError(
                f"hh.ru vacancy request failed with status {response.status_code}.",
                code="hh_web_request_failed",
            )
        return response.text

    async def apply(
        self, vacancy_id: str, resume_hash: str, cover_letter: str | None
    ) -> HhWebApplyResult:
        """POST the application form (multipart), matching the browser's request.

        Needs the ``_xsrf`` cookie hh.ru sets on any authenticated page load;
        it must already be present in the cookie jar this client was built
        with (it is, if the cookies were captured from a live logged-in tab).
        """
        xsrf = self._require_xsrf()
        form = {
            "_xsrf": xsrf,
            "vacancy_id": vacancy_id,
            "resume_hash": resume_hash,
            "ignore_postponed": "true",
            "incomplete": "false",
            "mark_applicant_visible_in_vacancy_country": "false",
            "country_ids": "[]",
            "letter": cover_letter or "",
            "lux": "true",
            "withoutTest": "no",
            "hhtmFromLabel": "",
            "hhtmSourceLabel": "",
        }
        async with self._session(_HH_BASE_URL) as http:
            response = await http.post(
                _APPLY_PATH,
                data=form,
                headers=self._headers(f"{_HH_BASE_URL}/vacancy/{vacancy_id}"),
            )
        return _interpret_apply_response(response)


def _interpret_apply_response(response: Response) -> HhWebApplyResult:
    """Best-effort classification of the apply response.

    Unverified: we've only observed the plain success path (see
    docs/research/hh_web_api.md §3.2 - the tested vacancy never presented an
    "additional questions" form). Anything that doesn't look like success is
    reported as ``needs_additional_info`` with a raw snippet so a human can
    inspect it, rather than silently swallowed as a hard failure.
    """
    if response.status_code >= 500:
        raise BadRequestError(
            f"hh.ru apply request failed with status {response.status_code}.",
            code="hh_web_apply_failed",
        )
    body = response.text or ""
    lower = body.lower()[:4000]
    # Already responded to this vacancy on hh: not a failure, effectively a
    # duplicate the dedup missed. Distinct signal so it isn't mislabeled as a test.
    if "alreadyapplied" in lower:
        return HhWebApplyResult(
            ok=False, needs_additional_info=False, detail="already_applied", raw_snippet=body[:4000]
        )
    # Anti-bot challenge (DDoS-Guard / captcha) rather than a form: distinct signal
    # so monitoring can show "сессия/антибот" instead of a generic rejection.
    if any(m in lower for m in ("ddos-guard", "captcha", "проверка не пройдена", "just a moment")):
        return HhWebApplyResult(
            ok=False, needs_additional_info=False, detail="anti_bot", raw_snippet=body[:4000]
        )
    if response.status_code in (200, 201, 204) and "error" not in lower[:2000]:
        return HhWebApplyResult(ok=True)
    return HhWebApplyResult(
        ok=False,
        needs_additional_info=True,
        detail=(
            "hh.ru returned something other than a plain success - it may be "
            "asking additional questions. Check raw_snippet."
        ),
        raw_snippet=body[:4000],
    )


def _parse_json(response: Response, *, action: str) -> dict[str, Any]:
    if response.status_code >= 400:
        raise BadRequestError(
            f"Failed to {action}: hh.ru returned {response.status_code}.",
            code="hh_web_request_failed",
        )
    try:
        return response.json()
    except ValueError as exc:
        raise BadRequestError(
            f"Failed to {action}: hh.ru returned a non-JSON response.",
            code="hh_web_bad_response",
        ) from exc
