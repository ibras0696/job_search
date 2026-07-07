"""Scenario tests for the `sources` module on a real DB (CONVENTIONS §5).

Full chain with the hh.ru HTTP mocked at the connector boundary (never the
network): a user lists registered sources, then runs a search that returns
normalised vacancies. Owner-scoped credential resolution flows through the UoW.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.common.exceptions import BadRequestError
from src.modules.auth.models import User, UserStatus
from src.modules.sources.connectors.hh import HHConnector
from src.modules.sources.source_credential import SourceCredential

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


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


async def test_list_sources_returns_capabilities(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.get("/api/v1/sources", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200, res.text
    items = res.json()["data"]
    hh = next(s for s in items if s["name"] == "hh")
    assert hh["capabilities"]["can_apply"] is True
    assert hh["capabilities"]["requires_oauth"] is True
    assert hh["onboarding"]["auth_type"] == "oauth2"
    assert "api_key" in hh["onboarding"]["required_fields"]
    assert "hh_resume_id" in hh["onboarding"]["required_fields"]


async def test_search_returns_normalised_vacancies(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    captured: dict = {}

    async def _fake_get(self, path, *, params, credential):
        captured["path"] = path
        captured["params"] = params
        captured["had_credential"] = credential is None  # anonymous search, no token stored
        assert isinstance(self, HHConnector)
        return {
            "items": [
                {
                    "id": "101",
                    "name": "Backend Engineer",
                    "employer": {"name": "Acme"},
                    "alternate_url": "https://hh.ru/vacancy/101",
                },
                {"id": "102", "name": "Platform Engineer", "employer": {}},
            ]
        }

    # Mock the hh.ru HTTP at the connector boundary - no network call (CONVENTIONS §5).
    monkeypatch.setattr("src.modules.sources.connectors.hh.HHConnector._get", _fake_get)

    res = await client.post(
        "/api/v1/sources/search",
        headers=auth,
        json={
            "source": "hh",
            "role": "Backend",
            "stack": ["Python", "FastAPI"],
            "salary_from": 200000,
            "is_remote": True,
        },
    )
    assert res.status_code == 200, res.text
    items = res.json()["data"]
    assert len(items) == 2
    assert items[0] == {
        "source": "hh",
        "external_id": "101",
        "title": "Backend Engineer",
        "company": "Acme",
        "url": "https://hh.ru/vacancy/101",
    }
    assert items[1]["company"] is None
    # The normalised query was mapped onto hh.ru search params.
    assert captured["path"] == "/vacancies"
    assert captured["params"]["text"] == "Backend Python FastAPI"
    assert captured["params"]["salary"] == 200000
    assert captured["params"]["schedule"] == "remote"


async def test_search_unknown_source_rejected(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/sources/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"source": "nope", "role": "Dev"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "unknown_source"


async def test_search_requires_auth(client):
    res = await client.post("/api/v1/sources/search", json={"source": "hh", "role": "Dev"})
    assert res.status_code == 401


async def test_hh_apply_requires_resume_id():
    connector = HHConnector()
    cred = SourceCredential(
        provider="hh",
        api_key="tok",
        base_url=None,
        payload={"api_key": "tok"},
        meta={},
    )

    with pytest.raises(BadRequestError) as exc:
        await connector.apply("123", "hello", credential=cred)

    assert exc.value.code == "hh_resume_id_missing"


async def test_hh_apply_posts_form_with_resume_id(monkeypatch):
    connector = HHConnector()
    cred = SourceCredential(
        provider="hh",
        api_key="tok",
        base_url=None,
        payload={"api_key": "tok", "hh_resume_id": "resume-42"},
        meta={},
    )
    captured: dict = {}

    async def _fake_post_form(_self, path, *, data, credential):
        captured["path"] = path
        captured["data"] = data
        captured["credential"] = credential
        return {"id": "neg-1"}

    monkeypatch.setattr("src.modules.sources.connectors.hh.HHConnector._post_form", _fake_post_form)

    result = await connector.apply("vac-1", "cover", credential=cred)

    assert result.ok is True
    assert result.external_ref == "neg-1"
    assert captured["path"] == "/negotiations"
    assert captured["data"] == {
        "vacancy_id": "vac-1",
        "resume_id": "resume-42",
        "message": "cover",
    }
    assert captured["credential"] is cred
