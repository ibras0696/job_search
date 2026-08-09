"""Pure parser for hh.ru's resume-view page (CONVENTIONS §1).

``hh.ru/resume/<hash>`` embeds the resume both as a form-validation *schema*
(``"field":{"status":...,"parts":[...]}``) and as the actual *data*
(``"field":[{"string":...}]`` / ``"experience":[{"id":...}]``). The two share key
names, so we always key on ``"<field>":[`` (a JSON array right after the colon),
which only the data block uses - the schema block uses ``"<field>":{``.

No I/O here - the HTTP GET lives in ``client.py``. Robust to hh's per-deploy
hashed CSS because it reads embedded JSON, not markup (same approach as
``search_parser``).
"""

from __future__ import annotations

import html as _html
import json
from typing import Any

from src.common.exceptions import BadRequestError


def extract_resume_detail(page: str) -> dict[str, Any]:
    """Normalise the resume-view page into structured fields.

    Raises when the page carries no resume data at all (likely an anti-bot
    challenge or an expired session), mirroring ``search_parser``.
    """
    # hh embeds the resume JSON HTML-ESCAPED in the page (``&quot;keySkills&quot;``),
    # so unescape first - otherwise the ``"<field>":[`` markers never match and a
    # perfectly valid session looks like an anti-bot page.
    html = _html.unescape(page)
    title = _first_string(_array(html, "title"))
    if title is None and _array(html, "keySkills") is None and _array(html, "experience") is None:
        raise BadRequestError(
            "hh.ru resume page did not contain resume data - the session may be "
            "expired or hh.ru served an anti-bot page.",
            code="hh_web_resume_unparseable",
        )

    skills = [s for s in (_str_of(x) for x in (_array(html, "keySkills") or [])) if s]
    first = _first_string(_array(html, "firstName")) or ""
    last = _first_string(_array(html, "lastName")) or ""
    total_months = _first_number(_array(html, "totalExperience"))

    return {
        "title": title or "",
        "name": " ".join(p for p in (first, last) if p),
        "skills": skills,
        "experience": [_experience(x) for x in (_array(html, "experience") or []) if isinstance(x, dict)],
        "education": [_education(x) for x in (_array(html, "primaryEducation") or []) if isinstance(x, dict)],
        "total_experience_months": total_months,
    }


def _experience(item: dict[str, Any]) -> dict[str, str]:
    return {
        "position": _s(item.get("position")),
        "company": _s(item.get("companyName")),
        "start_date": _s(item.get("startDate")),
        "end_date": _s(item.get("endDate")),
        "description": _s(item.get("description")),
    }


def _education(item: dict[str, Any]) -> dict[str, str]:
    # hh education rows vary; take the human-facing fields best-effort.
    return {
        "name": _s(item.get("name") or item.get("universityName")),
        "organization": _s(item.get("organization") or item.get("faculty")),
        "year": _s(item.get("year")),
    }


def _array(html: str, field: str) -> list | None:
    """Balanced-extract the JSON array value of the data field ``"<field>":[...]``."""
    marker = f'"{field}":['
    idx = html.find(marker)
    if idx == -1:
        return None
    start = idx + len(marker) - 1  # position of the '['
    text = _balanced(html, start)
    if text is None:
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    return parsed if isinstance(parsed, list) else None


def _balanced(text: str, start: int) -> str | None:
    """Return the substring holding the balanced ``[...]`` starting at ``start``."""
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def _first_string(arr: list | None) -> str | None:
    value = _first_number(arr)
    return None if value is None else str(value)


def _first_number(arr: list | None):
    if not arr:
        return None
    first = arr[0]
    if isinstance(first, dict) and "string" in first:
        return first["string"]
    return None


def _str_of(item: Any) -> str:
    if isinstance(item, dict):
        return _s(item.get("string"))
    return _s(item)


def _s(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ("" if value is None else str(value))
