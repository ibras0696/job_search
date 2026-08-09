"""Pure mapping between the canonical resume ``meta`` and SuperJob's jsapi3 shape.

Two directions, no I/O (CONVENTIONS §1):
* ``resume_to_canonical`` - a ``GET resume/<id>/?include=...`` payload -> the
  canonical field shape ``resumes.domain.rules.normalize_meta`` consumes (Pull).
* ``build_experience_included`` - canonical ``experience[]`` -> the JSON:API
  ``resumeExperience`` + ``resumeExperienceCompany`` resources a ``PATCH
  resume/<id>/`` body needs (Push). Reverse-engineered live, see
  docs/research/superjob_web_api.md.

Writable fields: ``position`` (title), the ``experience`` relationship and the
``professionalSkills`` relationship. Note ``skills`` is NOT a writable resume
*attribute* (a PATCH is accepted but ignored) - skills live as catalog
references under ``professionalSkills`` (resolved by name -> id), which is what
this module builds.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

_YEAR_RE = re.compile(r"(19|20)\d{2}")
_MAX_STR = 512


# ── Pull: SuperJob resume -> canonical ─────────────────────────────────────────

def resume_to_canonical(payload: dict[str, Any]) -> dict[str, Any]:
    """Map a SuperJob resume GET payload onto ``normalize_meta``'s input shape."""
    data = payload.get("data") or {}
    attrs = data.get("attributes") or {}
    index: dict[tuple, dict[str, Any]] = {}
    for r in payload.get("included") or []:
        if isinstance(r, dict) and r.get("type"):
            entry = dict(r.get("attributes") or {})
            entry["_relationships"] = r.get("relationships") or {}
            index[(r.get("type"), str(r.get("id")))] = entry
    rels = data.get("relationships") or {}
    position = str(attrs.get("position") or "")
    experience = _read_experience(index, rels)
    return {
        "role": position,
        "contacts": {"role": position},
        "skills": _split_skills(attrs.get("skills")),
        "experience": experience,
        "education": _read_education(index, rels),
        "experience_years": _years_from_experience(experience),
    }


def _read_experience(index: dict, rels: dict) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ref in _rel_list(rels, "experience"):
        exp = index.get(("resumeExperience", str(ref.get("id")))) or {}
        company = _company_title(index, exp)
        out.append(
            {
                "title": str(exp.get("position") or ""),
                "company": company,
                "period": _period(exp.get("dateStart"), exp.get("dateEnd"), exp.get("stillWorking")),
                "location": "",
                "description": str(exp.get("responsibility") or ""),
            }
        )
    return out


def _read_education(index: dict, rels: dict) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ref in _rel_list(rels, "education"):
        ed = index.get(("resumeEducation", str(ref.get("id")))) or {}
        name = str(ed.get("name") or ed.get("title") or "")
        if name:
            out.append({"school": name, "degree": str(ed.get("faculty") or ""), "period": str(ed.get("yearEnd") or "")})
    return out


# ── Push: canonical experience -> JSON:API resources ───────────────────────────

