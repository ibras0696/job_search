"""Scenario tests for autopilot campaign tasks (target N + resume per platform)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.auth.models import User, UserStatus
from src.modules.autopilot.schemas import (
    AutopilotApplicationResult,
    AutopilotRunResult,
    AutopilotTaskCreate,
    EngineMode,
    RunMode,
    TaskStatus,
)
from src.modules.autopilot.service import AutopilotService, TaskOverride

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"


async def _active_token(client, db_session, email: str) -> tuple[str, uuid.UUID]:
    await client.post("/api/v1/auth/register", json={"email": email, "password": _PASSWORD})
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    user.status = UserStatus.ACTIVE
    await db_session.commit()
    res = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": _PASSWORD, "remember": False}
    )
    return res.json()["data"]["access_token"], user.id


async def test_task_crud_via_api(client, db_session, random_email):
    token, _ = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}

    created = await client.post(
        "/api/v1/autopilot/tasks",
        headers=auth,
        json={
            "name": "Кампания Python",
            "target_count": 40,
            "sources": ["hh_web", "superjob"],
            "source_resumes": {"hh_web": str(uuid.uuid4()), "superjob": str(uuid.uuid4())},
            "engine_mode": "algorithmic",
        },
    )
    assert created.status_code == 200, created.text
    task = created.json()["data"]
    assert task["target_count"] == 40
    assert task["sent_count"] == 0
    assert task["status"] == "active"
    assert set(task["source_resumes"].keys()) == {"hh_web", "superjob"}

    listed = await client.get("/api/v1/autopilot/tasks", headers=auth)
    assert len(listed.json()["data"]) == 1

    paused = await client.patch(
        f"/api/v1/autopilot/tasks/{task['id']}", headers=auth, json={"status": "paused"}
    )
    assert paused.json()["data"]["status"] == "paused"

    deleted = await client.delete(f"/api/v1/autopilot/tasks/{task['id']}", headers=auth)
    assert deleted.status_code == 200
    assert (await client.get("/api/v1/autopilot/tasks", headers=auth)).json()["data"] == []


async def test_run_tasks_stamps_progress_and_completes(client, db_session, random_email, monkeypatch):
    """A task advances by its per-platform run, marks applications, finishes at target."""
    _, owner_id = await _active_token(client, db_session, random_email)
    from src.modules.resumes.models import Resume

    resume = Resume(owner_id=owner_id, title="CV", source_kind="text", raw_text="Python.")
    db_session.add(resume)
    await db_session.commit()
    resume_id = resume.id

    # A real sent application the mocked run will "produce".
    app = Application(
        owner_id=owner_id,
        resume_id=resume_id,
        vacancy_ref="hh_web:1:Python Dev",
        stage=FunnelStage.SENT,
        source="hh_web",
    )
    db_session.add(app)
    await db_session.commit()

    service = AutopilotService()
    task = await service.create_task(
        owner_id,
        AutopilotTaskCreate(
            name="Кампания", target_count=1, sources=["hh_web"],
            source_resumes={"hh_web": str(resume_id)}, engine_mode=EngineMode.ALGORITHMIC,
        ),
    )

    captured: dict = {}

    async def _fake_run(self, oid, payload, *, pacer=None, trigger="manual", override=None):  # noqa: ARG001
        captured["override"] = override
        return AutopilotRunResult(
            mode=RunMode.SEND, resume_id=str(resume_id), daily_limit=100, sent_today=0,
            candidates=[], skipped=[],
            applications=[
                AutopilotApplicationResult(
                    source="hh_web", external_id="1", vacancy_ref="hh_web:1:Python Dev",
                    action="sent", application_id=str(app.id),
                )
            ],
        )

    monkeypatch.setattr(AutopilotService, "run", _fake_run)

    sent = await service.run_tasks(owner_id)
    assert sent == 1
    # the run was scoped to the task's platform + per-platform resume + remaining target
    override: TaskOverride = captured["override"]
    assert override.source == "hh_web"
    assert override.resume_id == resume_id
    assert override.limit == 1

    # progress persisted + task completed + application attributed to the task
    tasks = await service.list_tasks(owner_id)
    assert tasks[0].sent_count == 1
    assert tasks[0].status == TaskStatus.DONE
    refreshed = (await db_session.execute(select(Application).where(Application.id == app.id))).scalar_one()
    await db_session.refresh(refreshed)
    assert refreshed.task_id == uuid.UUID(task.id)
