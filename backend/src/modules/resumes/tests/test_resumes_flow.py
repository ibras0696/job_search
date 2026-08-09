"""Scenario tests for `resumes` on a real DB (TZ §18, CONVENTIONS §5).

Full chain through every layer: an active user creates a resume -> lists it ->
analyzes it (LLM mocked at the adapter boundary, per CONVENTIONS §5) -> the
structured analysis is persisted -> soft-delete removes it from the list.
Owner scoping is checked: a second user cannot see the first user's resume.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.models import User, UserStatus
from src.modules.resumes.analyzer import ResumeAnalysis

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


async def _llm_credential(client, auth) -> None:
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={
            "kind": "llm",
            "provider": "anthropic",
            "payload": {"api_key": "sk-test-ABCDWXYZ1234"},
        },
    )
    assert res.status_code == 200, res.text


async def test_create_analyze_and_delete_resume(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)

    # Create a text resume; it is the user's only one, marked default.
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend Engineer",
            "source_kind": "text",
            "raw_text": "10 years Python, FastAPI, PostgreSQL.",
            "is_default": True,
        },
    )
    assert res.status_code == 200, res.text
    resume = res.json()["data"]
    resume_id = resume["id"]
    assert resume["is_default"] is True

    # List shows the resume.
    res = await client.get("/api/v1/resumes", headers=auth)
    assert res.status_code == 200
    assert len(res.json()["data"]) == 1

    # Analyze: mock the LLM adapter so no network call happens (CONVENTIONS §5).
    async def _fake_analyze(*, content, provider, api_key, base_url=None, **_kwargs):
        assert "Python" in content
        assert provider == "anthropic"
        assert api_key  # the resolved credential key is passed through
        assert base_url is None
        return ResumeAnalysis(
            fields={"summary": "Strong backend profile", "ats_score": 88},
            model="claude-opus-4-8",
        )

    monkeypatch.setattr("src.modules.resumes.service.analyze_resume", _fake_analyze)

    res = await client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=auth)
    assert res.status_code == 200, res.text
    analysis = res.json()["data"]
    assert analysis["model"] == "claude-opus-4-8"
    assert analysis["fields"]["ats_score"] == 88

    # The analysis is persisted into the resume's meta.
    res = await client.get(f"/api/v1/resumes/{resume_id}", headers=auth)
    assert res.json()["data"]["meta"]["analysis"]["ats_score"] == 88

    # Soft-delete removes it from the list.
    assert (await client.delete(f"/api/v1/resumes/{resume_id}", headers=auth)).status_code == 200
    assert len((await client.get("/api/v1/resumes", headers=auth)).json()["data"]) == 0


async def test_author_from_text_builds_canonical_resume(
    client, db_session, random_email, monkeypatch
):
    """Free text -> AI -> structured meta + rendered raw_text on a default resume,
    so scoring (skills/experience_years) and letters (raw_text) get real content."""
    from src.modules.resumes.resume_author import AuthoredResume

    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _llm_credential(client, auth)

    async def _fake_structure(*, free_text, provider, api_key, **_kwargs):
        assert "Python" in free_text
        assert provider == "anthropic"
        assert api_key
        return AuthoredResume(
            model="claude-opus-4-8",
            fields={
                "role": "Backend Python Developer",
                "summary": "5 лет на бэкенде",
                "skills": ["Python", "FastAPI", "PostgreSQL"],
                "experience": [
                    {"title": "Backend Dev", "company": "Acme", "period": "2019 — 2024",
                     "description": "Сервисы на FastAPI"}
                ],
                "education": [{"school": "МГУ", "degree": "ВМК", "period": "2014 — 2018"}],
                "experience_years": 5,
                "contacts": {"name": "Иван", "email": "i@x.ru"},
            },
        )

    monkeypatch.setattr("src.modules.resumes.service.structure_resume", _fake_structure)

    res = await client.post(
        "/api/v1/resumes/author",
        headers=auth,
        json={"free_text": "Я Python-разработчик, 5 лет опыта, FastAPI, PostgreSQL."},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["is_default"] is True
    assert data["source_kind"] == "text"
    # Structured fields land in meta (what scoring reads).
    assert data["meta"]["skills"] == ["Python", "FastAPI", "PostgreSQL"]
    assert data["meta"]["experience_years"] == 5
    assert data["meta"]["experience"][0]["company"] == "Acme"
    assert data["meta"]["experience"][0]["id"]  # stable id assigned for the UI
    # raw_text (what the cover letter reads) is rendered from the structure.
    assert "Навыки: Python, FastAPI, PostgreSQL" in data["raw_text"]
    assert "Backend Dev / Acme" in data["raw_text"]


_HH_CURL = (
    "curl 'https://hh.ru/' "
    "-H 'cookie: hhtoken=tok-1; hhrole=anonymous; hhuid=uid-1; _xsrf=xsrf-1' "
    "-H 'user-agent: TestAgent/1.0'"
)
_HH_RESUME_HTML = (
    '{"schema":{"title":{"status":"ok","parts":[{"string":{}}]}},"data":{'
    '"firstName":[{"string":"Иван"}],"lastName":[{"string":"Петров"}],'
    '"title":[{"string":"Python-разработчик"}],"totalExperience":[{"string":24}],'
    '"keySkills":[{"string":"Python"},{"string":"FastAPI"}],'
    '"experience":[{"id":1,"startDate":"2024-01-01","endDate":"2026-01-01",'
    '"companyName":"Acme","position":"Backend Engineer","description":"FastAPI сервисы"}],'
    '"primaryEducation":[]}}'
)


async def test_pull_and_import_hh_resume_into_canonical(
    client, db_session, random_email, monkeypatch
):
    """Connect an hh.ru session -> Pull shows the platform resume -> Import writes
    it into the canonical resume (skills/experience -> meta, rendered raw_text)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _HH_CURL, "hh_resume_id": "abc123hash"},
        headers=auth,
    )

    async def _fake_detail(self, resume_hash):  # noqa: ARG001 - bound as HhWebClient method
        assert resume_hash == "abc123hash"
        return _HH_RESUME_HTML

    monkeypatch.setattr(
        "src.modules.hh_web.client.HhWebClient.get_resume_detail", _fake_detail
    )

    # Platforms list marks hh_web connected + writable.
    platforms = await client.get("/api/v1/resumes/platforms", headers=auth)
    hh = next(p for p in platforms.json()["data"] if p["name"] == "hh_web")
    assert hh["connected"] is True
    assert hh["can_write"] is True

    # Pull returns the normalised platform resume.
    pulled = await client.post("/api/v1/resumes/platforms/hh_web/pull", headers=auth)
    assert pulled.status_code == 200, pulled.text
    pdata = pulled.json()["data"]
    assert pdata["title"] == "Python-разработчик"
    assert pdata["skills"] == ["Python", "FastAPI"]
    assert pdata["experience_years"] == 2  # 24 months
    assert pdata["experience"][0]["company"] == "Acme"

    # Import writes it into the canonical (default) resume.
    imported = await client.post(
        "/api/v1/resumes/platforms/hh_web/import", json={}, headers=auth
    )
    assert imported.status_code == 200, imported.text
    idata = imported.json()["data"]
    assert idata["is_default"] is True
    assert idata["meta"]["skills"] == ["Python", "FastAPI"]
    assert idata["meta"]["experience_years"] == 2
    assert idata["meta"]["platform_sync"]["hh_web"]["hash"] == "abc123hash"
    assert "Backend Engineer / Acme" in idata["raw_text"]


