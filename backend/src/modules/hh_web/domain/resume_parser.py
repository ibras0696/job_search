"""Pure parser for hh.ru's own-resumes page (CONVENTIONS §1).

``hh.ru/applicant/resumes`` redirects to a profile page whose resume-list
markup varies by variant (observed two, live):

- a plain list, title/id BEFORE the card's link:
  ``data-qa="resume" data-qa-id="<id>" data-qa-title="<title>">...
  <a data-qa="resume-card-link-<hash>">``
- a "compact profile widget", title buried ~1200 chars AFTER the link under
  nested markup: ``<a data-qa="resume-card-link-<hash>">...
  data-qa="resume-title">...data-qa="cell-text-content"><title></span>``

hh.ru's CSS classes are hashed per deploy (``magritte-text___pbpft_5-3-6``)
and unsafe to match on, but in both variants the ``resume-card-link-<hash>``
anchor is present - that hash (not any numeric id) is what the apply endpoint
calls ``resume_hash`` (docs/research/hh_web_api.md §3.2), so it is the anchor
this parser keys on. Title extraction checks both variants on either side of
the hash and falls back to the hash itself if neither matches, rather than
dropping the resume. No I/O here - the HTTP GET lives in ``client.py``.
"""

from __future__ import annotations

import re
from collections import deque
from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError

if TYPE_CHECKING:
    from collections.abc import Iterator

_HASH_RE = re.compile(r"resume-card-link-([a-f0-9]+)")
_INLINE_RE = re.compile(r'data-qa-id="(\d+)" data-qa-title="([^"]*)"')
_COMPACT_TITLE_RE = re.compile(
    r'data-qa="resume-title"[\s\S]{0,1000}?data-qa="cell-text-content">([^<]*)</span>'
)
# Asymmetric windows, each with margin over what real pages showed: the plain
# list's inline id/title sits ~300-320 chars BEFORE the hash link, so a small
# backward window can't bleed into a preceding card's own title; the compact
# widget's title sits ~1200-1900 chars AFTER, so that window is much larger.
_BEFORE_WINDOW = 600
_AFTER_WINDOW = 3000


def extract_resumes(html: str) -> list[dict[str, str]]:
    """Return ``[{"id", "title", "hash"}, ...]`` for the owner's own resumes.

    Raises when the page looks entirely unrelated to hh.ru (e.g. an anti-bot
    challenge) - a page that genuinely lists zero resumes is a legitimate
    empty result, not an error.
    """
    hash_matches = list(_HASH_RE.finditer(html))
    if not hash_matches and "hh.ru" not in html.lower() and "applicant" not in html.lower():
        raise BadRequestError(
            "hh.ru resumes page did not look like a real response - it may be "
            "an anti-bot challenge page.",
            code="hh_web_resumes_unparseable",
        )

    resumes: list[dict[str, str]] = []
    for match in hash_matches:
        resume_hash = match.group(1)
        before = html[max(0, match.start() - _BEFORE_WINDOW) : match.start()]
        after = html[match.end() : match.end() + _AFTER_WINDOW]

        # Closest match wins: the last one found in "before" (nearest the
        # hash), the first one found in "after" - otherwise a tight cluster
        # of cards can bleed a neighbour's title into this one.
        inline = _last(_INLINE_RE.finditer(before)) or _INLINE_RE.search(after)
        if inline is not None:
            resume_id, title = inline.group(1), inline.group(2).strip()
        else:
            compact = _COMPACT_TITLE_RE.search(after) or _last(_COMPACT_TITLE_RE.finditer(before))
            resume_id = resume_hash
            title = compact.group(1).strip() if compact is not None else resume_hash

        resumes.append({"id": resume_id, "title": title, "hash": resume_hash})
    return resumes


def _last(matches: Iterator[re.Match[str]]) -> re.Match[str] | None:
    tail = deque(matches, maxlen=1)
    return tail[0] if tail else None
