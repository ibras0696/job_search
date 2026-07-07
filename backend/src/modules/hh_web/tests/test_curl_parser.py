"""Unit tests for the curl-paste session parser (pure, no I/O)."""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.hh_web.domain.curl_parser import parse_curl


def test_parses_cookie_header_and_user_agent():
    raw = (
        "curl 'https://hh.ru/chat' "
        "-H 'cookie: hhtoken=abc; hhrole=applicant; hhuid=1; foo=bar' "
        "-H 'user-agent: Mozilla/5.0 Test'"
    )
    parsed = parse_curl(raw)
    assert parsed.cookies == {"hhtoken": "abc", "hhrole": "applicant", "hhuid": "1", "foo": "bar"}
    assert parsed.user_agent == "Mozilla/5.0 Test"


def test_supports_cookie_flag_and_uppercase_header_name():
    raw = "curl 'https://hh.ru/' -b 'hhtoken=abc; hhrole=x; hhuid=1' -A 'UA/2.0'"
    parsed = parse_curl(raw)
    assert parsed.cookies["hhtoken"] == "abc"
    assert parsed.user_agent == "UA/2.0"


def test_rejects_non_curl_input():
    with pytest.raises(BadRequestError) as exc:
        parse_curl("GET https://hh.ru/")
    assert exc.value.code == "hh_web_curl_invalid"


def test_rejects_missing_cookie_header():
    with pytest.raises(BadRequestError) as exc:
        parse_curl("curl 'https://hh.ru/' -H 'accept: */*'")
    assert exc.value.code == "hh_web_curl_no_cookie"


def test_rejects_guest_session_without_auth_cookies():
    with pytest.raises(BadRequestError) as exc:
        parse_curl("curl 'https://hh.ru/' -H 'cookie: guest_id=abc; region=1'")
    assert exc.value.code == "hh_web_curl_not_authenticated"


def test_rejects_empty_input():
    with pytest.raises(BadRequestError) as exc:
        parse_curl("   ")
    assert exc.value.code == "hh_web_curl_empty"