async def test_push_canonical_resume_to_platform(
    client, db_session, random_email, monkeypatch
):
    """Push writes the canonical resume onto the platform (hh write mocked)."""
    from src.modules.resumes.platforms.base import WriteResult

    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/hh-web/session",
        json={"raw": _HH_CURL, "hh_resume_id": "abc123hash"},
        headers=auth,
    )
    # A canonical resume to push.
    await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "Python Dev", "source_kind": "text", "raw_text": "Python.",
              "is_default": True},
    )

    captured = {}

    async def _fake_write(self, *, credential, title, meta, resume_hash=None):  # noqa: ARG001
        captured["title"] = title
        captured["resume_hash"] = resume_hash
        return WriteResult(ok=True, detail="Черновик создан")

    monkeypatch.setattr(
        "src.modules.resumes.platforms.hh.HhResumePlatform.write_resume", _fake_write
    )

    res = await client.post(
        "/api/v1/resumes/platforms/hh_web/push", json={}, headers=auth
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["ok"] is True
    assert captured["title"] == "Python Dev"


async def test_analyze_without_llm_credential_fails(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    create = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "Some experience."},
    )
    resume_id = create.json()["data"]["id"]
    res = await client.post(f"/api/v1/resumes/{resume_id}/analyze", headers=auth)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "llm_credential_missing"


async def test_text_resume_requires_raw_text(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    res = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "CV", "source_kind": "text"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "missing_raw_text"


async def test_owner_scoping_hides_other_users_resume(client, db_session):
    token_a = await _active_token(client, db_session, "owner_a@example.com")
    token_b = await _active_token(client, db_session, "owner_b@example.com")
    create = await client.post(
        "/api/v1/resumes",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "A's CV", "source_kind": "text", "raw_text": "private"},
    )
    resume_id = create.json()["data"]["id"]
    res = await client.get(
        f"/api/v1/resumes/{resume_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res.status_code == 404


async def test_resumes_require_auth(client):
    assert (await client.get("/api/v1/resumes")).status_code == 401
