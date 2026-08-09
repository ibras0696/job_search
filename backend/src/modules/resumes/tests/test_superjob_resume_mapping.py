"""Unit tests for the SuperJob resume mapping (canonical <-> jsapi3)."""

from __future__ import annotations

from src.modules.resumes.platforms.superjob_mapping import (
    build_education_included,
    build_experience_included,
    build_professional_skills_included,
    resume_to_canonical,
)


def test_resume_to_canonical_reads_position_and_experience():
    payload = {
        "data": {
            "attributes": {"position": "Backend-разработчик (Python)", "skills": "Python, FastAPI"},
            "relationships": {"experience": {"data": [{"id": "e1", "type": "resumeExperience"}]}},
        },
        "included": [
            {
                "type": "resumeExperience",
                "id": "e1",
                "attributes": {
                    "position": "Python-разработчик",
                    "dateStart": "2023-01",
                    "dateEnd": None,
                    "responsibility": "Backend на Python",
                },
                "relationships": {"resumeCompany": {"data": {"id": "c1", "type": "resumeExperienceCompany"}}},
            },
            {"type": "resumeExperienceCompany", "id": "c1", "attributes": {"title": "НурФинанс"}},
        ],
    }
    fields = resume_to_canonical(payload)
    assert fields["role"] == "Backend-разработчик (Python)"
    assert fields["skills"] == ["Python", "FastAPI"]
    exp = fields["experience"][0]
    assert exp["title"] == "Python-разработчик"
    assert exp["company"] == "НурФинанс"
    assert exp["period"] == "2023 — по наст. время"
    assert exp["description"] == "Backend на Python"


def test_build_experience_included_shape_has_no_readonly_stillworking():
    meta = {
        "experience": [
            {"title": "Backend Engineer", "company": "It grows", "period": "2022 — 2024", "description": "API"},
        ]
    }
    refs, included = build_experience_included(meta)
    assert len(refs) == 1
    exp = next(r for r in included if r["type"] == "resumeExperience")
    company = next(r for r in included if r["type"] == "resumeExperienceCompany")
    # stillWorking is read-only on SuperJob - must NOT be sent (else 400).
    assert "stillWorking" not in exp["attributes"]
    assert exp["attributes"]["dateStart"] == "2022-01"
    assert exp["attributes"]["dateEnd"] == "2024-12"
    assert exp["attributes"]["position"] == "Backend Engineer"
    assert company["attributes"]["title"] == "It grows"
    # the experience references its company by id
    assert exp["relationships"]["resumeCompany"]["data"]["id"] == company["id"]


def test_build_experience_open_ended_period_has_null_end():
    meta = {"experience": [{"title": "Dev", "company": "X", "period": "2024 — по наст. время"}]}
    _, included = build_experience_included(meta)
    exp = next(r for r in included if r["type"] == "resumeExperience")
    assert exp["attributes"]["dateStart"] == "2024-01"
    assert exp["attributes"]["dateEnd"] is None


def test_build_experience_skips_incomplete_rows():
    meta = {"experience": [{"title": "", "company": "X"}, {"title": "Dev"}]}
    refs, _ = build_experience_included(meta)
    assert refs == []


def test_build_education_links_level_detail_and_institute():
    refs, included = build_education_included(
        [{"year": 2026, "faculty": "Матфак", "specialty": "", "institute_id": "742"}]
    )
    assert len(refs) == 1
    edu = next(r for r in included if r["type"] == "resumeEducation")
    detail = next(r for r in included if r["type"] == "resumeEducationDetail")
    # education -> level + detail; catalog entities included with empty attributes
    assert edu["relationships"]["level"]["data"]["type"] == "educationLevelDictionary"
    assert detail["attributes"]["yearEnd"] == 2026
    assert detail["attributes"]["faculty"] == "Матфак"
    assert detail["relationships"]["institute"]["data"]["id"] == "742"
    inst = next(r for r in included if r["type"] == "institute")
    assert inst["attributes"] == {}  # a catalog entity is referenced, not modified


def test_build_education_without_institute_or_year():
    refs, included = build_education_included([{"faculty": "Физфак", "specialty": ""}])
    detail = next(r for r in included if r["type"] == "resumeEducationDetail")
    assert "yearEnd" not in detail["attributes"]
    assert "relationships" not in detail  # no institute
    assert len(refs) == 1


def test_build_professional_skills_wraps_catalog_ids():
    refs, included = build_professional_skills_included([("390", "Python"), ("187", "SQL")])
    assert len(refs) == 2
    wrappers = [r for r in included if r["type"] == "resumeProfessionalSkill"]
    catalog = [r for r in included if r["type"] == "professionalSkill"]
    assert {c["attributes"]["name"] for c in catalog} == {"Python", "SQL"}
    # each wrapper links to a catalog skill by id
    linked = {w["relationships"]["skill"]["data"]["id"] for w in wrappers}
    assert linked == {"390", "187"}
    # wrapper ids are referenced from the relationship data
    assert {r["id"] for r in refs} == {w["id"] for w in wrappers}
