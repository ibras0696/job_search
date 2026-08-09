"""Parse a pasted curl/bash command into an hh.ru browser session.

Users onboard hh_web by copying a request as cURL from their browser's
devtools (Network tab -> right-click a request to hh.ru -> Copy as cURL) and
pasting it in. No I/O here - pure parsing (CONVENTIONS §1).
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass

from src.common.exceptions import BadRequestError

# A handful of cookies that only appear once the site considers the session
# authenticated - used as a sanity check so a copy-pasted anonymous/guest
# request isn't silently accepted as a logged-in session. Per web-session source.
_AUTH_COOKIE_MARKERS = ("hhtoken", "hhrole", "hhuid")
SESSION_MARKERS: dict[str, tuple[str, ...]] = {
    "hh_web": _AUTH_COOKIE_MARKERS,
    "superjob": ("sat", "sask"),  # SuperJob sets these on a logged-in applicant
}


@dataclass(slots=True)
class ParsedCurlAuth:
    """Cookies + user agent extracted from a pasted curl command."""

    cookies: dict[str, str]
    user_agent: str | None


def parse_curl(raw: str, *, markers: tuple[str, ...] = _AUTH_COOKIE_MARKERS) -> ParsedCurlAuth:
    """Extract cookies and User-Agent from a curl/bash command string.

    Accepts both header-based cookies (``-H 'cookie: a=b; c=d'``, what
    Chrome/Firefox devtools generate) and the ``-b/--cookie`` flag.
    """
    text = raw.strip()
    if not text:
        raise BadRequestError("Paste a curl command first.", code="hh_web_curl_empty")
    if not text.lstrip().startswith("curl"):
        raise BadRequestError(
            "Expected a curl command (starting with 'curl').", code="hh_web_curl_invalid"
        )

    try:
        tokens = shlex.split(text.replace("\\\n", " "))
    except ValueError as exc:
        raise BadRequestError(
            f"Could not parse the curl command: {exc}", code="hh_web_curl_invalid"
        ) from exc

    cookie_header: str | None = None
    user_agent: str | None = None

    it = iter(tokens)
    for token in it:
        if token in ("-H", "--header"):
            header = next(it, "")
            name, _, value = header.partition(":")
            key = name.strip().lower()
            if key == "cookie":
                cookie_header = value.strip()
            elif key == "user-agent":
                user_agent = value.strip()
        elif token in ("-b", "--cookie"):
            cookie_header = next(it, "").strip()
        elif token in ("-A", "--user-agent"):
            user_agent = next(it, "").strip()

    if not cookie_header:
        raise BadRequestError(
            "No Cookie header found in the pasted curl command.",
            code="hh_web_curl_no_cookie",
        )

    cookies = _parse_cookie_header(cookie_header)
    if not any(name in cookies for name in markers):
        raise BadRequestError(
            "These cookies don't look like a logged-in session "
            f"(missing one of {markers}). Copy the curl request after logging in.",
            code="hh_web_curl_not_authenticated",
        )
    return ParsedCurlAuth(cookies=cookies, user_agent=user_agent)


def _parse_cookie_header(header: str) -> dict[str, str]:
    cookies: dict[str, str] = {}
    for part in header.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, _, value = part.partition("=")
        cookies[name.strip()] = value.strip()
    return cookies
