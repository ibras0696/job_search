"""Focused unit tests for the match-score domain (CONVENTIONS §5, TZ §5.7).

Pure scoring logic with many branches, so it earns its own unit tests - no DB,
no network. Covers each signal in isolation, weight composition, clamping, the
reason strings, and the normalisation/extraction helpers.
"""

from __future__ import annotations

import pytest

from src.modules.search.domain.extract import (
    resume_signals_from_meta,
    vacancy_signals_from_raw,
    vacancy_summary_from_raw,
)
from src.modules.search.domain.match import (
    build_resume_signals,
    build_vacancy_signals,
    normalize_skill,
    score_match,
    tokenize,
)


def _resume(skills=None, title="Backend Python Engineer", years=5):
    return build_resume_signals(
        skills=skills if skills is not None else ["Python", "FastAPI", "PostgreSQL"],
        title=title,
        experience_years=years,
    )


def _vacancy(skills=None, title="Python Backend Engineer", min_years=3):
    return build_vacancy_signals(
        required_skills=skills if skills is not None else ["python", "fastapi", "docker"],
        title=title,
        min_experience_years=min_years,
    )


def test_perfect_match_scores_100():
    skills = ["python", "fastapi", "docker"]
    resume = _resume(skills=skills, title="Python Backend", years=10)
    vacancy = _vacancy(skills=skills, title="Python Backend", min_years=3)
    result = score_match(resume, vacancy)
    assert result.score == 100
    assert len(result.reasons) == 3


def test_no_overlap_scores_zero():
    resume = _resume(skills=["java", "spring"], title="Java Developer", years=0)
    vacancy = _vacancy(skills=["python", "django"], title="Python Backend", min_years=4)
    result = score_match(resume, vacancy)
    assert result.score == 0


def test_partial_skill_overlap_is_proportional():
    # 2 of 4 required skills -> half of the 55-point skills weight = 27 or 28.
    resume = _resume(skills=["python", "fastapi"], title="zzz", years=0)
    vacancy = _vacancy(skills=["python", "fastapi", "go", "rust"], title="qqq", min_years=0)
    result = score_match(resume, vacancy)
    # skills: 0.5 * 55 = 27.5 ; title: 0 ; experience: full (min 0) * 15 = 15.
    assert result.score == round(27.5 + 15)


def test_vacancy_without_required_skills_is_neutral():
    resume = _resume(skills=[], title="zzz", years=0)
    vacancy = _vacancy(skills=[], title="qqq", min_years=0)
    result = score_match(resume, vacancy)
    # No skills + no title overlap + no exp requirement = full skills + full exp.
    assert result.score == 55 + 15
    assert "не указывает конкретных требований" in result.reasons[0].lower()


def test_skills_matched_against_vacancy_text_when_no_structured_list():
    # hh returns no key_skills; the resume's stack must still influence the score
    # by matching the requirement/responsibility text, not get a free full mark.
    resume = _resume(skills=["python", "fastapi", "postgresql"], title="zzz", years=0)
    strong = vacancy_signals_from_raw(
        title="qqq",
        raw={"snippet": {"requirement": "Требуется опыт Python, FastAPI и PostgreSQL"}},
    )
    weak = vacancy_signals_from_raw(
        title="qqq",
        raw={"snippet": {"requirement": "Ищем 1С-разработчика на Java и Spring"}},
    )
    strong_score = score_match(resume, strong).score
    weak_score = score_match(resume, weak).score
    assert strong_score > weak_score
    # 3/3 resume skills mentioned -> full skills (55); no title overlap; exp full
    # (vacancy has no min requirement) -> 15. Total 70.
    assert strong_score == 55 + 15
    assert "упоминает 3/3" in score_match(resume, strong).reasons[0].lower()


def test_no_structured_skills_and_no_resume_skills_stays_neutral():
    resume = _resume(skills=[], title="zzz", years=0)
    vacancy = vacancy_signals_from_raw(title="qqq", raw={"description": "any text"})
    result = score_match(resume, vacancy)
    assert "не указывает конкретных требований" in result.reasons[0].lower()


def test_title_affinity_contributes():
    resume = _resume(skills=[], title="Python Backend", years=0)
    vacancy = _vacancy(skills=[], title="Python Backend", min_years=0)
    high = score_match(resume, vacancy).score
    resume_off = _resume(skills=[], title="Frontend React", years=0)
    low = score_match(resume_off, vacancy).score
    assert high > low


