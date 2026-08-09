"""Unit tests for the SuperJob vacancy-page meta parser (salary/url/title)."""

from __future__ import annotations

from src.modules.sj_web.domain.vacancy_meta_parser import parse_vacancy_meta


def _page(og_desc: str, *, url: str = "https://www.superjob.ru/vakansii/x-1.html",
          og_title: str = "Вакансия Программист в Москве, работа в компании Acme") -> str:
    return (
        f'<meta property="og:url" content="{url}">'
        f'<meta property="og:title" content="{og_title}">'
        f'<meta property="og:description" content="{og_desc}">'
    )


def test_parses_a_salary_range():
    meta = parse_vacancy_meta(_page(
        "Вакансия Программист-стажер в компании НТЦИТ, зарплата 45 000 - 80 000 руб, опубликована 13.07.2026."
    ))
    assert (meta.salary_from, meta.salary_to, meta.currency) == (45000, 80000, "RUB")
    assert meta.title == "Программист"
    assert meta.url == "https://www.superjob.ru/vakansii/x-1.html"


def test_negotiable_salary_yields_no_numbers():
    meta = parse_vacancy_meta(_page(
        "Вакансия Инженер в компании DreamWorks, зарплата по договорённости, опубликована 13.07.2026."
    ))
    assert (meta.salary_from, meta.salary_to, meta.currency) == (None, None, None)


def test_one_sided_lower_bound():
    meta = parse_vacancy_meta(_page("... зарплата от 120 000 руб, опубликована ..."))
    assert (meta.salary_from, meta.salary_to) == (120000, None)


def test_one_sided_upper_bound():
    meta = parse_vacancy_meta(_page("... зарплата до 90 000 руб, опубликована ..."))
    assert (meta.salary_from, meta.salary_to) == (None, 90000)


def test_single_figure_is_a_lower_bound():
    meta = parse_vacancy_meta(_page("... зарплата 100 000 руб, опубликована ..."))
    assert (meta.salary_from, meta.salary_to) == (100000, None)


def test_missing_tags_do_not_crash():
    meta = parse_vacancy_meta("<html><head></head><body>no meta</body></html>")
    assert meta.url is None
    assert meta.title is None
    assert meta.salary_from is None
