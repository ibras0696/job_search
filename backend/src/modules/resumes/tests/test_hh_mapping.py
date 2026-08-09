"""Unit tests for canonical meta -> hh.ru partial-save field mapping (pure)."""

from __future__ import annotations

from src.modules.resumes.domain.rules import normalize_meta
from src.modules.resumes.platforms.hh_mapping import build_resume_fields


def test_maps_title_skills_experience_education():
    meta = {
        "skills": ["Python", "python", "FastAPI"],  # dedup case-insensitively
        "experience": [
            {"title": "Backend Dev", "company": "Acme",
             "period": "2021 — 2024", "description": "FastAPI services"},
        ],
        "education": [{"school": "МГУ", "degree": "CS", "period": "2016 — 2020"}],
    }
    fields = build_resume_fields("Python Dev", meta)
    assert fields["title"] == [{"string": "Python Dev"}]
    assert fields["keySkills"] == [{"string": "Python"}, {"string": "FastAPI"}]
    exp = fields["experience"][0]
    assert exp["startDate"] == "2021-01-01"
    assert exp["endDate"] == "2024-12-01"
    assert exp["companyName"] == "Acme"
    assert exp["position"] == "Backend Dev"
    edu = fields["primaryEducation"][0]
    assert edu == {"name": "МГУ", "year": 2020, "educationLevel": "higher", "result": "CS"}


def test_skills_capped_at_30():
    meta = {"skills": [f"skill{i}" for i in range(50)]}
    assert len(build_resume_fields("t", meta)["keySkills"]) == 30


def test_present_job_has_no_end_date():
    meta = {"experience": [
        {"title": "Dev", "company": "Acme", "period": "2023 — по наст. время",
         "description": "x"},
    ]}
    exp = build_resume_fields("t", meta)["experience"][0]
    assert exp["startDate"] == "2023-01-01"
    assert "endDate" not in exp


def test_experience_missing_required_fields_is_skipped():
    meta = {"experience": [{"title": "", "company": "Acme", "period": "2020"}]}
    assert "experience" not in build_resume_fields("t", meta)


def test_empty_meta_yields_only_title():
    assert build_resume_fields("My CV", {}) == {"title": [{"string": "My CV"}]}


def test_all_skills_marked_advanced():
    fields = build_resume_fields("t", {"skills": ["Python", "FastAPI"]})
    assert fields["advancedKeySkills"] == [
        {"general": True, "name": "Python"},
        {"general": True, "name": "FastAPI"},
    ]


def test_experience_description_as_bullet_list_is_joined_not_dropped():
    """The tailoring AI often returns experience.description as a LIST of bullets;
    it must be joined into text (not dropped), so achievements reach the resume."""
    meta = normalize_meta({
        "experience": [{
            "title": "Dev", "company": "Acme", "period": "2021 — 2024",
            "description": ["Спроектировал API, 10 000+ запросов/сутки", "Ускорил выборки в 4 раза"],
        }],
    })
    desc = meta["experience"][0]["description"]
    assert "10 000+ запросов/сутки" in desc
    assert "Ускорил выборки в 4 раза" in desc
    assert "\n" in desc  # bullets on separate lines
