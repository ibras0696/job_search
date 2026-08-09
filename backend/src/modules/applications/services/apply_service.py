"""Apply pipeline - the end-to-end "otklik" use-case (TZ §9, §24, CONVENTIONS §1).

Orchestrates the full business op behind ``POST /applications/apply``:

1. Cover letter: generate via the ai layer when the owner supplied none (TZ §5.4).
2. Source apply: submit through the ``SourceConnector`` abstraction (TZ §8, §9).
3. Funnel: move ``draft -> sent`` (or ``failed``) via the existing domain rules.
4. Notify + audit: inform the owner and journal the action (TZ §13).

The orchestration is application logic: it calls the pure domain rules and the
injected collaborators in order. The collaborators are abstractions (DIP), so a
new AI provider or job source needs zero changes here, and tests substitute fakes.

Transaction boundary: steps 1-4 run inside one UnitOfWork and commit once - if the
source apply fails the connector call raises, the UoW rolls back, and no row is
left half-applied (the business op fails coherently). Step 5 (notify + audit) runs
*after* the commit: it is a side effect that must never roll back a sent
application, mirroring how ``notifications.notify`` already defers delivery.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError, ConflictError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.domain import apply_rules
from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.applications.repository import ApplicationsRepository
from src.modules.applications.schemas import ApplicationApply, ApplicationView
from src.modules.applications.services.collaborators import (
    AiCoverLetterWriter,
    ConnectorSourceApplier,
    ServiceAuditor,
    ServiceNotifier,
)
from src.modules.notifications.models import NotificationType
from src.modules.resumes.repository import ResumesRepository

if TYPE_CHECKING:
    from src.modules.applications.services.collaborators import (
        Auditor,
        CoverLetterWriter,
        Notifier,
        SourceApplier,
    )


def _view(app: Application, *, external_ref: str | None = None) -> ApplicationView:
    return ApplicationView(
        id=str(app.id),
        resume_id=str(app.resume_id),
        vacancy_ref=app.vacancy_ref,
        vacancy_title=app.vacancy_title,
        cover_letter=app.cover_letter,
        stage=app.stage,
        external_ref=external_ref,
        source=app.source,
    )


def _parse_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc


def _platform_resume_hash(resume: object, source: str) -> str | None:
    """The chosen resume's OWN hash on ``source`` (from ``meta.platform_sync``).

    Set when the resume was pulled/synced from that platform. Lets the apply go
    out with the resume's own platform identity, so two JobPilot resumes are two
    separate candidates. ``None`` -> the session's default resume id is used.
    """
    meta = getattr(resume, "meta", None) or {}
    sync = meta.get("platform_sync") if isinstance(meta, dict) else None
    entry = sync.get(source) if isinstance(sync, dict) else None
    if isinstance(entry, dict) and entry.get("hash"):
        return str(entry["hash"])
    return None


def _apply_failure_code(error: str | None) -> str:
    """Map a connector apply error to a specific, user-readable skip reason.

    A vacancy that needs a test/questionnaire is not a system failure ("requires_test");
    an anti-bot block is its own signal; everything else stays "source_apply_failed".
    """
    text = (error or "").lower()
    if "already_applied" in text or "alreadyapplied" in text:
        return "already_applied"
    if "requires_test" in text or "additional" in text or "тест" in text or "анкет" in text:
        return "requires_test"
    if "anti_bot" in text or "antibot" in text or "captcha" in text or "challenge" in text:
        return "anti_bot"
    return "source_apply_failed"


class ApplyService:
    """The orchestrated apply pipeline (TZ §9). Collaborators injected (DIP).

    Every collaborator is an abstraction with a real default that delegates to the
    existing ai / sources / notifications / compliance code. Tests pass fakes to
    substitute the LLM and the source connector at their boundaries while the DB,
    notifications and compliance run for real.
    """

    def __init__(
        self,
        *,
        cover_letter_writer: CoverLetterWriter | None = None,
        source_applier: SourceApplier | None = None,
        notifier: Notifier | None = None,
        auditor: Auditor | None = None,
    ) -> None:
        self._cover: CoverLetterWriter = cover_letter_writer or AiCoverLetterWriter()
        self._source: SourceApplier = source_applier or ConnectorSourceApplier()
        self._notifier: Notifier = notifier or ServiceNotifier()
        self._auditor: Auditor = auditor or ServiceAuditor()

    async def apply(self, owner_id: uuid.UUID, payload: ApplicationApply) -> ApplicationView:
        """Run the full apply pipeline for ``owner_id`` and return the result."""
        resume_id = _parse_uuid(payload.resume_id)
        application, external_ref = await self._run_business_op(owner_id, resume_id, payload)
        await self._announce(owner_id, application, external_ref, payload)
        return _view(application, external_ref=external_ref)

    async def _run_business_op(
        self, owner_id: uuid.UUID, resume_id: uuid.UUID, payload: ApplicationApply
    ) -> tuple[Application, str | None]:
        """Steps 1-3 in one UoW: draft, cover letter, source apply, funnel.

        A connector rejection raises ``ConflictError`` so the whole transaction
        rolls back - no application is committed for a failed send (boundary).
        """
        async with UnitOfWork() as uow:
            session = uow.session
            resume = await ResumesRepository(session).get_owned(resume_id, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")

            application = Application(
                owner_id=owner_id,
                resume_id=resume.id,
                vacancy_ref=payload.vacancy_id,
                cover_letter=payload.cover_letter,
                stage=FunnelStage.DRAFT,
                source=payload.source,
                vacancy_title=payload.vacancy_title,
            )
            apply_rules.ensure_sendable(application.stage)

            if not application.cover_letter:
                draft = await self._cover.write(
                    session,
                    owner_id,
                    resume_content=resume.raw_text or (resume.file_ref or ""),
                    vacancy_title=payload.vacancy_title,
                    vacancy_text=payload.vacancy_text,
                )
                application.cover_letter = draft.text

            result = await self._source.apply(
                session,
                owner_id,
                source=payload.source,
                vacancy_id=payload.vacancy_id,
                cover=application.cover_letter,
                resume_hash=payload.resume_hash or _platform_resume_hash(resume, payload.source),
            )
            if not result.ok:
                raise ConflictError(
                    f"Source {payload.source!r} rejected the application: "
                    f"{result.error or 'unknown error'}.",
                    code=_apply_failure_code(result.error),
                )

            application.stage = apply_rules.stage_after_apply(accepted=True)
            application.external_ref = result.external_ref
            await ApplicationsRepository(session).add(application)
            return application, result.external_ref

    async def _announce(
        self,
        owner_id: uuid.UUID,
        application: Application,
        external_ref: str | None,
        payload: ApplicationApply,
    ) -> None:
        """Step 5 (post-commit): notify the owner and journal the audit event."""
        meta = {
            "application_id": str(application.id),
            "source": payload.source,
            "vacancy_id": payload.vacancy_id,
            "external_ref": external_ref,
            "auto_apply": payload.auto_apply,
        }
        await self._notifier.notify(
            owner_id,
            NotificationType.APPLICATION_STATUS_CHANGED,
            "Application sent",
            f"Your application to {payload.vacancy_title} was sent.",
            meta,
        )
        await self._auditor.record(
            owner_id,
            "application.sent",
            "application",
            str(application.id),
            meta,
        )
