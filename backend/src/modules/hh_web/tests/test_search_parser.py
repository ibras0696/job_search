"""Unit tests for the pure search-results page parser (CONVENTIONS §5).

Branchy pure logic (brace-balancing over a hand-rolled JSON extraction), no DB
or network - earns its own focused unit tests.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.hh_web.domain.search_parser import extract_vacancies


def _wrap(vacancies_json: str) -> str:
    return f'<html><script>var x = {{"vacancySearchResult":{{"vacancies":{vacancies_json}}}}};</script></html>'


def test_extract_vacancies_parses_the_embedded_json():
    html = _wrap('[{"vacancyId":1,"name":"Backend"}]')
    result = extract_vacancies(html)
    assert result == [{"vacancyId": 1, "name": "Backend"}]


def test_extract_vacancies_handles_nested_brackets_and_strings():
    # A vacancy name containing literal brackets/braces must not confuse the
    # brace-balancer that finds the end of the top-level array.
    html = _wrap('[{"vacancyId":1,"name":"Backend [Team A] {urgent}"},{"vacancyId":2,"name":"Other"}]')
    result = extract_vacancies(html)
    assert len(result) == 2
    assert result[0]["name"] == "Backend [Team A] {urgent}"
    assert result[1]["vacancyId"] == 2


def test_extract_vacancies_empty_array():
    html = _wrap("[]")
    assert extract_vacancies(html) == []


def test_extract_vacancies_parses_html_escaped_state():
    # hh.ru now embeds the inline state HTML-escaped (&#34; / &quot; instead of
    # "), so the marker is invisible in the raw bytes. The parser must unescape
    # first - this was the real bug that starved the autopilot of candidates.
    raw = _wrap('[{"vacancyId":7,"name":"Backend"}]')
    escaped = raw.replace('"', "&#34;")
    result = extract_vacancies(escaped)
    assert result == [{"vacancyId": 7, "name": "Backend"}]


def test_extract_vacancies_missing_marker_raises_unparseable():
    html = "<html>Проверка браузера перед переходом на hh.ru</html>"
    with pytest.raises(BadRequestError) as exc:
        extract_vacancies(html)
    assert exc.value.code == "hh_web_search_unparseable"


def test_extract_vacancies_truncated_array_raises_unparseable():
    html = '<html><script>{"vacancySearchResult":{"vacancies":[{"vacancyId":1'
    with pytest.raises(BadRequestError) as exc:
        extract_vacancies(html)
    assert exc.value.code == "hh_web_search_unparseable"
