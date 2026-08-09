"""Pure parser for hh.ru's server-rendered search-results page (CONVENTIONS §1).

The search page (docs/research/hh_web_api.md §3.1) is HTML, not JSON, but hh.ru
embeds the full vacancy list as a JSON blob in the page's inline state
(literal key ``"vacancySearchResult"`` -> ``"vacancies": [...]``). Parsing that
JSON is far more robust than scraping CSS classes, which hh.ru rehashes on
every frontend deploy (e.g. ``magritte-text___pbpft_5-3-6``). No I/O here -
the HTTP GET lives in ``client.py``.
"""

from __future__ import annotations

import html as _html
import json
from typing import Any

from src.common.exceptions import BadRequestError

_MARKER = '"vacancies":['


def extract_vacancies(html: str) -> list[dict[str, Any]]:
    """Pull the raw vacancy list out of a search-results page's embedded state.

    hh.ru now embeds the inline state HTML-escaped (``&#34;`` / ``&quot;`` instead
    of ``"``), so the JSON marker is invisible in the raw bytes - unescape first,
    exactly like ``resume_detail_parser``. Without this the parser found nothing on
    a perfectly valid results page and raised a misleading "anti-bot" error, which
    silently starved the autopilot of candidates (zero applies).

    Raises when the marker is still missing after unescaping - most likely hh.ru
    served an anti-bot challenge page instead of real results.
    """
    html = _html.unescape(html)
    idx = html.find(_MARKER)
    if idx == -1:
        raise BadRequestError(
            "hh.ru search page did not contain vacancy data - it may be an "
            "anti-bot challenge page instead of real results.",
            code="hh_web_search_unparseable",
        )
    start = idx + len('"vacancies":')
    array_text = _balanced_array(html, start)
    try:
        vacancies = json.loads(array_text)
    except ValueError as exc:
        raise BadRequestError(
            "hh.ru search page's vacancy data was not valid JSON.",
            code="hh_web_search_unparseable",
        ) from exc
    return vacancies if isinstance(vacancies, list) else []


def _balanced_array(text: str, start: int) -> str:
    """Return the substring holding the top-level JSON array starting at ``start``."""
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
    raise BadRequestError(
        "hh.ru search page's vacancy array was truncated.",
        code="hh_web_search_unparseable",
    )
