"""Unit tests for the pure own-resumes page parser (CONVENTIONS §5).

Fixture markup mirrors the real shape captured from hh.ru: a
``data-qa="resume" data-qa-id="..." data-qa-title="..."`` marker followed
somewhere after by a ``resume-card-link-<hash>`` anchor.
"""

from __future__ import annotations

from src.modules.hh_web.domain.resume_parser import extract_resumes


def _card(resume_id: str, title: str, resume_hash: str, filler: str = "") -> str:
    return (
        f'<div data-qa="resume" data-qa-id="{resume_id}" data-qa-title="{title}">'
        f"{filler}"
        f'<a data-qa="resume-card-link-{resume_hash}" href="/resume/{resume_hash}">open</a>'
        "</div>"
    )


def test_extract_resumes_parses_id_title_and_hash():
    html = "<html><body>" + _card("281123064", "Backend-разработчик", "38c5ce08ff10c198") + "</body></html>"
    result = extract_resumes(html)
    assert result == [
        {"id": "281123064", "title": "Backend-разработчик", "hash": "38c5ce08ff10c198"}
    ]


def test_extract_resumes_handles_multiple_cards_in_order():
    html = "<html><body>" + "".join(
        [
            _card("1", "First", "aaa111"),
            _card("2", "Second", "bbb222"),
            _card("3", "Third", "ccc333"),
        ]
    ) + "</body></html>"
    result = extract_resumes(html)
    assert [r["title"] for r in result] == ["First", "Second", "Third"]
    assert [r["hash"] for r in result] == ["aaa111", "bbb222", "ccc333"]


def test_extract_resumes_skips_card_with_no_nearby_hash():
    orphan = '<div data-qa="resume" data-qa-id="9" data-qa-title="Orphan"></div>'
    real = _card("1", "Real", "aaa111")
    html = "<html><body>" + orphan + ("x" * 3000) + real + "</body></html>"
    result = extract_resumes(html)
    assert len(result) == 1
    assert result[0]["title"] == "Real"


def test_extract_resumes_empty_page_returns_empty_list():
    html = '<html><body>applicant profile, no resumes yet</body></html>'
    assert extract_resumes(html) == []


def _compact_card(resume_hash: str, title: str) -> str:
    """Mirrors the real "compact profile widget" variant - title nested and
    buried a good distance AFTER the hash link, not inline before it."""
    return (
        f'<div data-qa="resume"><a data-qa="resume-card-link-{resume_hash}" '
        f'href="/resume/{resume_hash}">'
        + ("y" * 400)
        + '<div data-qa="resume-title">'
        + ("z" * 500)
        + f'<span data-qa="cell-text-content">{title}</span></div></a></div>'
    )


def test_extract_resumes_handles_the_compact_widget_variant():
    """Real bug: hh.ru sometimes serves the profile's compact resume widget,
    where the title sits ~1000 chars after the hash link under nested
    data-qa markers instead of inline before it - the parser must still find
    it rather than falling back to the raw hash as a "title"."""
    html = "<html><body>" + _compact_card("38c5ce08ff10c198", "Начинающий специалист") + "</body></html>"
    result = extract_resumes(html)
    assert result == [
        {"id": "38c5ce08ff10c198", "title": "Начинающий специалист", "hash": "38c5ce08ff10c198"}
    ]


def test_extract_resumes_handles_mixed_variants_in_one_page():
    # Realistic separation between cards (real hh.ru wrapper markup between
    # sibling cards runs to hundreds of chars) - a tight run-together would
    # be an unrealistic fixture, not a real parser scenario.
    html = (
        "<html><body>"
        + _card("1", "Inline resume", "aaa111")
        + ("w" * 1000)
        + _compact_card("bbb222", "Compact resume")
        + "</body></html>"
    )
    result = extract_resumes(html)
    assert {r["hash"]: r["title"] for r in result} == {
        "aaa111": "Inline resume",
        "bbb222": "Compact resume",
    }
