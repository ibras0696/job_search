"""SuperJob resume platform - read (Pull) + write (Push) via the cookie session.

Mirrors ``HhResumePlatform``: reuses ``SjWebClient`` (the reverse-engineered
superjob.ru web session). Pull reads ``GET resume/<id>/`` with includes and maps
it to the canonical shape; Push writes the resume's ``position`` (title),
``experience`` and ``professionalSkills`` back via ``PATCH resume/<id>/`` (see
``superjob_mapping``). Skills are catalog references, so each name is resolved to
a ``professionalSkill`` id first; names with no catalog match are skipped. New
resume creation is not offered: SuperJob resumes are created in its own
multi-step wizard, so Push updates the owner's existing resume in place.
"""

from __future__ import annotations

import json
import re
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.resumes.platforms.base import (
    PlatformResume,
    PlatformResumeRef,
    ResumePlatformCapabilities,
    WriteResult,
)
from src.modules.resumes.platforms.superjob_mapping import (
    build_education_included,
    build_experience_included,
    build_professional_skills_included,
    resume_to_canonical,
)
from src.modules.sj_web.client import SjWebClient
from src.modules.sj_web.domain.resume_parser import extract_resume_ids

_READ_INCLUDE = "experience.resumeCompany,education,town"


class SjResumePlatform:
    """SuperJob adapter for the resume-platform contract (read + write)."""

    name = "superjob"
    label = "SuperJob"
    capabilities = ResumePlatformCapabilities(can_read=True, can_write=True)

    async def list_resumes(self, *, credential: Any) -> list[PlatformResumeRef]:
        """Every resume the owner keeps on SuperJob (id + position title)."""
        client = _client(credential)
        refs: list[PlatformResumeRef] = []
        for rid in extract_resume_ids(await client.get_resume_cabinet()):
            title = rid
            try:
                attrs = (await client.get_resume(rid)).get("data", {}).get("attributes", {})
                title = str(attrs.get("position") or rid)
            except BadRequestError:
                pass
            refs.append(PlatformResumeRef(hash=rid, title=title))
        return refs

    async def read_resume(
        self, *, credential: Any, resume_hash: str | None = None
    ) -> PlatformResume:
        """Pull one SuperJob resume into the canonical field shape."""
        chosen = (resume_hash or "").strip() or _resume_id(credential)
        client = _client(credential)
        payload = await client.get_resume(chosen, include=_READ_INCLUDE)
        fields = resume_to_canonical(payload)
        return PlatformResume(
            platform=self.name,
            hash=chosen,
            title=fields.get("role") or "Резюме SuperJob",
            fields=fields,
        )

    async def write_resume(
        self,
        *,
        credential: Any,
        title: str,
        meta: dict[str, Any],
        resume_hash: str | None = None,
    ) -> WriteResult:
        """Push the canonical resume onto the owner's SuperJob resume (in place).

        Writes the title (``position``) + summary as attributes, then the
        ``experience`` relationship. SuperJob has no create-via-API, so a resume
        id is required (the connected session's ``sj_resume_id`` by default).
        """
        chosen = (resume_hash or "").strip() or _resume_id(credential)
        client = _client(credential)

        attributes: dict[str, Any] = {}
        if title and title.strip():
            attributes["position"] = title.strip()[:512]
        summary = str(meta.get("summary") or "").strip()
        if summary:
            attributes["additionalInformation"] = summary[:32768]
        if attributes:
            await client.update_resume(
                chosen, {"data": {"id": chosen, "type": "resume", "attributes": attributes}}
            )

        refs, included = build_experience_included(meta)
        if refs:
            await client.update_resume(
                chosen,
                {
                    "data": {
                        "id": chosen,
                        "type": "resume",
                        "attributes": {},
                        "relationships": {"experience": {"data": refs}},
                    },
                    "included": included,
                },
                include="experience,experience.resumeCompany",
            )

        # Skills are catalog references (not free text) - resolve each name to a
        # SuperJob professionalSkill id, then write the professionalSkills relation.
        resolved = await _resolve_skills(client, meta.get("skills"))
        if resolved:
            sk_refs, sk_included = build_professional_skills_included(resolved)
            await client.update_resume(
                chosen,
                {
                    "data": {
                        "id": chosen,
                        "type": "resume",
                        "attributes": {},
                        "relationships": {"professionalSkills": {"data": sk_refs}},
                    },
                    "included": sk_included,
                },
                include="professionalSkills.skill",
            )

        # Education: resumeEducation + detail; the university is a catalog
        # reference (institute id resolved by name).
        entries = await _resolve_educations(client, meta.get("education"))
        if entries:
            ed_refs, ed_included = build_education_included(entries)
            await client.update_resume(
                chosen,
                {
                    "data": {
                        "id": chosen,
                        "type": "resume",
                        "attributes": {},
                        "relationships": {"education": {"data": ed_refs}},
                    },
                    "included": ed_included,
                },
                include="education.level,education.detail.institute",
            )
        return WriteResult(ok=True, hash=chosen)


