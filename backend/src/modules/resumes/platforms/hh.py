"""hh.ru resume platform - read (Pull) via the cookie-session resume page.

Reuses ``HhWebClient`` (the reverse-engineered hh.ru web session) exactly like
``sources/connectors/hh_web.py`` does. Read parses the resume-view page's
embedded JSON (``hh_web/domain/resume_detail_parser.py``). Write (Push) drives
the resume wizard - see ``HhResumePlatform.write_resume``.
"""

from __future__ import annotations

import json
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.hh_web.client import HhWebClient
from src.modules.hh_web.domain.resume_detail_parser import extract_resume_detail
from src.modules.hh_web.domain.resume_parser import extract_resumes
from src.modules.resumes.platforms.base import (
    PlatformResume,
    PlatformResumeRef,
    ResumePlatformCapabilities,
    WriteResult,
)


class HhResumePlatform:
    """hh.ru adapter for the resume-platform contract (read + write)."""

    name = "hh_web"
    label = "hh.ru"
    capabilities = ResumePlatformCapabilities(can_read=True, can_write=True)

    async def list_resumes(self, *, credential: Any) -> list[PlatformResumeRef]:
        """Every resume the owner keeps on hh.ru, for a "which one?" picker."""
        client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        html = await client.list_resumes()
        return [
            PlatformResumeRef(hash=str(r["hash"]), title=str(r.get("title") or r["hash"]))
            for r in extract_resumes(html)
            if r.get("hash")
        ]

    async def read_resume(
        self, *, credential: Any, resume_hash: str | None = None
    ) -> PlatformResume:
        """Pull one hh.ru resume into the canonical field shape.

        ``resume_hash`` picks which resume; when omitted it falls back to the
        default one saved on the connected session.
        """
        chosen = (resume_hash or "").strip() or _resume_hash(credential)
        client = HhWebClient(cookies=_cookies(credential), user_agent=_user_agent(credential))
        html = await client.get_resume_detail(chosen)
        detail = extract_resume_detail(html)
        return PlatformResume(
            platform=self.name,
            hash=chosen,
            title=detail.get("title") or "Резюме hh.ru",
            fields=_to_fields(detail),
        )

    async def write_resume(
        self,
        *,
        credential: Any,
        title: str,
        meta: dict[str, Any],
        resume_hash: str | None = None,
    ) -> WriteResult:
        """Push the canonical resume onto hh.ru.

        ``resume_hash`` selects UPDATE (overwrite that live resume's fields) vs
        CREATE (new unpublished draft) - see ``hh_push.push_resume``.
        """
        from src.modules.resumes.platforms.hh_push import push_resume

        return await push_resume(
            credential=credential, title=title, meta=meta, resume_hash=resume_hash
        )


def _to_fields(detail: dict[str, Any]) -> dict[str, Any]:
    """Map the parsed hh resume detail onto ``normalize_meta``'s input shape."""
    months = detail.get("total_experience_months")
    experience = [
        {
            "title": e.get("position", ""),
            "company": e.get("company", ""),
            "period": _period(e.get("start_date"), e.get("end_date")),
            "location": "",
            "description": e.get("description", ""),
        }
        for e in detail.get("experience", [])
    ]
    education = [
        {
            "school": ed.get("name", ""),
            "degree": ed.get("organization", ""),
            "period": ed.get("year", ""),
        }
        for ed in detail.get("education", [])
    ]
    return {
        "role": detail.get("title", ""),
        "contacts": {"name": detail.get("name", ""), "role": detail.get("title", "")},
        "skills": detail.get("skills", []),
        "experience": experience,
        "education": education,
        "experience_years": round(months / 12) if isinstance(months, (int, float)) and months else 0,
    }


def _period(start: str | None, end: str | None) -> str:
    """Human period from hh ISO dates: '2025-03-01' -> '2025', empty end = now."""
    start_year = (start or "")[:4]
    end_year = (end or "")[:4]
    if not start_year:
        return ""
    return f"{start_year} — {end_year}" if end_year else f"{start_year} — по наст. время"


def _cookies(credential: Any) -> dict[str, str]:
    payload = getattr(credential, "payload", {}) or {}
    try:
        return json.loads(payload.get("cookies_json") or "{}")
    except ValueError:
        return {}


def _user_agent(credential: Any) -> str | None:
    return (getattr(credential, "payload", {}) or {}).get("user_agent")


def _resume_hash(credential: Any) -> str:
    resume_hash = str((getattr(credential, "meta", {}) or {}).get("hh_resume_id") or "").strip()
    if not resume_hash:
        raise BadRequestError(
            "Не выбрано резюме на hh.ru - укажите его в разделе «hh.ru (веб-сессия)».",
            code="hh_web_resume_id_missing",
        )
    return resume_hash
