"""Application service for the `applications` module - use-case orchestration.

Coordinates funnel domain rules + repositories inside a UnitOfWork
(CONVENTIONS §1). One business op = one commit. No SQL, no pure rules here.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.domain import rules
from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.applications.repository import ApplicationsRepository
from src.modules.applications.schemas import (
    ApplicationApply,
    ApplicationCreate,
    ApplicationView,
    FunnelSummary,
    StatusSyncResult,
)
from src.modules.applications.services.apply_service import ApplyService
from src.modules.applications.services.status_sync_service import StatusSyncService
from src.modules.resumes.repository import ResumesRepository

if TYPE_CHECKING:
    from collections.abc import Sequence


def _view(app: Application) -> ApplicationView:
    return ApplicationView(
        id=str(app.id),
        resume_id=str(app.resume_id),
        vacancy_ref=app.vacancy_ref,
        vacancy_title=app.vacancy_title,
        cover_letter=app.cover_letter,
        stage=app.stage,
        source=app.source,
    )


def _parse_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc


class ApplicationsService:
    """Use-cases: create / apply / list / get / transition / funnel summary.

    ``apply`` is the orchestrated end-to-end pipeline; it lives in ``ApplyService``
    (CONVENTIONS §2) and is injected so tests can substitute its collaborators.
    """

    def __init__(
        self,
        apply_service: ApplyService | None = None,
        status_sync_service: StatusSyncService | None = None,
    ) -> None:
        self._apply = apply_service or ApplyService()
        self._status_sync = status_sync_service or StatusSyncService()

    async def apply(self, owner_id: uuid.UUID, payload: ApplicationApply) -> ApplicationView:
        """Run the end-to-end apply pipeline (TZ §9): gate -> letter -> send -> funnel."""
        return await self._apply.apply(owner_id, payload)

    async def create(self, owner_id: uuid.UUID, payload: ApplicationCreate) -> ApplicationView:
        """Create an application from an owned resume + vacancy ref (TZ §5.8, §9)."""
        resume_id = _parse_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            resume = await ResumesRepository(uow.session).get_owned(resume_id, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")
            application = Application(
                owner_id=owner_id,
                resume_id=resume.id,
                vacancy_ref=payload.vacancy_ref,
                cover_letter=payload.cover_letter,
                stage=FunnelStage.DRAFT,
            )
            await ApplicationsRepository(uow.session).add(application)
            return _view(application)

    async def list_applications(
        self, owner_id: uuid.UUID, *, stage: FunnelStage | None = None
    ) -> list[ApplicationView]:
        async with UnitOfWork() as uow:
            rows: Sequence[Application] = await ApplicationsRepository(
                uow.session
            ).list_for_owner(owner_id, stage=stage)
            return [_view(a) for a in rows]

    async def get(self, owner_id: uuid.UUID, app_id: uuid.UUID) -> ApplicationView:
        async with UnitOfWork() as uow:
            return _view(await self._require(uow, app_id, owner_id))

    async def transition(
        self, owner_id: uuid.UUID, app_id: uuid.UUID, target: FunnelStage
    ) -> ApplicationView:
        """Advance an application to ``target`` if the move is legal (TZ §9.2)."""
        async with UnitOfWork() as uow:
            application = await self._require(uow, app_id, owner_id)
            rules.ensure_transition(application.stage, target)
            application.stage = target
            await uow.session.flush()
            return _view(application)

    async def sync_statuses(self, owner_id: uuid.UUID) -> StatusSyncResult:
        """Reconcile funnel stages from the platform's negotiation state (hh.ru)."""
        return await self._status_sync.sync_owner(owner_id)

    async def funnel_summary(self, owner_id: uuid.UUID) -> FunnelSummary:
        """Return counts per funnel stage, zero-filled for every stage (TZ §9.2)."""
        async with UnitOfWork() as uow:
            raw = await ApplicationsRepository(uow.session).count_by_stage(owner_id)
            counts = {stage.value: raw.get(stage.value, 0) for stage in FunnelStage}
            return FunnelSummary(counts=counts, total=sum(counts.values()))

    async def _require(
        self, uow: UnitOfWork, app_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Application:
        application = await ApplicationsRepository(uow.session).get_owned(app_id, owner_id)
        if application is None:
            raise NotFoundError("Application not found.", code="application_not_found")
        return application