async def _resolve_skills(client: SjWebClient, skills: Any) -> list[tuple[str, str]]:
    """Match canonical skill names to SuperJob catalog ids (best-effort, deduped).

    Only skills that exist in SuperJob's catalog can be written; a name with no
    close catalog match is skipped rather than guessed (a wrong id would add the
    wrong skill). Matching is case-insensitive exact / substring on the top hit.
    """
    if not isinstance(skills, list):
        return []
    resolved: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw in skills:
        name = str(raw).strip()
        if not name or name.lower() in seen:
            continue
        for hit in await client.search_skills(name):
            hit_name = hit["name"]
            low_hit, low_name = hit_name.lower(), name.lower()
            if low_hit == low_name or low_name in low_hit or low_hit in low_name:
                resolved.append((hit["id"], hit_name))
                seen.add(low_name)
                break
    return resolved


_YEAR_RE = re.compile(r"(19|20)\d{2}")


async def _resolve_educations(client: SjWebClient, education: Any) -> list[dict[str, Any]]:
    """Map canonical education onto SuperJob entries, resolving the university id.

    Canonical ``{school, degree, period/year}`` -> ``{year, faculty, specialty,
    institute_id}``. The university (``school``) is matched to an ``institute``
    catalog id; a row with no year is still pushed (year omitted).
    """
    if not isinstance(education, list):
        return []
    entries: list[dict[str, Any]] = []
    for item in education:
        if not isinstance(item, dict):
            continue
        school = str(item.get("school") or item.get("name") or "").strip()
        faculty = str(item.get("degree") or "").strip()
        if not (school or faculty):
            continue
        year_match = _YEAR_RE.search(str(item.get("period") or item.get("year") or ""))
        entries.append(
            {
                "year": int(year_match.group()) if year_match else None,
                "faculty": faculty,
                "specialty": "",
                "institute_id": await _match_institute(client, school) if school else None,
            }
        )
    return entries


async def _match_institute(client: SjWebClient, school: str) -> str | None:
    """Find a university's catalog id, tolerating verbose canonical names.

    Canonical schools carry "имени …" / a trailing city ("…, Грозный"); the
    catalog search matches the core name, so try the cleaned form first, then the
    raw string as a fallback.
    """
    cleaned = re.split(r"\s+имени\s+", school, flags=re.IGNORECASE)[0].split(",")[0].strip()
    for query in (cleaned, school):
        if query:
            found = await client.search_institute(query)
            if found:
                return found
    return None


def _client(credential: Any) -> SjWebClient:
    payload = getattr(credential, "payload", {}) or {}
    try:
        cookies = json.loads(payload.get("cookies_json") or "{}")
    except ValueError:
        cookies = {}
    return SjWebClient(cookies=cookies, user_agent=payload.get("user_agent"))


def _resume_id(credential: Any) -> str:
    resume_id = str((getattr(credential, "meta", {}) or {}).get("sj_resume_id") or "").strip()
    if not resume_id:
        raise BadRequestError(
            "Не выбрано резюме на SuperJob - укажите его в разделе «Веб-сессии».",
            code="sj_web_resume_id_missing",
        )
    return resume_id
