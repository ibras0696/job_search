"""Pure parser for an hh.ru vacancy page's embedded description (CONVENTIONS §1).

The search-results list (``search_parser.py``) does NOT carry the vacancy text -
its ``snippet`` is null and there is no requirement/responsibility/description
field. Without that, the AI screener only sees a bare title and rejects genuine
matches. The full vacancy page (``hh.ru/vacancy/{id}``) embeds the description as
a JSON-escaped HTML string (``"description":"<p>…</p>"``) plus ``keySkills``; this
extracts and cleans them so the screener reads the real requirements and stack.

No I/O here - the HTTP GET lives in ``client.get_vacancy_detail``.
"""

from __future__ import annotations

import html as _html
import json
import re

_DESC_MARKER = '"description":"'
_SKILLS_MARKER = '"keySkills":'
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_NAME_RE = re.compile(r'"@?name"\s*:\s*"([^"]+)"')
# Enough to convey role/stack/requirements without shipping the whole posting
# (benefits/boilerplate) to the AI - keeps the screening prompt lean on tokens.
_MAX_CHARS = 1400


def extract_vacancy_description(html: str) -> str:
    """Return the vacancy's cleaned description text (+ key skills), or ``""``.

    Tolerant of a missing marker (returns empty) so a page shape change degrades
    to "no description" rather than raising inside the scan loop.
    """
    description = _clean(_read_description(html))
    skills = _read_skills(html)
    parts = [p for p in (description, skills) if p]
    return "\n".join(parts)[:_MAX_CHARS]


def _read_description(html: str) -> str:
    idx = html.find(_DESC_MARKER)
    if idx == -1:
        return ""
    quote_start = idx + len('"description":')
    raw = _read_json_string(html, quote_start)
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def _read_skills(html: str) -> str:
    """Best-effort key-skills line from the ``keySkills`` block (hh lists them
    both in the description and separately)."""
    idx = html.find(_SKILLS_MARKER)
    if idx == -1:
        return ""
    window = html[idx : idx + 1500]
    names = _NAME_RE.findall(window)
    if not names:
        return ""
    unique = list(dict.fromkeys(names))[:20]
    return "Ключевые навыки: " + ", ".join(unique)


def _read_json_string(text: str, start: int) -> str:
    """Read the JSON string token beginning at ``text[start] == '"'`` (with escapes)."""
    if start >= len(text) or text[start] != '"':
        return '""'
    out = ['"']
    i = start + 1
    while i < len(text):
        ch = text[i]
        out.append(ch)
        if ch == "\\" and i + 1 < len(text):
            out.append(text[i + 1])
            i += 2
            continue
        if ch == '"':
            return "".join(out)
        i += 1
    return "".join(out) + '"'


def _clean(text: str) -> str:
    """Turn hh's embedded description HTML into plain prose for the AI.

    hh entity-encodes the tags inside the JSON (``&lt;p&gt;&lt;strong&gt;…``), so
    we must UNESCAPE first (``&lt;p&gt;`` -> ``<p>``) and only then strip tags -
    otherwise the tag names ("p", "strong", "li") survive as garbage words that
    waste tokens and confuse the model. A second unescape cleans ``&nbsp;`` etc.
    left inside the text.
    """
    text = _html.unescape(text)  # &lt;p&gt; -> <p>, &amp; -> &
    text = _TAG_RE.sub(" ", text)  # strip real HTML tags
    text = _html.unescape(text)  # decode remaining entities (&nbsp;, &mdash;, …)
    return _WS_RE.sub(" ", text).strip()
