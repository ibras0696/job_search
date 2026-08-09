"""Scenario tests for `autopilot` on a real DB."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select, update

from src.modules.ai.cover_letter import CoverLetter
from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.auth.models import User, UserStatus
from src.modules.sources.connectors.base import (
    ApplyResult,
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


class _StubConnector:
    name = "hh"
    capabilities = SourceCapabilities(can_read=True, can_apply=True, requires_oauth=False)
    onboarding = SourceOnboarding(auth_type="api_key", setup_url="", docs_url="")

    def __init__(self, vacancies: list[VacancyDTO]) -> None:
        self._vacancies = vacancies

    async def search(self, query, *, credential):  # noqa: ARG002 - contract signature
        return self._vacancies

    async def apply(self, vacancy_id, cover, *, credential):  # noqa: ARG002 - contract signature
        return ApplyResult(ok=True, external_ref=f"sent-{vacancy_id}")


def _vacancies() -> list[VacancyDTO]:
    return [
        VacancyDTO(
            source="hh",
            external_id="weak",
            title="Frontend React Developer",
            company="Acme",
            url="https://example.com/weak",
            raw={"required_skills": ["react"], "min_experience_years": 1},
        ),
        VacancyDTO(
            source="hh",
            external_id="strong",
            title="Senior Python Backend Engineer",
            company="Globex",
            url="https://example.com/strong",
            raw={"required_skills": ["python", "fastapi"], "min_experience_years": 4},
        ),
    ]


def _daily_limit_vacancies() -> list[VacancyDTO]:
    return [
        *_vacancies(),
        VacancyDTO(
            source="hh",
            external_id="mid",
            title="Python Engineer",
            company="Initech",
            url="https://example.com/mid",
            raw={"required_skills": ["python"], "min_experience_years": 2},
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


async def _resume(client, auth, *, is_default: bool = True) -> str:
    res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={
            "title": "Backend Python Engineer",
            "source_kind": "text",
            "raw_text": "Python, FastAPI, PostgreSQL.",
            "meta": {"skills": ["Python", "FastAPI"], "experience_years": 6},
            "is_default": is_default,
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["data"]["id"]


async def _credential(client, auth, *, kind: str, provider: str) -> None:
    res = await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": kind, "provider": provider, "payload": {"api_key": "tok-ABCD1234"}},
    )
    assert res.status_code == 200, res.text


def _patch_connector(monkeypatch, vacancies: list[VacancyDTO] | None = None) -> None:
    connector = _StubConnector(vacancies or _vacancies())
    monkeypatch.setattr("src.modules.autopilot.service.get_connector", lambda _source: connector)
    monkeypatch.setattr("src.modules.search.service.get_connector", lambda _source: connector)
    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.get_connector",
        lambda _source: connector,
    )
    _patch_screening(monkeypatch)


def _patch_screening(monkeypatch, *, reject_ids: set[str] | None = None) -> None:
    """Stub the AI screener at its boundary so tests never hit the LLM.

    By default every vacancy is kept (screening is a no-op filter that preserves
    the keyword ranking). Pass ``reject_ids`` (bare external_ids) to have the fake
    model drop those, exercising the "AI rejected as not relevant" path.
    """
    from src.modules.ai.vacancy_screening import ScreeningDecision, ScreeningResult

    reject = reject_ids or set()

    async def _fake_screen(*, vacancies, **_kwargs):
        selected = [
            ScreeningDecision(external_id=v.external_id, score=90, reason="fit")
            for v in vacancies
            if v.external_id.split(":", 1)[-1] not in reject
        ]
        return ScreeningResult(selected=selected, model="test-screener")

    monkeypatch.setattr("src.modules.autopilot.screening.screen_vacancies", _fake_screen)


def test_remove_duplicates_is_source_aware():
    """Same external_id from different sources is NOT a duplicate; the same
    (source, id) already applied to IS skipped."""
    from src.modules.autopilot.service import AutopilotService
    from src.modules.search.schemas import ScoredVacancy

    def _vac(source: str) -> ScoredVacancy:
        return ScoredVacancy(
            source=source, external_id="123", title="T", company=None, url=None,
            salary_from=None, salary_to=None, currency=None, score=50, reasons=[],
        )

    # Owner already applied to hh vacancy 123 (stored source-aware + raw).
    existing = {"hh:123", "123"}
    kept, skipped = AutopilotService._remove_duplicates([_vac("hh"), _vac("remoteok")], existing)

    kept_ids = {(v.source, v.external_id) for v in kept}
    skipped_reasons = {(s.source, s.reason) for s in skipped}
    assert ("remoteok", "123") in kept_ids  # different source -> not a duplicate
    assert ("hh", "duplicate") in skipped_reasons  # same source+id -> skipped
    assert ("hh", "123") not in kept_ids


async def test_settings_persist(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)

    default = await client.get("/api/v1/autopilot/settings", headers=auth)
    assert default.status_code == 200, default.text
    assert default.json()["data"]["enabled"] is False
    assert default.json()["data"]["sources"] == ["hh", "remoteok"]

    patched = await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={
            "enabled": True,
            "resume_id": resume_id,
            "role": "Backend Engineer",
            "salary_from": 300000,
            "stack": ["python", "fastapi"],
            "remote_only": True,
            "daily_limit": 3,
            "cover_tone": "brief",
            "sources": ["hh"],
            "followup_enabled": True,
            "followup_days": 4,
            "followup_max_attempts": 2,
            "followup_mode": "auto",
        },
    )
    assert patched.status_code == 200, patched.text

    loaded = await client.get("/api/v1/autopilot/settings", headers=auth)
    data = loaded.json()["data"]
    assert data["enabled"] is True
    assert data["resume_id"] == resume_id
    assert data["sources"] == ["hh"]
    assert data["cover_tone"] == "brief"
    assert data["followup_mode"] == "auto"


async def test_preview_returns_scored_candidates_without_writes(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"], "stack": ["python"]},
    )
    _patch_connector(monkeypatch)

    res = await client.post(
        "/api/v1/autopilot/run",
        headers=auth,
        json={"mode": "preview", "limit": 2},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert [item["external_id"] for item in data["candidates"]] == ["strong", "weak"]
    assert data["applications"] == []
    assert data["skipped"] == []

    listed = await client.get("/api/v1/applications", headers=auth)
    assert listed.json()["data"] == []


async def test_draft_creates_application_rows(client, db_session, random_email, monkeypatch):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"]},
    )
    _patch_connector(monkeypatch, _daily_limit_vacancies())

    res = await client.post(
        "/api/v1/autopilot/run",
        headers=auth,
        json={"mode": "draft", "limit": 1},
    )
    assert res.status_code == 200, res.text
    apps = res.json()["data"]["applications"]
    assert apps[0]["action"] == "drafted"
    assert apps[0]["vacancy_ref"] == "hh:mid"  # result carries the canonical identity
    assert apps[0]["stage"] == "draft"

    # Stored consistently with sends: bare external_id in vacancy_ref, source in
    # its own column (dedup keys on the (source, id) pair).
    listed = await client.get("/api/v1/applications?stage=draft", headers=auth)
    rows = listed.json()["data"]
    assert len(rows) == 1
    assert rows[0]["vacancy_ref"] == "mid"


async def test_send_rejected_by_source_reports_skip_not_crash(
    client, db_session, random_email, monkeypatch
):
    """A send the source rejects must surface as a skip in the result, not crash
    the whole run (skips used to be pushed into the applications list and blew up
    AutopilotRunResult validation, silently failing the scan)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"], "daily_limit": 5},
    )

    class _RejectingConnector(_StubConnector):
        async def apply(self, vacancy_id, cover, *, credential):  # noqa: ARG002
            return ApplyResult(ok=False, error="requires_test")

    connector = _RejectingConnector(_daily_limit_vacancies())
    monkeypatch.setattr("src.modules.autopilot.service.get_connector", lambda _s: connector)
    monkeypatch.setattr("src.modules.search.service.get_connector", lambda _s: connector)
    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.get_connector", lambda _s: connector
    )
    _patch_screening(monkeypatch)

    async def _fake_generate(*, vacancy_title, **_kwargs):
        return CoverLetter(text=f"Cover for {vacancy_title}", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _fake_generate
    )

    res = await client.post("/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 3})
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["applications"] == []  # nothing sent
    reasons = {row["reason"] for row in data["skipped"]}
    # The connector's "requires_test" error surfaces as a specific skip reason
    # (not the generic source_apply_failed), and the run does not crash.
    assert "requires_test" in reasons


async def test_send_skips_when_cover_letter_ai_limit_is_exhausted(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"], "daily_limit": 1},
    )

    connector = _StubConnector(_daily_limit_vacancies())
    monkeypatch.setattr("src.modules.autopilot.service.get_connector", lambda _s: connector)
    monkeypatch.setattr("src.modules.search.service.get_connector", lambda _s: connector)
    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.get_connector", lambda _s: connector
    )
    _patch_screening(monkeypatch)

    async def _ai_limit(*_args, **_kwargs):
        from src.common.exceptions import PaymentRequiredError

        raise PaymentRequiredError("Daily AI input limit reached.", code="ai_limit_input")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _ai_limit
    )

    res = await client.post("/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 1})
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["applications"] == []
    assert data["skipped"][0]["reason"] == "ai_limit_input"


async def test_send_uses_apply_pipeline_and_enforces_duplicate_and_daily_limit(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"], "daily_limit": 2},
    )

    user = (await db_session.execute(select(User).where(User.email == random_email))).scalar_one()
    db_session.add(
        Application(
            owner_id=user.id,
            resume_id=uuid.UUID(resume_id),
            vacancy_ref="hh:weak",
            stage=FunnelStage.DRAFT,
        )
    )
    db_session.add(
        Application(
            owner_id=user.id,
            resume_id=uuid.UUID(resume_id),
            vacancy_ref="already-sent",
            stage=FunnelStage.SENT,
        )
    )
    await db_session.commit()

    _patch_connector(monkeypatch, _daily_limit_vacancies())

    async def _fake_generate(
        *, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None
    ):
        assert "Python" in resume_content
        assert vacancy_title in {"Python Engineer", "Senior Python Backend Engineer"}
        # vacancy_text now carries the vacancy context (company/conditions/
        # description), not the title - the title is passed separately.
        assert "Компания" in vacancy_text
        assert provider == "anthropic"
        assert api_key
        assert base_url is None
        return CoverLetter(text=f"Cover for {vacancy_title}", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter",
        _fake_generate,
    )

    res = await client.post(
        "/api/v1/autopilot/run",
        headers=auth,
        json={"mode": "send", "limit": 3},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    actions = {(row["external_id"], row["action"]) for row in data["applications"]}
    skips = {(row["external_id"], row["reason"]) for row in data["skipped"]}
    assert ("mid", "sent") in actions
    assert ("weak", "duplicate") in skips
    assert ("strong", "daily_limit") in skips
    assert data["sent_today"] == 1

    sent = await client.get("/api/v1/applications?stage=sent", headers=auth)
    refs = {row["vacancy_ref"] for row in sent.json()["data"]}
    assert "mid" in refs
    assert "already-sent" in refs


async def test_algorithmic_engine_sends_without_calling_the_llm(
    client, db_session, random_email, monkeypatch
):
    """Engine ``algorithmic``: keyword + score gate + template letter, NO LLM.

    Patches the cover-letter LLM to raise; a successful send proves the engine
    never called it. The low-match vacancy is dropped by the score gate.
    """
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={
            "resume_id": resume_id, "sources": ["hh"], "daily_limit": 5,
            "engine_mode": "algorithmic",
            "cover_template": "Здравствуйте! Интересна вакансия {vacancy_title}.",
        },
    )
    _patch_connector(monkeypatch, _daily_limit_vacancies())

    def _boom(**_kwargs):
        raise AssertionError("algorithmic engine must not call the cover-letter LLM")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _boom
    )

    res = await client.post(
        "/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 5}
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    actions = {(row["external_id"], row["action"]) for row in data["applications"]}
    skips = {(row["external_id"], row["reason"]) for row in data["skipped"]}
    assert ("strong", "sent") in actions
    assert ("weak", "low_match") in skips  # react role gated out algorithmically


async def test_tailored_resume_engine_uses_tailored_letter(
    client, db_session, random_email, monkeypatch
):
    """Engine ``ai_tailored_resume``: the per-vacancy tailored letter is used and
    the base cover-letter LLM is NOT called (the tailoring collaborator wrote it)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={
            "resume_id": resume_id, "sources": ["hh"], "daily_limit": 5,
            "engine_mode": "ai_tailored_resume",
        },
    )
    _patch_connector(monkeypatch, _daily_limit_vacancies())

    async def _fake_prepare(self, owner_id, *, base_resume, title, vacancy_title, vacancy_text, resume_hash=None):  # noqa: ARG001
        return f"Заточенное письмо под {vacancy_title}"

    monkeypatch.setattr(
        "src.modules.autopilot.tailoring.TailoredResumeApplier.prepare_for", _fake_prepare
    )

    def _boom(**_kwargs):
        raise AssertionError("tailored engine must not call the base cover-letter LLM")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _boom
    )

    res = await client.post(
        "/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 3}
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert any(row["action"] == "sent" for row in data["applications"])
    apps = await client.get("/api/v1/applications?stage=sent", headers=auth)
    covers = [row.get("cover_letter") for row in apps.json()["data"]]
    assert any(c and "Заточенное письмо" in c for c in covers)


async def test_dedup_is_scoped_to_the_selected_resume(
    client, db_session, random_email, monkeypatch
):
    """A vacancy applied to with resume A is NOT a duplicate for resume B - each
    resume is a separate candidate on hh (the same vacancy accepts one response
    per resume)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_a = await _resume(client, auth, is_default=False)
    resume_b = await _resume(client, auth, is_default=False)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_b, "sources": ["hh"], "daily_limit": 5},
    )
    user = (await db_session.execute(select(User).where(User.email == random_email))).scalar_one()
    # resume A already responded to 'strong'.
    db_session.add(
        Application(
            owner_id=user.id,
            resume_id=uuid.UUID(resume_a),
            vacancy_ref="hh:strong",
            source="hh",
            stage=FunnelStage.SENT,
        )
    )
    await db_session.commit()

    _patch_connector(monkeypatch, _daily_limit_vacancies())

    async def _fake_generate(*, resume_content, vacancy_title, vacancy_text, provider, api_key, base_url=None):  # noqa: ARG001
        return CoverLetter(text=f"Cover {vacancy_title}", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _fake_generate
    )

    res = await client.post(
        "/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 5}
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    actions = {(row["external_id"], row["action"]) for row in data["applications"]}
    skips = {(row["external_id"], row["reason"]) for row in data["skipped"]}
    # resume B never applied to 'strong' -> it must NOT be a duplicate for B.
    assert ("strong", "duplicate") not in skips
    assert ("strong", "sent") in actions


async def test_daily_limit_counts_applications_advanced_past_sent(
    client, db_session, random_email
):
    """An application sent today and then advanced (viewed/replied) the same day
    must still count against the daily limit - counting only ``SENT`` would
    undercount and let the cap be exceeded."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "daily_limit": 5},
    )
    user = (
        await db_session.execute(select(User).where(User.email == random_email))
    ).scalar_one()
    # Two sends today that already moved on in the funnel, plus one still a draft.
    for ref, stage in (("v1", FunnelStage.VIEWED), ("v2", FunnelStage.REPLIED), ("v3", FunnelStage.DRAFT)):
        db_session.add(
            Application(
                owner_id=user.id,
                resume_id=uuid.UUID(resume_id),
                vacancy_ref=ref,
                stage=stage,
            )
        )
    await db_session.commit()

    status = await client.get("/api/v1/autopilot/status", headers=auth)
    data = status.json()["data"]
    assert data["sent_today"] == 2  # viewed + replied count; draft does not
    assert data["remaining_today"] == 3


async def test_status_and_log_reflect_real_applications(
    client, db_session, random_email, monkeypatch
):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"enabled": True, "resume_id": resume_id, "sources": ["hh"], "daily_limit": 5},
    )

    empty_status = await client.get("/api/v1/autopilot/status", headers=auth)
    assert empty_status.status_code == 200, empty_status.text
    data = empty_status.json()["data"]
    assert data["enabled"] is True
    assert data["daily_limit"] == 5
    assert data["remaining_today"] == 5
    assert data["applied_total"] == 0
    assert data["last_application_at"] is None

    empty_log = await client.get("/api/v1/autopilot/log", headers=auth)
    assert empty_log.json()["data"] == []

    _patch_connector(monkeypatch, _daily_limit_vacancies())
    await client.post("/api/v1/autopilot/run", headers=auth, json={"mode": "draft", "limit": 2})

    log = await client.get("/api/v1/autopilot/log", headers=auth)
    entries = log.json()["data"]
    assert len(entries) == 2
    assert all(entry["stage"] == "draft" for entry in entries)
    assert all(entry["created_at"] for entry in entries)

    # Drafts are not "applied", so the status counters stay at zero.
    status = await client.get("/api/v1/autopilot/status", headers=auth)
    sdata = status.json()["data"]
    assert sdata["applied_total"] == 0
    assert sdata["by_stage"]["draft"] == 2
    assert sdata["last_application_at"] is not None


async def test_scan_task_sends_for_enabled_owners(
    client, db_session, random_email, monkeypatch
):
    from src.modules.autopilot import tasks

    # Strip anti-ban delays so the scan runs instantly under test.
    monkeypatch.setattr(tasks, "APPLY_JITTER", (0.0, 0.0))
    monkeypatch.setattr(tasks, "OWNER_JITTER", (0.0, 0.0))

    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"enabled": True, "resume_id": resume_id, "sources": ["hh"], "daily_limit": 2},
    )

    _patch_connector(monkeypatch, _daily_limit_vacancies())

    async def _fake_generate(*, vacancy_title, **_kwargs):
        return CoverLetter(text=f"Cover for {vacancy_title}", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter",
        _fake_generate,
    )

    summary = await tasks._scan()
    assert summary["owners"] == 1
    assert summary["sent"] == 2  # daily_limit caps the third candidate

    status = await client.get("/api/v1/autopilot/status", headers=auth)
    assert status.json()["data"]["sent_today"] == 2

    sent = await client.get("/api/v1/applications?stage=sent", headers=auth)
    assert len(sent.json()["data"]) == 2


async def test_ai_screening_skips_vacancies_it_rejects(
    client, db_session, random_email, monkeypatch
):
    """Stage 1: a cheap algorithmic pre-cut drops clearly-off roles (frontend)
    BEFORE the AI, and the AI screener drops the borderline ones it rejects - each
    surfaces with its own reason (``low_match`` vs ``not_relevant``)."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    resume_id = await _resume(client, auth)
    await _credential(client, auth, kind="llm", provider="anthropic")
    await _credential(client, auth, kind="source", provider="hh")
    await client.patch(
        "/api/v1/autopilot/settings",
        headers=auth,
        json={"resume_id": resume_id, "sources": ["hh"], "daily_limit": 5},
    )

    connector = _StubConnector(_daily_limit_vacancies())
    monkeypatch.setattr("src.modules.autopilot.service.get_connector", lambda _s: connector)
    monkeypatch.setattr("src.modules.search.service.get_connector", lambda _s: connector)
    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.get_connector", lambda _s: connector
    )
    # The model rejects the Python role "mid" (passes the algorithmic pre-cut, but
    # the AI judges it a poor fit). "weak" (frontend) is dropped before the AI.
    _patch_screening(monkeypatch, reject_ids={"mid"})

    async def _fake_generate(*, vacancy_title, **_kwargs):
        return CoverLetter(text=f"Cover for {vacancy_title}", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _fake_generate
    )

    res = await client.post("/api/v1/autopilot/run", headers=auth, json={"mode": "send", "limit": 5})
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    sent_ids = {row["external_id"] for row in data["applications"] if row["action"] == "sent"}
    skips = {(row["external_id"], row["reason"]) for row in data["skipped"]}
    assert "mid" not in sent_ids  # AI-rejected, never sent
    assert ("mid", "not_relevant") in skips           # AI reason
    assert ("weak", "low_match") in skips             # dropped algorithmically before AI
    assert "strong" in sent_ids   # the real fit went out
