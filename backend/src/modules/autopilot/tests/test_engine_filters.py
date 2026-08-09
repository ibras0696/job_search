"""Unit tests for the algorithmic engine's pure filters + template (no DB/network)."""

from __future__ import annotations

from src.modules.autopilot.domain.filters import (
    drop_test_required,
    keyword_filter,
    min_score_filter,
)
from src.modules.autopilot.domain.match import algorithmic_fit
from src.modules.autopilot.domain.template import render_cover_template
from src.modules.search.schemas import ScoredVacancy

_PY_SKILLS = ["Python", "FastAPI", "PostgreSQL", "Django Rest Framework", "REST API", "Docker"]


def _v(external_id: str, *, title: str = "", description: str = "",
       score: int = 50, test_required: bool = False) -> ScoredVacancy:
    return ScoredVacancy(
        source="hh_web", external_id=external_id, title=title, company="Acme",
        url=None, description=description, test_required=test_required,
        score=score, reasons=[],
    )


def test_keyword_exclude_drops_matching_title_or_description():
    cands = [
        _v("1", title="Python Developer", description="FastAPI backend"),
        _v("2", title="Преподаватель Python", description="обучение студентов"),
        _v("3", title="Go Developer", description="microservices"),
    ]
    kept, dropped = keyword_filter(cands, include=None, exclude=["преподаватель", "go"])
    assert {v.external_id for v in kept} == {"1"}
    assert {(v.external_id, r) for v, r in dropped} == {("2", "excluded_keyword"), ("3", "excluded_keyword")}


def test_keyword_include_requires_at_least_one_match():
    cands = [
        _v("1", title="Python Developer", description="Django"),
        _v("2", title="Java Developer", description="Spring"),
    ]
    kept, dropped = keyword_filter(cands, include=["python", "fastapi"], exclude=None)
    assert [v.external_id for v in kept] == ["1"]
    assert dropped == [(cands[1], "no_include_match")]


def test_keyword_empty_include_passes_all():
    cands = [_v("1", title="Anything")]
    kept, dropped = keyword_filter(cands, include=[], exclude=[])
    assert len(kept) == 1
    assert dropped == []


def test_drop_test_required_only_when_enabled():
    cands = [_v("1", test_required=True), _v("2", test_required=False)]
    kept, dropped = drop_test_required(cands, skip_tests=True)
    assert [v.external_id for v in kept] == ["2"]
    assert dropped == [(cands[0], "requires_test")]
    # disabled -> nothing dropped
    kept2, dropped2 = drop_test_required(cands, skip_tests=False)
    assert len(kept2) == 2
    assert dropped2 == []


def test_min_score_filter_gates_on_threshold():
    cands = [_v("1", score=70), _v("2", score=30)]
    kept, dropped = min_score_filter(cands, threshold=40)
    assert [v.external_id for v in kept] == ["1"]
    assert dropped == [(cands[1], "low_match")]


def test_algorithmic_fit_ranks_python_backend_above_other_specializations():
    """Tuned on real hh data: a Python-backend title scores well above noise."""
    strong, _ = algorithmic_fit(_PY_SKILLS, title="Python-разработчик (Backend, Middle+)",
                                text="FastAPI, PostgreSQL, Docker, REST API")
    php, _ = algorithmic_fit(_PY_SKILLS, title="Senior PHP-developer",
                             text="PHP, Laravel, MySQL, Docker, Git")
    frontend, _ = algorithmic_fit(_PY_SKILLS, title="Frontend React Developer", text="React, TS")
    assert strong >= 30
    assert php == 0  # wrong specialization in title -> hard penalty
    assert frontend == 0
    assert strong > php


def test_algorithmic_fit_matches_multiword_skills_as_substrings():
    """Multi-word skills ('Django Rest Framework', 'REST API') must match text."""
    score, reasons = algorithmic_fit(
        _PY_SKILLS, title="Backend Engineer",
        text="Требуется опыт Django Rest Framework и REST API, PostgreSQL.",
    )
    assert score >= 30
    assert any("Django Rest Framework" in r or "навыков" in r for r in reasons)


def test_algorithmic_fit_generic_dev_without_python_is_weak():
    """A generic dev title without Python/Backend and no stack scores below the bar."""
    score, _ = algorithmic_fit(_PY_SKILLS, title="Embedded-разработчик", text="C, STM32, RTOS")
    assert score < 30


def test_render_template_fills_placeholders():
    out = render_cover_template(
        "Здравствуйте! Вакансия {vacancy_title} в {company}. Стек: {skills}.",
        vacancy_title="Python Dev", company="Acme", role="backend",
        skills=["Python", "FastAPI"],
    )
    assert "Python Dev" in out
    assert "Acme" in out
    assert "Python, FastAPI" in out


def test_render_template_default_when_empty():
    out = render_cover_template(
        None, vacancy_title="Backend", company=None, role=None, skills=["Python"],
    )
    assert "Backend" in out
    assert "Python" in out
    # no leftover {company_suffix} when company is missing
    assert "{" not in out
