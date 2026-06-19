"""Pure signal extraction from raw resume/vacancy payloads (CONVENTIONS §1).

Bridges loosely-typed inputs (a resume's ``meta`` JSON, a connector's
``VacancyDTO.raw``) into the strict ``ResumeSignals`` / ``VacancySignals`` the
scorer consumes. Pure, no I/O - the service hands in dicts, this returns signals.

Resume ``meta`` may carry fields either at the top level or nested under an
``analysis`` key (that is where the resume analyzer writes them, TZ §5.5), so we
look in both places.
"""

from __future__ import annotations

from typing import Any

from src.modules.search.domain.match import (
    ResumeSignals,
    VacancySignals,
    build_resume_signals,
    build_vacancy_signals,
)


def _as_str_list(value: Any) -> list[str]:
    """Coerce a JSON value into a clean list of non-empty strings."""
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        # Allow comma-separated skills in a single string.
        return [part.strip() for part in value.split(",") if part.strip()]
    return []


def _as_int(value: Any) -> int:
    """Coerce a JSON value into a non-negative int, defaulting to 0."""
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return 0


def _lookup(meta: dict[str, Any], key: str) -> Any:
    """Read ``key`` from ``meta``, falling back to the nested ``analysis`` block."""
    if key in meta:
        return meta[key]
    analysis = meta.get("analysis")
    if isinstance(analysis, dict):
        return analysis.get(key)
    return None


def resume_signals_from_meta(meta: dict[str, Any], *, title: str) -> ResumeSignals:
    """Extract resume match signals from a resume's ``meta`` and DB title."""
    parsed_title = _lookup(meta, "title")
    effective_title = str(parsed_title) if isinstance(parsed_title, str) and parsed_title else title
    return build_resume_signals(
        skills=_as_str_list(_lookup(meta, "skills")),
        title=effective_title,
        experience_years=_as_int(_lookup(meta, "experience_years")),
    )


def vacancy_signals_from_raw(*, title: str, raw: dict[str, Any]) -> VacancySignals:
    """Extract vacancy match signals from a connector's normalised payload."""
    required = _as_str_list(raw.get("required_skills")) or _as_str_list(raw.get("stack"))
    if not required:
        required = _as_str_list(raw.get("keywords"))
    return build_vacancy_signals(
        required_skills=required,
        title=title,
        min_experience_years=_as_int(raw.get("min_experience_years")),
    )