@pytest.mark.parametrize(
    ("years", "min_years", "expected_exp_points"),
    [(0, 0, 15), (5, 3, 15), (3, 3, 15), (1, 4, round(0.25 * 15)), (0, 4, 0)],
)
def test_experience_component_branches(years, min_years, expected_exp_points):
    # Isolate experience: no skills required, no title overlap.
    resume = build_resume_signals(skills=[], title="aaa", experience_years=years)
    vacancy = build_vacancy_signals(
        required_skills=[], title="bbb", min_experience_years=min_years
    )
    # skills neutral (no requirements) = 55, title 0, experience as parametrised.
    result = score_match(resume, vacancy)
    assert result.score == 55 + expected_exp_points


def test_score_is_clamped_and_integer():
    resume = _resume(years=999)
    vacancy = _vacancy(min_years=1)
    result = score_match(resume, vacancy)
    assert isinstance(result.score, int)
    assert 0 <= result.score <= 100


def test_normalize_skill_is_case_and_space_insensitive():
    assert normalize_skill("  Python ") == "python"
    resume = build_resume_signals(skills=["  PyThon "], title="x", experience_years=0)
    vacancy = build_vacancy_signals(
        required_skills=["python"], title="y", min_experience_years=0
    )
    # The single required skill is fully matched despite the messy casing.
    assert score_match(resume, vacancy).reasons[0].startswith("Совпадение 1/1")


def test_tokenize_drops_stopwords():
    tokens = tokenize("The Senior Backend Engineer for Python")
    assert "python" in tokens
    assert "senior" in tokens
    assert "the" not in tokens
    assert "engineer" not in tokens  # generic role word, dropped


def test_extract_reads_nested_analysis_block():
    meta = {"analysis": {"skills": ["Python", "FastAPI"], "experience_years": 4}}
    signals = resume_signals_from_meta(meta, title="Backend Dev")
    assert "python" in signals.skills
    assert signals.experience_years == 4


def test_extract_prefers_top_level_over_nested():
    meta = {"skills": ["Go"], "analysis": {"skills": ["Python"]}}
    signals = resume_signals_from_meta(meta, title="Dev")
    assert "go" in signals.skills
    assert "python" not in signals.skills


def test_extract_handles_comma_separated_skill_string():
    meta = {"skills": "Python, FastAPI , Docker"}
    signals = resume_signals_from_meta(meta, title="Dev")
    assert {"python", "fastapi", "docker"} <= signals.skills


def test_extract_vacancy_falls_back_through_keys():
    by_stack = vacancy_signals_from_raw(title="t", raw={"stack": ["Python"]})
    assert "python" in by_stack.required_skills
    by_keywords = vacancy_signals_from_raw(title="t", raw={"keywords": ["Go"]})
    assert "go" in by_keywords.required_skills


def test_extract_coerces_bad_experience_to_zero():
    meta = {"experience_years": "not-a-number"}
    signals = resume_signals_from_meta(meta, title="Dev")
    assert signals.experience_years == 0


def test_extract_derives_experience_years_from_periods_when_absent():
    # The structured builder stores experience[] with free-text periods and no
    # explicit experience_years - derive the career span from those periods.
    meta = {
        "experience": [
            {"period": "2019 — 2021"},
            {"period": "Январь 2021 — настоящее время"},
        ]
    }
    signals = resume_signals_from_meta(meta, title="Dev")
    from datetime import UTC, datetime

    assert signals.experience_years == datetime.now(UTC).year - 2019


def test_extract_prefers_explicit_experience_years_over_derived():
    meta = {"experience_years": 8, "experience": [{"period": "2022 — 2023"}]}
    assert resume_signals_from_meta(meta, title="Dev").experience_years == 8


def test_vacancy_summary_composes_conditions_requirements_responsibilities():
    raw = {
        "workSchedule": "remote",
        "workExperience": "between3And6",
        "snippet": {
            "requirement": "Python, FastAPI, PostgreSQL",
            "responsibility": "Разработка backend-сервисов",
        },
    }
    summary = vacancy_summary_from_raw(raw)
    assert "удалённо" in summary
    assert "3-6 лет" in summary
    assert "Python, FastAPI" in summary
    assert "Разработка backend" in summary


def test_vacancy_summary_strips_html_and_tolerates_missing_fields():
    raw = {"description": "<p>Ищем <b>сеньора</b></p>"}
    summary = vacancy_summary_from_raw(raw)
    assert "<" not in summary
    assert "сеньора" in summary
    assert vacancy_summary_from_raw({}) == ""
