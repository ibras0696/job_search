"""Pure signal extraction from raw resume/vacancy payloads (CONVENTIONS §1).

Bridges loosely-typed inputs (a resume's ``meta`` JSON, a connector's
``VacancyDTO.raw``) into the strict ``ResumeSignals`` / ``VacancySignals`` the
scorer consumes. Pure, no I/O - the service hands in dicts, this returns signals.

Resume ``meta`` may carry fields either at the top level or nested under an
``analysis`` key (that is where the resume analyzer writes them, TZ §5.5), so we
look in both places.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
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
    experience_years = _as_int(_lookup(meta, "experience_years"))
    if experience_years == 0:
        # The structured resume builder stores work history as ``experience[]``
        # with free-text periods but no explicit years; derive a best-effort span
        # so the experience signal still contributes when no explicit value is set.
        experience_years = _experience_years_from(_lookup(meta, "experience"))
    return build_resume_signals(
        skills=_as_str_list(_lookup(meta, "skills")),
        title=effective_title,
        experience_years=experience_years,
    )


_YEAR_RE = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
_PRESENT_RE = re.compile(r"наст|present|current|сейчас|now|по\s*наст", re.IGNORECASE)


def _experience_years_from(experience: Any) -> int:
    """Best-effort total career span (years) from a list of experience entries.

    Reads 4-digit years out of each entry's free-text ``period`` (and treats
    "настоящее время"/"present" as the current year), then returns the span from
    the earliest start to the latest end. A span is more robust than summing
    per-entry durations, which would double-count overlapping roles.
    """
    if not isinstance(experience, list):
        return 0
    current_year = datetime.now(UTC).year
    years: list[int] = []
    for entry in experience:
        period = str((entry or {}).get("period", "")) if isinstance(entry, dict) else str(entry)
        found = [int(y) for y in _YEAR_RE.findall(period)]
        if _PRESENT_RE.search(period):
            found.append(current_year)
        years.extend(found)
    if len(years) < 2:
        return 0
    return max(0, min(max(years) - min(years), 60))


def vacancy_signals_from_raw(*, title: str, raw: dict[str, Any]) -> VacancySignals:
    """Extract vacancy match signals from a connector's normalised payload."""
    required = _as_str_list(raw.get("required_skills")) or _as_str_list(raw.get("stack"))
    if not required:
        required = _as_str_list(raw.get("keywords"))
    return build_vacancy_signals(
        required_skills=required,
        title=title,
        min_experience_years=_as_int(raw.get("min_experience_years")),
        text=_vacancy_text(raw),
    )


def _vacancy_text(raw: dict[str, Any]) -> str:
    """Collect the vacancy's free-text so its stack mentions can be matched.

    hh's list item exposes requirement/responsibility snippets (API: nested
    under ``snippet``; web state: flat keys) instead of a structured skill list,
    so this is the only place the resume's stack can actually be matched against
    hh vacancies. Unknown/missing keys are simply skipped.
    """
    parts: list[str] = []
    snippet = raw.get("snippet")
    if isinstance(snippet, dict):
        parts.extend(str(v) for v in snippet.values() if isinstance(v, str))
    for key in ("requirement", "responsibility", "description"):
        value = raw.get(key)
        if isinstance(value, str) and value.strip():
            parts.append(value)
    return " ".join(parts)


# hh maps its coded conditions to human labels; keep the common ones so the AI
# screener and the cover letter see "удалённо" / "senior" rather than raw codes.
_SCHEDULE_LABELS = {
    "remote": "удалённо",
    "fullDay": "полный день",
    "flexible": "гибкий график",
    "shift": "сменный график",
    "flyInFlyOut": "вахта",
}
_EXPERIENCE_LABELS = {
    "noExperience": "без опыта",
    "between1And3": "1-3 года",
    "between3And6": "3-6 лет",
    "moreThan6": "более 6 лет",
}


def vacancy_summary_from_raw(raw: dict[str, Any]) -> str:
    """A human-readable vacancy brief (description + stack + conditions).

    Composed from what hh's search list actually carries: requirement and
    responsibility snippets, work schedule and required experience. This is the
    text the AI screener reads to judge real fit, and what the cover-letter model
    is given so it answers the vacancy instead of writing a generic letter.
    Deliberately tolerant of missing keys - different sources fill different ones.
    """
    lines: list[str] = []
    schedule = _labelled(raw.get("workSchedule") or raw.get("schedule"), _SCHEDULE_LABELS)
    experience = _labelled(raw.get("workExperience") or raw.get("experience"), _EXPERIENCE_LABELS)
    conditions = [c for c in (schedule, experience) if c]
    if conditions:
        lines.append("Условия: " + ", ".join(conditions))

    snippet = raw.get("snippet") if isinstance(raw.get("snippet"), dict) else {}
    requirement = _first_text(snippet.get("requirement"), raw.get("requirement"))
    responsibility = _first_text(snippet.get("responsibility"), raw.get("responsibility"))
    description = _first_text(raw.get("description"))
    if requirement:
        lines.append("Требования: " + requirement)
    if responsibility:
        lines.append("Обязанности: " + responsibility)
    if description and description not in (requirement, responsibility):
        lines.append(description)
    return "\n".join(lines).strip()


def _labelled(value: Any, labels: dict[str, str]) -> str | None:
    """Map an hh code (str, or ``{"id": code}``) to its human label, else passthrough."""
    if isinstance(value, dict):
        value = value.get("id") or value.get("name")
    if not isinstance(value, str) or not value.strip():
        return None
    return labels.get(value, value)


def _first_text(*values: Any) -> str:
    """Return the first non-empty string among ``values`` (hh HTML tags stripped)."""
    for value in values:
        if isinstance(value, str) and value.strip():
            return re.sub(r"<[^>]+>", "", value).strip()
    return ""
