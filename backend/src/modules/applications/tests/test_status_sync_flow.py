"""Scenario test for funnel status sync on a real DB (TZ §18, CONVENTIONS §5).

An owner has several hh.ru applications sitting at "sent". A status sync reads
the (injected) hh chat list back and advances each stage to match the employer's
real decision - viewed, replied, rejected - while leaving untouched sends alone
and never regressing a stage. The hh chat read is injected, so no network.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import select, update

from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.applications.services.status_sync_service import StatusSyncService
from src.modules.auth.models import User, UserStatus
from src.modules.resumes.models import Resume, ResumeSourceKind

if TYPE_CHECKING:
    import uuid

pytestmark = pytest.mark.asyncio

_APPLICANT = "168285976"


def _chats_payload() -> dict:
    return {
        "chats": {
            "items": [
                {
                    "type": "NEGOTIATION",
                    "resources": {"VACANCY": ["100"]},
                    "currentParticipantId": _APPLICANT,
                    "lastMessage": {
                        "text": "К сожалению, не готовы рассмотреть.",
                        "participantId": "900",
                        "workflowTransition": {"applicantState": "DISCARD"},
                    },
                },
                {
                    "type": "NEGOTIATION",
                    "resources": {"VACANCY": ["101"]},
                    "currentParticipantId": _APPLICANT,
                    "lastMessage": {
                        "text": "Передала резюме руководителю.",
                        "participantId": "901",
                        "workflowTransition": None,
                    },
                },
                {
                    "type": "NEGOTIATION",
                    "resources": {"VACANCY": ["102"]},
                    "currentParticipantId": _APPLICANT,
                    "lastMessage": {"text": "мой отклик", "participantId": _APPLICANT},
                    "lastViewedByOpponentMessageId": 5,
                },
            ]
        }
    }


async def _active_user(db_session, email: str) -> uuid.UUID:
    user = User(email=email, password_hash="x", status=UserStatus.ACTIVE)
    db_session.add(user)
    await db_session.flush()
    return user.id


async def _seed(db_session, owner_id: uuid.UUID) -> uuid.UUID:
    resume = Resume(
        owner_id=owner_id,
        title="CV",
        source_kind=ResumeSourceKind.TEXT,
        raw_text="Python",
        is_default=True,
    )
    db_session.add(resume)
    await db_session.flush()
    # 100 -> rejected, 101 -> replied, 102 -> viewed, 103 -> untouched (no chat).
    for vacancy_ref in ("100", "101", "102", "103"):
        db_session.add(
            Application(
                owner_id=owner_id,
                resume_id=resume.id,
                vacancy_ref=vacancy_ref,
                source="hh_web",
                stage=FunnelStage.SENT,
                vacancy_title=f"Vacancy {vacancy_ref}",
            )
        )
    await db_session.commit()
    return resume.id


async def test_status_sync_advances_stages(db_session, random_email):
    owner_id = await _active_user(db_session, random_email)
    await _seed(db_session, owner_id)

    async def provider(_owner: uuid.UUID) -> dict:
        return _chats_payload()

    result = await StatusSyncService(chats_provider=provider).sync_owner(owner_id)

    assert result.connected is True
    assert result.checked == 4
    assert result.updated == 3

    rows = (
        await db_session.execute(
            select(Application.vacancy_ref, Application.stage).where(
                Application.owner_id == owner_id
            )
        )
    ).all()
    stages = dict(rows)
    assert stages["100"] == FunnelStage.REJECTED
    assert stages["101"] == FunnelStage.REPLIED
    assert stages["102"] == FunnelStage.VIEWED
    assert stages["103"] == FunnelStage.SENT  # no chat -> untouched


async def test_status_sync_never_regresses(db_session, random_email):
    owner_id = await _active_user(db_session, random_email)
    await _seed(db_session, owner_id)
    # 101 is already at REPLIED; the payload's "replied" signal must not move it,
    # and a later re-read that shows only "viewed" must not knock it back.
    await db_session.execute(
        update(Application)
        .where(Application.owner_id == owner_id, Application.vacancy_ref == "101")
        .values(stage=FunnelStage.INVITED)
    )
    await db_session.commit()

    async def provider(_owner: uuid.UUID) -> dict:
        return _chats_payload()

    await StatusSyncService(chats_provider=provider).sync_owner(owner_id)

    stage = (
        await db_session.execute(
            select(Application.stage).where(
                Application.owner_id == owner_id, Application.vacancy_ref == "101"
            )
        )
    ).scalar_one()
    assert stage == FunnelStage.INVITED  # not regressed to replied


async def test_status_sync_without_session_reports_disconnected(db_session, random_email):
    owner_id = await _active_user(db_session, random_email)
    await _seed(db_session, owner_id)
    await db_session.commit()

    # Default provider: no hh_web credential connected -> returns None -> disconnected.
    result = await StatusSyncService().sync_owner(owner_id)
    assert result.connected is False
    assert result.updated == 0
