"""Pure mapping: canonical resume ``meta`` -> hh.ru partial-save field payloads.

Each returned entry is a body for ``HhWebClient.save_resume_field`` (one field of
the hh resume). Field shapes are documented in docs/research/hh_web_api.md §3.10
(reverse-engineered). Pure/no-I/O so it is unit-testable without the network.
"""

from __future__ import annotations

import re
from typing import Any

_MAX_SKILLS = 30
_MAX_STR = 100
# hh educationLevel enum; canonical resumes don't carry it, so default to "higher".
_DEFAULT_EDUCATION_LEVEL = "higher"
_YEAR_RE = re.compile(r"(19|20)\d{2}")


def build_resume_fields(title: str, meta: dict[str, Any]) -> dict[str, Any]:
    """Map a canonical resume into ``{hh_field: payload}`` partial-save bodies.

    Only fields we can populate from the canonical resume are returned; personal
    data (birthday/area/citizenship/phone) is left for the user to complete,
    since the canonical resume does not carry it.
    """
    fields: dict[str, Any] = {}
    if title and title.strip():
        fields["title"] = [{"string": title.strip()[:_MAX_STR]}]
    skills = _skills(meta.get("skills"))
    if skills:
        fields["keySkills"] = skills
        # Mark EVERY skill "Продвинутый уровень" (general=true) so none sit at
        # "уровень не указан" - a stronger-looking skills block for recruiters.
        fields["advancedKeySkills"] = [
            {"general": True, "name": s["string"]} for s in skills
        ]
    experience = _experience(meta.get("experience"))
    if experience:
        fields["experience"] = experience
    education = _education(meta.get("education"))
    if education:
        fields["primaryEducation"] = education
    return fields


def _skills(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for item in raw:
        skill = str(item).strip()[:_MAX_STR]
        key = skill.lower()
        if skill and key not in seen:
            seen.add(key)
            out.append({"string": skill})
        if len(out) >= _MAX_SKILLS:
            break
    return out


def _experience(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        position = str(item.get("title") or "").strip()[:512]
        company = str(item.get("company") or "").strip()[:512]
        description = str(item.get("description") or "").strip()[:32768]
        start_year, end_year = _years(str(item.get("period") or ""))
        # hh requires startDate, companyName, position, description (minlength 1).
        if not (position and company and start_year):
            continue
        entry: dict[str, Any] = {
            "startDate": f"{start_year}-01-01",
            "companyName": company,
            "position": position,
            "description": description or position,
        }
        if end_year and end_year >= start_year:
            entry["endDate"] = f"{end_year}-12-01"
        out.append(entry)
    return out


def _education(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("school") or item.get("name") or "").strip()[:512]
        _, year = _years(str(item.get("period") or item.get("year") or ""))
        if not (name and year):
            continue
        entry = {"name": name, "year": year, "educationLevel": _DEFAULT_EDUCATION_LEVEL}
        organization = str(item.get("degree") or "").strip()[:128]
        if organization:
            entry["result"] = organization
        out.append(entry)
    return out


def _years(period: str) -> tuple[int | None, int | None]:
    """Extract (start_year, end_year) from a free period like '2019 — 2024'.

    A single year -> (year, None). 'по наст. время'/present -> end is None.
    """
    years = [int(m.group()) for m in _YEAR_RE.finditer(period)]
    if not years:
        return None, None
    start = years[0]
    end = years[1] if len(years) > 1 else None
    return start, end
