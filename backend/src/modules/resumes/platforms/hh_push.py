"""Push the canonical resume onto hh.ru (write side of the hh resume platform).

hh's resume editor is a multi-screen wizard: ``professional_role`` (role+title)
is created in one call to
``resume-profile-front.hh.ru/profile/shards/resume/create``; the later screens
(``common`` personal data, ``keyskills``, ``experience``) are saved separately
and are order-enforced, with ``common`` requiring sensitive personal fields.

To stay safe (never corrupt the user's real, published resume) this push CREATES
a new *unpublished draft* from the canonical role + title. It does not overwrite
the existing resume, and the draft stays invisible to employers until the user
completes and publishes it on hh.ru. Field-level sync (skills/experience) is left
for a follow-up once the remaining wizard screens are fully reverse-engineered -
the ``ResumePlatform`` contract already accommodates it.
"""

from __future__ import annotations

import json
from typing import Any

from curl_cffi.requests import AsyncSession

from src.common.exceptions import BadRequestError
from src.modules.resumes.platforms.base import WriteResult

_CREATE_URL = "https://resume-profile-front.hh.ru/profile/shards/resume/create"
_LIST_URL = "https://hh.ru/applicant/resumes"
# "Программист, разработчик" - a sensible default professional role when the
# canonical resume does not pin a specific hh role id.
_DEFAULT_ROLE_ID = "96"
_TIMEOUT = 25.0


async def push_resume(*, credential: Any, title: str, meta: dict[str, Any]) -> WriteResult:
    """Create an unpublished hh.ru resume draft from the canonical role + title."""
    cookies = _cookies(credential)
    xsrf = cookies.get("_xsrf")
    if not xsrf:
        raise BadRequestError(
            "Сессия hh.ru без _xsrf - переподключите сессию.", code="hh_web_xsrf_missing"
        )
    role_ids = _role_ids(meta)
    headers = {
        "User-Agent": _user_agent(credential) or "Mozilla/5.0",
        "Referer": "https://hh.ru/",
        "x-xsrftoken": xsrf,
        "x-requested-with": "XMLHttpRequest",
        "content-type": "application/json",
    }
    body = {
        "resume": {"professionalRole": role_ids, "title": [title[:100] or "Резюме"]},
        "profile": {},
        "currentScreenId": "professional_role",
        "entryPoint": None,
        "additionalProperties": {"anyJob": True},
        "userPrint": {"fingerprintIteration2": "0" * 32},
    }
    async with AsyncSession(cookies=cookies, impersonate="chrome131", timeout=_TIMEOUT) as http:
        response = await http.post(_CREATE_URL, json=body, headers=headers)
    if response.status_code >= 400:
        raise BadRequestError(
            f"hh.ru отклонил создание резюме (HTTP {response.status_code}).",
            code="hh_web_resume_create_failed",
        )
    return WriteResult(
        ok=True,
        hash=None,
        detail=(
            "Создан черновик резюме на hh.ru (роль и заголовок). Он не опубликован "
            "и не виден работодателям — заполните личные данные и опубликуйте на hh.ru."
        ),
    )


def _role_ids(meta: dict[str, Any]) -> list[str]:
    ids = meta.get("hh_professional_role_ids")
    if isinstance(ids, list) and ids:
        return [str(i) for i in ids]
    return [_DEFAULT_ROLE_ID]


def _cookies(credential: Any) -> dict[str, str]:
    payload = getattr(credential, "payload", {}) or {}
    try:
        return json.loads(payload.get("cookies_json") or "{}")
    except ValueError:
        return {}


def _user_agent(credential: Any) -> str | None:
    return (getattr(credential, "payload", {}) or {}).get("user_agent")