def build_experience_included(meta: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    """Return (relationship-refs, included-resources) for the experience PATCH.

    Each canonical experience becomes a ``resumeExperience`` (position / dates /
    responsibility) linked to a ``resumeExperienceCompany`` (title), with
    client-generated uuids - the shape captured live from the apply modal.
    """
    refs: list[dict] = []
    included: list[dict] = []
    for item in meta.get("experience") or []:
        if not isinstance(item, dict):
            continue
        position = str(item.get("title") or "").strip()[:_MAX_STR]
        company = str(item.get("company") or "").strip()[:_MAX_STR]
        if not (position and company):
            continue
        start, end = _dates(str(item.get("period") or ""))
        exp_id, company_id = str(uuid.uuid4()), str(uuid.uuid4())
        refs.append({"id": exp_id, "type": "resumeExperience"})
        included.append(
            {
                "id": exp_id,
                "type": "resumeExperience",
                # No ``stillWorking`` - it is a read-only attribute the server
                # derives from ``dateEnd`` (a null end = "still working"); sending
                # it makes the PATCH 400 "Атрибут доступен только для чтения".
                "attributes": {
                    "position": position,
                    "dateStart": start,
                    "dateEnd": end,
                    "responsibility": str(item.get("description") or "").strip()[:32768] or position,
                },
                "relationships": {
                    "resumeCompany": {"data": {"id": company_id, "type": "resumeExperienceCompany"}}
                },
            }
        )
        included.append(
            {"id": company_id, "type": "resumeExperienceCompany", "attributes": {"title": company}}
        )
    return refs, included


def build_professional_skills_included(
    resolved: list[tuple[str, str]],
) -> tuple[list[dict], list[dict]]:
    """Return (relationship-refs, included) for the ``professionalSkills`` PATCH.

    ``resolved`` is a list of ``(catalog_id, name)`` - each skill matched to a
    SuperJob ``professionalSkill`` catalog id. Each becomes a
    ``resumeProfessionalSkill`` wrapper linking the resume to the catalog skill
    (shape captured live).
    """
    refs: list[dict] = []
    included: list[dict] = []
    for catalog_id, name in resolved:
        wrapper_id = str(uuid.uuid4())
        refs.append({"id": wrapper_id, "type": "resumeProfessionalSkill"})
        included.append(
            {
                "id": wrapper_id,
                "type": "resumeProfessionalSkill",
                "attributes": {},
                "relationships": {
                    "skill": {"data": {"id": str(catalog_id), "type": "professionalSkill"}}
                },
            }
        )
        included.append(
            {"id": str(catalog_id), "type": "professionalSkill", "attributes": {"name": name}}
        )
    return refs, included


_HIGHER_LEVEL_ID = "2"  # educationLevelDictionary "higher" (Высшее) - default level


def build_education_included(entries: list[dict[str, Any]]) -> tuple[list[dict], list[dict]]:
    """Return (relationship-refs, included) for the ``education`` PATCH.

    Each ``entry`` is ``{year:int|None, faculty:str, specialty:str,
    institute_id:str|None}``: a ``resumeEducation`` -> ``level`` (defaulting to
    higher ed) + ``detail`` (``resumeEducationDetail`` {yearEnd, faculty,
    specialty}); the university is a catalog reference on ``detail.institute``,
    included with EMPTY attributes (a catalog entity can't be modified). Shape
    captured live.
    """
    refs: list[dict] = []
    included: list[dict] = []
    catalog_seen: set[tuple[str, str]] = set()

    def add_catalog(res_id: str, res_type: str) -> None:
        key = (res_type, res_id)
        if key not in catalog_seen:
            catalog_seen.add(key)
            included.append({"id": res_id, "type": res_type, "attributes": {}})

    for entry in entries:
        edu_id, detail_id = str(uuid.uuid4()), str(uuid.uuid4())
        refs.append({"id": edu_id, "type": "resumeEducation"})
        included.append(
            {
                "id": edu_id,
                "type": "resumeEducation",
                "attributes": {},
                "relationships": {
                    "level": {"data": {"id": _HIGHER_LEVEL_ID, "type": "educationLevelDictionary"}},
                    "detail": {"data": {"id": detail_id, "type": "resumeEducationDetail"}},
                },
            }
        )
        add_catalog(_HIGHER_LEVEL_ID, "educationLevelDictionary")

        attrs: dict[str, Any] = {"specialty": str(entry.get("specialty") or "")}
        if entry.get("year"):
            attrs["yearEnd"] = int(entry["year"])
        if entry.get("faculty"):
            attrs["faculty"] = str(entry["faculty"])[:_MAX_STR]
        detail: dict[str, Any] = {"id": detail_id, "type": "resumeEducationDetail", "attributes": attrs}
        institute_id = entry.get("institute_id")
        if institute_id:
            detail["relationships"] = {
                "institute": {"data": {"id": str(institute_id), "type": "institute"}}
            }
            add_catalog(str(institute_id), "institute")
        included.append(detail)
    return refs, included


# ── helpers ────────────────────────────────────────────────────────────────────

def _rel_list(rels: dict, name: str) -> list[dict]:
    data = (rels.get(name) or {}).get("data")
    if isinstance(data, list):
        return [d for d in data if isinstance(d, dict)]
    return [data] if isinstance(data, dict) else []


def _company_title(index: dict, exp: dict) -> str:
    ref = ((exp.get("_relationships") or {}).get("resumeCompany") or {}).get("data") or {}
    company = index.get(("resumeExperienceCompany", str(ref.get("id")))) or {}
    return str(company.get("title") or "")


def _split_skills(raw: Any) -> list[str]:
    text = str(raw or "").strip()
    return [s.strip() for s in re.split(r"[,\n;]+", text) if s.strip()] if text else []


def _period(start: Any, end: Any, still: Any) -> str:
    start_year = str(start or "")[:4]
    if not start_year:
        return ""
    if still or not end:
        return f"{start_year} — по наст. время"
    return f"{start_year} — {str(end)[:4]}"


def _dates(period: str) -> tuple[str | None, str | None]:
    """Canonical period -> SuperJob (dateStart 'YYYY-01', dateEnd 'YYYY-12'|None)."""
    years = [m.group() for m in _YEAR_RE.finditer(period)]
    if not years:
        return None, None
    start = f"{years[0]}-01"
    end = f"{years[1]}-12" if len(years) > 1 else None
    return start, end


def _years_from_experience(experience: list[dict[str, Any]]) -> int:
    total = 0
    for item in experience:
        years = [int(m.group()) for m in _YEAR_RE.finditer(item.get("period", ""))]
        if len(years) >= 2:
            total += max(0, years[1] - years[0])
        elif len(years) == 1:
            total += 1
    return total
