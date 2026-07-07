"""Scenario tests for `search` on a real DB (TZ §18, CONVENTIONS §5).

End-to-end through every layer: an active user creates a resume with skills ->
POST /search -> the service fetches vacancies from a source connector (mocked at
the abstraction boundary, no HTTP) -> scores each against the resume -> returns
them ranked high-to-low by match score. Owner scoping and unknown sources are
exercised too.

The external fetch is mocked exactly where CONVENTIONS §5 says: the
``SourceConnector`` abstraction. We patch ``get_connector`` (the boundary the
service depends on) to return a stub connector - the service never knows hh.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.common.exceptions import BadRequestError
from src.modules.auth.models import User, UserStatus
from src.modules.sources.connectors.base import (
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


class _StubConnector:
    """In-memory SourceConnector stub - no network (CONVENTIONS §5)."""

    name = "stub"
    capabilities = SourceCapabilities(can_read=True, can_apply=False, requires_oauth=False)
    onboarding = SourceOnboarding(auth_type="api_key", setup_url="", docs_url="")

    def __init__(self, vacancies: list[VacancyDTO], name: str = "stub") -> None:
        self._vacancies = vacancies
        self.name = name

    async def search(self, query, *, credential):  # noqa: ARG002 - contract signature
        return self._vacancies

    async def apply(self, vacancy_id, cover, *, credential):
        raise NotImplementedError


class _ReadOnlyDeniedConnector(_StubConnector):
    capabilities = SourceCapabilities(can_read=False, can_apply=False)


class _FailingConnector(_StubConnector):
    """Simulates a source that rejects the request (e.g. hh.ru's anti-bot 403)."""

    async def search(self, query, *, credential):  # noqa: ARG002 - contract signature
        raise BadRequestError("boom", code="source_request_failed")


def _vacancies() -> list[VacancyDTO]:
    return [
        VacancyDTO(
            source="stub",
            external_id="weak",
            title="Frontend React Developer",
            company="Acme",
            url="https://example.com/weak",
            raw={"required_skills": ["react", "typescript"], "min_experience_years": 2},
        ),
        VacancyDTO(
            source="stub",
            external_id="strong",
            title="Python Backend Engineer",
            company="Globex",
            url="https://example.com/strong",
            raw={"required_skills": ["python", "fastapi"], "min_experience_years": 3},
        ),
    ]


async def _active_token(client, db_session, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD},
    )
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.ACTIVE)
    )
    await db_session.commit()
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    return res.json()["data"]["access_token"]


async def _create_resume(client, auth) -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend Python Engineer",
            "source_kind": "text",
            "raw_text": "Python, FastAPI, PostgreSQL.",
            "meta": {"skills": ["Python", "FastAPI", "PostgreSQL"], "experience_years": 6},
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def test_search_returns_vacancies_sorted_by_score(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    # Mock the external fetch at the SourceConnector abstraction boundary.
    monkeypatch.setattr(
        "src.modules.search.service.get_connector",
        lambda source: _StubConnector(_vacancies()),  # noqa: ARG005
    )

    res = await client.post(
        "/api/v1/search",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["stub"], "role": "python backend"},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["total"] == 2
    items = data["items"]
    # The python/fastapi vacancy must rank above the react one.
    assert items[0]["external_id"] == "strong"
    assert items[1]["external_id"] == "weak"
    assert items[0]["score"] > items[1]["score"]
    assert items[0]["reasons"]  # explanations present


async def test_search_merges_and_ranks_across_multiple_sources(
    client, db_session, random_email, monkeypatch
):
    """Checking two sources at once must merge their vacancies into one ranking."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    stub_a = _StubConnector(
        [
            VacancyDTO(
                source="stub_a",
                external_id="a-strong",
                title="Python Backend Engineer",
                company="Acme",
                url="https://example.com/a-strong",
                raw={"required_skills": ["python", "fastapi"], "min_experience_years": 3},
            )
        ],
        name="stub_a",
    )
    stub_b = _StubConnector(
        [
            VacancyDTO(
                source="stub_b",
                external_id="b-weak",
                title="Frontend React Developer",
                company="Globex",
                url="https://example.com/b-weak",
                raw={"required_skills": ["react", "typescript"], "min_experience_years": 2},
            )
        ],
        name="stub_b",
    )
    connectors = {"stub_a": stub_a, "stub_b": stub_b}
    monkeypatch.setattr(
        "src.modules.search.service.get_connector", lambda source: connectors[source]
    )

    res = await client.post(
        "/api/v1/search",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["stub_a", "stub_b"], "role": "python backend"},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["sources"] == ["stub_a", "stub_b"]
    assert data["total"] == 2
    items = data["items"]
    # Vacancies from both sources are present, merged and ranked by score.
    assert {i["external_id"] for i in items} == {"a-strong", "b-weak"}
    assert items[0]["external_id"] == "a-strong"
    assert items[0]["source"] == "stub_a"
    assert items[1]["source"] == "stub_b"


async def test_search_one_failing_source_does_not_lose_the_others(
    client, db_session, random_email, monkeypatch
):
    """One source erroring (e.g. hh.ru's anti-bot 403) must not wipe out the rest."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)

    connectors = {
        "good": _StubConnector(_vacancies(), name="good"),
        "bad": _FailingConnector([], name="bad"),
    }
    monkeypatch.setattr(
        "src.modules.search.service.get_connector", lambda source: connectors[source]
    )

    res = await client.post(
        "/api/v1/search",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["good", "bad"], "role": "python backend"},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    # The failing source is reported, but the working one still returned results.
    assert data["failed_sources"] == ["bad"]
    assert data["sources"] == ["good", "bad"]
    assert data["total"] == 2
    assert {i["source"] for i in data["items"]} == {"stub"}


async def test_search_unknown_resume_is_404(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    monkeypatch.setattr(
        "src.modules.search.service.get_connector",
        lambda source: _StubConnector([]),  # noqa: ARG005
    )
    res = await client.post(
        "/api/v1/search",
        headers=auth,
        json={"resume_id": "11111111-1111-1111-1111-111111111111", "sources": ["stub"]},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "resume_not_found"


async def test_search_foreign_resume_is_404(client, db_session, monkeypatch):
    token_a = await _active_token(client, db_session, "srcha@example.com")
    token_b = await _active_token(client, db_session, "srchb@example.com")
    resume_id = await _create_resume(client, {"Authorization": f"Bearer {token_a}"})
    monkeypatch.setattr(
        "src.modules.search.service.get_connector",
        lambda source: _StubConnector(_vacancies()),  # noqa: ARG005
    )
    res = await client.post(
        "/api/v1/search",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"resume_id": resume_id, "sources": ["stub"]},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "resume_not_found"


async def test_search_rejects_non_readable_source(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _create_resume(client, auth)
    monkeypatch.setattr(
        "src.modules.search.service.get_connector",
        lambda source: _ReadOnlyDeniedConnector([]),  # noqa: ARG005
    )
    res = await client.post(
        "/api/v1/search",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["stub"]},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "source_not_readable"


async def test_search_requires_auth(client):
    res = await client.post(
        "/api/v1/search",
        json={"resume_id": "x", "sources": ["stub"]},
    )
    assert res.status_code == 401
