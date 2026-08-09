"""Unit tests for the hh.ru resume-view page parser (CONVENTIONS §5).

The real page embeds the resume twice: a validation *schema*
(``"field":{"status":...}``) and the *data* (``"field":[{"string":...}]``). The
parser must read the data and ignore the schema. The fixture reproduces both.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.hh_web.domain.resume_detail_parser import extract_resume_detail

# Schema block (must be ignored) followed by the data block (must be read).
_FIXTURE = (
    '{"validation":{'
    '"title":{"status":"ok","weight":1,"parts":[{"string":{"maxlength":100}}]},'
    '"keySkills":{"status":"ok","mincount":0,"maxcount":30}'
    '},"resumeData":{'
    '"firstName":[{"string":"Ибрагим"}],"lastName":[{"string":"Готаев"}],'
    '"title":[{"string":"Python-разработчик"}],'
    '"totalExperience":[{"string":29}],'
    '"keySkills":[{"string":"Python"},{"string":"FastAPI"},{"string":"PostgreSQL"}],'
    '"experience":[{"id":1,"startDate":"2025-03-01","endDate":"2026-05-01",'
    '"companyName":"НурФинанс","position":"Backend Engineer",'
    '"description":"Разрабатывал backend на FastAPI"}],'
    '"primaryEducation":[{"name":"ЧГУ","organization":"ФМиКТ","year":"2026"}]'
    "}}"
)


def test_parser_reads_data_not_schema():
    d = extract_resume_detail(_FIXTURE)
    assert d["title"] == "Python-разработчик"
    assert d["name"] == "Ибрагим Готаев"
    assert d["skills"] == ["Python", "FastAPI", "PostgreSQL"]
    assert d["total_experience_months"] == 29
    assert len(d["experience"]) == 1
    exp = d["experience"][0]
    assert exp["company"] == "НурФинанс"
    assert exp["position"] == "Backend Engineer"
    assert exp["start_date"] == "2025-03-01"
    assert d["education"][0]["name"] == "ЧГУ"


def test_parser_reads_html_escaped_json():
    """The real page embeds the JSON HTML-escaped (``&quot;keySkills&quot;``);
    the parser must unescape first or a valid session looks like an anti-bot page."""
    import html as _html

    escaped = _html.escape(_FIXTURE, quote=True)  # " -> &quot; like the real page
    assert '"keySkills":[' not in escaped  # confirms the fixture is escaped
    d = extract_resume_detail(escaped)
    assert d["title"] == "Python-разработчик"
    assert d["skills"] == ["Python", "FastAPI", "PostgreSQL"]
    assert d["experience"][0]["company"] == "НурФинанс"


def test_parser_raises_on_page_without_resume_data():
    with pytest.raises(BadRequestError) as exc:
        extract_resume_detail("<html>Проверка браузера</html>")
    assert exc.value.code == "hh_web_resume_unparseable"
