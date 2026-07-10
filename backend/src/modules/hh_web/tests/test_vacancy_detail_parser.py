"""Unit tests for the hh vacancy-description parser (CONVENTIONS §5).

The search list has no description, so the AI screener depends on this reading
the real posting text out of the vacancy page's embedded JSON. Pure - no I/O.
"""

from __future__ import annotations

from src.modules.hh_web.domain.vacancy_detail_parser import extract_vacancy_description

_PAGE = (
    '<html><body><script>window.__INIT__ = {"vacancyView":{"vacancyId":123,'
    '"name":"Python-разработчик",'
    '"description":"<p><strong>О нас.</strong></p> <p>Ищем Python-бэкендера. '
    'Стек: FastAPI, PostgreSQL, Celery, Docker.</p> <ul><li>REST API</li></ul>",'
    '"keySkills":{"keySkill":[{"@name":"Python"},{"@name":"FastAPI"},'
    '{"@name":"PostgreSQL"}]}}};</script></body></html>'
)


def test_extracts_clean_description_and_skills():
    text = extract_vacancy_description(_PAGE)
    assert "Python-бэкендера" in text
    assert "FastAPI, PostgreSQL, Celery, Docker" in text
    assert "<" not in text  # HTML tags stripped
    assert "Ключевые навыки: Python, FastAPI, PostgreSQL" in text


def test_strips_entity_encoded_tags_no_garbage_words():
    # hh encodes the tags inside the JSON (&lt;p&gt;&lt;strong&gt;...): the tag
    # names must NOT survive as words ("p", "strong", "li") in the AI's input.
    page = (
        '{"description":"&lt;p&gt;&lt;strong&gt;Мы MyHeat.&lt;/strong&gt;&lt;/p&gt;'
        '&lt;ul&gt;&lt;li&gt;Python и FastAPI&lt;/li&gt;&lt;/ul&gt;","keySkills":[]}'
    )
    text = extract_vacancy_description(page)
    assert "Мы MyHeat." in text
    assert "Python и FastAPI" in text
    for junk in (" p ", " strong ", " li ", " ul ", "&lt;", "<"):
        assert junk not in text


def test_missing_description_returns_empty():
    assert extract_vacancy_description("<html>no data here</html>") == ""


def test_handles_escaped_quotes_in_description():
    page = '{"description":"Нужен \\"сеньор\\" Python","keySkills":[]}'
    text = extract_vacancy_description(page)
    assert "сеньор" in text
    assert text.count('"') <= 2  # not truncated at the escaped quote
