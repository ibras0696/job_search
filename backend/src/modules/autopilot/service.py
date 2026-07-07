"""Autopilot application service: settings, preview, draft, send orchestration."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from src.common.exceptions import AppError, BadRequestError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.applications.repository import ApplicationsRepository
from src.modules.applications.schemas import ApplicationApply
from src.modules.applications.service import ApplicationsService
from src.modules.autopilot.domain.rules import remaining_daily_capacity, vacancy_identity
from src.modules.autopilot.models import AutopilotSettings
from src.modules.autopilot.repository import AutopilotRepository
from src.modules.autopilot.schemas import (
    AutopilotApplicationResult,
    AutopilotCandidate,
    AutopilotLogEntry,
    AutopilotRunRequest,
    AutopilotRunResult,
    AutopilotSettingsPatch,
    AutopilotSettingsView,
    AutopilotSkippedResult,
    AutopilotStatusView,
    RunMode,
)
from src.modules.resumes.repository import ResumesRepository
from src.modules.search.schemas import ScoredVacancy, SearchRequest
from src.modules.search.service import SearchService
from src.modules.sources.connectors.registry import get_connector

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence

    from src.modules.resumes.models import Resume
    from src.modules.sources.connectors.base import SourceConnector

    Pacer = Callable[[], Awaitable[None]]


DEFAULT_SOURCES = ["hh", "remoteok"]


class AutopilotService:
    """Use-cases for user autopilot settings and manual autopilot runs."""

    def __init__(
        self,
        *,
        search_service: SearchService | None = None,
        applications_service: ApplicationsService | None = None,
        resolve_connector: Callable[[str], SourceConnector] | None = None,
    ) -> None:
        self._search = search_service or SearchService()
        self._applications = applications_service or ApplicationsService()
        self._resolve_connector = resolve_connector

    async def get_settings(self, owner_id: uuid.UUID) -> AutopilotSettingsView:
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session, owner_id)
            return _settings_view(settings)

    async def update_settings(
        self, owner_id: uuid.UUID, patch: AutopilotSettingsPatch
    ) -> AutopilotSettingsView:
        parsed_resume_id = _parse_optional_uuid(patch.resume_id)
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session, owner_id)
            if parsed_resume_id is not None:
                resume = await ResumesRepository(uow.session).get_owned(parsed_resume_id, owner_id)
                if resume is None:
                    raise NotFoundError("Resume not found.", code="resume_not_found")
            for field, value in patch.model_dump(exclude_unset=True).items():
                if field == "resume_id":
                    setattr(settings, field, parsed_resume_id)
                elif value is not None:
                    setattr(settings, field, value)
                elif field in {"resume_id", "role", "salary_from"}:
                    setattr(settings, field, None)
            await uow.session.flush()
            return _settings_view(settings)

    async def list_enabled_owners(self) -> list[uuid.UUID]:
        """Owner ids with autopilot enabled - the scheduled scan's work list."""
        async with UnitOfWork() as uow:
            return list(await AutopilotRepository(uow.session).list_enabled_owner_ids())

    async def status(self, owner_id: uuid.UUID) -> AutopilotStatusView:
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session, owner_id)
            autopilot_repo = AutopilotRepository(uow.session)
            apps_repo = ApplicationsRepository(uow.session)
            sent_today = await autopilot_repo.count_sent_today(owner_id)
            by_stage = await apps_repo.count_by_stage(owner_id)
            rows = await apps_repo.list_for_owner(owner_id)
            applied_total = sum(
                count for stage, count in by_stage.items() if stage != FunnelStage.DRAFT.value
            )
            return AutopilotStatusView(
                enabled=settings.enabled,
                daily_limit=settings.daily_limit,
                sent_today=sent_today,
                remaining_today=remaining_daily_capacity(
                    daily_limit=settings.daily_limit, sent_today=sent_today
                ),
                applied_total=applied_total,
                by_stage=by_stage,
                last_application_at=rows[0].created_at if rows else None,
            )

    async def log(self, owner_id: uuid.UUID, *, limit: int = 50) -> list[AutopilotLogEntry]:
        async with UnitOfWork() as uow:
            rows = await ApplicationsRepository(uow.session).list_for_owner(owner_id)
            return [
                AutopilotLogEntry(
                    id=str(row.id),
                    vacancy_ref=row.vacancy_ref,
                    vacancy_title=row.vacancy_title,
                    stage=row.stage,
                    external_ref=row.external_ref,
                    created_at=row.created_at,
                )
                for row in rows[:limit]
            ]

    async def run(
        self,
        owner_id: uuid.UUID,
        payload: AutopilotRunRequest,
        *,
        pacer: Pacer | None = None,
    ) -> AutopilotRunResult:
        settings, resume_id, sent_today, existing_refs = await self._run_context(owner_id)
        candidates, skipped = await self._search_candidates(
            owner_id, settings, resume_id, mode=payload.mode, limit=payload.limit
        )
        candidates, duplicate_skips = self._remove_duplicates(candidates, existing_refs)
        skipped.extend(duplicate_skips)

        capacity = remaining_daily_capacity(daily_limit=settings.daily_limit, sent_today=sent_today)
        if payload.mode == RunMode.PREVIEW:
            applications = []
        elif payload.mode == RunMode.DRAFT:
            applications = await self._draft(owner_id, resume_id, candidates, limit=payload.limit)
        else:
            selected = candidates[: min(len(candidates), capacity)]
            limit_skips = self._daily_limit_skips(candidates[len(selected) :])
            applications, send_skips = await self._send(owner_id, resume_id, selected, pacer=pacer)
            skipped.extend(limit_skips)
            skipped.extend(send_skips)

        return AutopilotRunResult(
            mode=payload.mode,
            resume_id=str(resume_id),
            daily_limit=settings.daily_limit,
            sent_today=sent_today,
            candidates=[_candidate_view(item) for item in candidates],
            applications=applications,
            skipped=skipped,
        )

    async def _run_context(
        self, owner_id: uuid.UUID
    ) -> tuple[AutopilotSettings, uuid.UUID, int, set[str]]:
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session, owner_id)
            resume = await self._resolve_resume(uow.session, owner_id, settings.resume_id)
            repo = AutopilotRepository(uow.session)
            sent_today = await repo.count_sent_today(owner_id)
            existing_refs = await repo.list_applied_identities(owner_id)
            return settings, resume.id, sent_today, existing_refs

    async def _search_candidates(
        self,
        owner_id: uuid.UUID,
        settings: AutopilotSettings,
        resume_id: uuid.UUID,
        *,
        mode: RunMode,
        limit: int | None,
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        items: list[ScoredVacancy] = []
        skipped: list[AutopilotSkippedResult] = []
        for source in settings.sources or DEFAULT_SOURCES:
            connector = self._connector_or_skip(source, skipped)
            if connector is None:
                continue
            if not connector.capabilities.can_read:
                skipped.append(_skip(source, "", "source_not_readable"))
                continue
            if mode == RunMode.SEND and not connector.capabilities.can_apply:
                skipped.append(_skip(source, "", "source_not_applyable"))
                continue
            result = await self._search.search(owner_id, self._search_request(settings, resume_id, source, limit))
            items.extend(result.items)
        items.sort(key=lambda item: (-item.score, item.source, item.external_id))
        return items[:limit] if limit is not None else items, skipped

    def _connector_or_skip(
        self, source: str, skipped: list[AutopilotSkippedResult]
    ) -> SourceConnector | None:
        try:
            resolver = self._resolve_connector or get_connector
            return resolver(source)
        except BadRequestError:
            skipped.append(_skip(source, "", "unknown_source"))
            return None

    @staticmethod
    def _search_request(
        settings: AutopilotSettings, resume_id: uuid.UUID, source: str, limit: int | None
    ) -> SearchRequest:
        return SearchRequest(
            resume_id=str(resume_id),
            sources=[source],
            role=settings.role,
            stack=list(settings.stack),
            salary_from=settings.salary_from,
            is_remote=settings.remote_only,
            limit=limit or 20,
        )

    @staticmethod
    def _remove_duplicates(
        candidates: Sequence[ScoredVacancy], existing_refs: set[str]
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        """Drop candidates already applied to, keyed by (source, external_id).

        ``existing_refs`` holds the owner's already-applied identities (source
        aware). We also add each kept candidate's identity to guard against the
        same vacancy appearing twice within one search batch.
        """
        kept: list[ScoredVacancy] = []
        skipped: list[AutopilotSkippedResult] = []
        seen = set(existing_refs)
        for item in candidates:
            key = vacancy_identity(item.source, item.external_id)
            if key in seen:
                skipped.append(_skip(item.source, item.external_id, "duplicate"))
                continue
            seen.add(key)
            kept.append(item)
        return kept, skipped

    async def _draft(
        self, owner_id: uuid.UUID, resume_id: uuid.UUID, candidates: Sequence[ScoredVacancy], *, limit: int | None
    ) -> list[AutopilotApplicationResult]:
        selected = candidates[:limit] if limit is not None else candidates
        async with UnitOfWork() as uow:
            repo = ApplicationsRepository(uow.session)
            rows: list[AutopilotApplicationResult] = []
            for item in selected:
                app = Application(
                    owner_id=owner_id,
                    resume_id=resume_id,
                    vacancy_ref=item.external_id,
                    source=item.source,
                    stage=FunnelStage.DRAFT,
                    vacancy_title=item.title,
                )
                await repo.add(app)
                vacancy_ref = vacancy_identity(item.source, item.external_id)
                rows.append(_app_result(item, vacancy_ref, "drafted", str(app.id), FunnelStage.DRAFT))
            return rows

    async def _send(
        self,
        owner_id: uuid.UUID,
        resume_id: uuid.UUID,
        candidates: Sequence[ScoredVacancy],
        *,
        pacer: Pacer | None = None,
    ) -> tuple[list[AutopilotApplicationResult], list[AutopilotSkippedResult]]:
        """Send each candidate, returning (sent, skipped).

        A send that raises an ``AppError`` (e.g. ``consent_required`` when the
        auto-apply consent is missing) is reported as a *skip* with the error
        code as the reason - it must never be mixed into the sent-applications
        list, which is typed for ``AutopilotApplicationResult`` and would fail
        validation of the run result (and, in the scheduled scan, silently
        fail the whole owner so the real reason never surfaced).
        """
        sent: list[AutopilotApplicationResult] = []
        skips: list[AutopilotSkippedResult] = []
        for index, item in enumerate(candidates):
            if pacer is not None and index > 0:
                # Anti-ban: space out sends so we never burst the source's API.
                await pacer()
            try:
                view = await self._applications.apply(
                    owner_id,
                    ApplicationApply(
                        resume_id=str(resume_id),
                        source=item.source,
                        vacancy_id=item.external_id,
                        vacancy_title=item.title,
                        vacancy_text=_vacancy_text(item),
                        auto_apply=True,
                    ),
                )
            except AppError as exc:
                skips.append(_skip(item.source, item.external_id, exc.code))
            else:
                sent.append(_app_result(item, view.vacancy_ref, "sent", view.id, view.stage))
        return sent, skips

    @staticmethod
    def _daily_limit_skips(candidates: Sequence[ScoredVacancy]) -> list[AutopilotSkippedResult]:
        return [_skip(item.source, item.external_id, "daily_limit") for item in candidates]

    async def _settings(self, session, owner_id: uuid.UUID) -> AutopilotSettings:
        repo = AutopilotRepository(session)
        settings = await repo.get_settings(owner_id)
        if settings is not None:
            return settings
        return await repo.add_settings(
            AutopilotSettings(
                owner_id=owner_id,
                enabled=False,
                stack=[],
                sources=DEFAULT_SOURCES.copy(),
            )
        )

    @staticmethod
    async def _resolve_resume(
        session, owner_id: uuid.UUID, configured_id: uuid.UUID | None
    ) -> Resume:
        repo = ResumesRepository(session)
        if configured_id is not None:
            resume = await repo.get_owned(configured_id, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")
            return resume
        rows = list(await repo.list_for_owner(owner_id))
        default = next((resume for resume in rows if resume.is_default), None)
        resume = default or (rows[0] if rows else None)
        if resume is None:
            raise NotFoundError("Resume not found.", code="resume_not_found")
        return resume


def _settings_view(settings: AutopilotSettings) -> AutopilotSettingsView:
    return AutopilotSettingsView(
        enabled=settings.enabled,
        resume_id=str(settings.resume_id) if settings.resume_id else None,
        role=settings.role,
        salary_from=settings.salary_from,
        stack=list(settings.stack or []),
        remote_only=settings.remote_only,
        daily_limit=settings.daily_limit,
        cover_tone=settings.cover_tone,
        sources=list(settings.sources or []),
        followup_enabled=settings.followup_enabled,
        followup_days=settings.followup_days,
        followup_max_attempts=settings.followup_max_attempts,
        followup_mode=settings.followup_mode,
    )


def _candidate_view(item: ScoredVacancy) -> AutopilotCandidate:
    return AutopilotCandidate(**item.model_dump())


def _skip(source: str, external_id: str, reason: str) -> AutopilotSkippedResult:
    vacancy_ref = f"{source}:{external_id}" if external_id else source
    return AutopilotSkippedResult(
        source=source,
        external_id=external_id,
        vacancy_ref=vacancy_ref,
        reason=reason,
    )


def _app_result(
    item: ScoredVacancy,
    vacancy_ref: str,
    action: str,
    application_id: str,
    stage: FunnelStage,
) -> AutopilotApplicationResult:
    return AutopilotApplicationResult(
        source=item.source,
        external_id=item.external_id,
        vacancy_ref=vacancy_ref,
        action=action,
        application_id=application_id,
        stage=stage,
    )


def _vacancy_text(item: ScoredVacancy) -> str:
    return "\n".join(part for part in (item.title, item.company, item.url) if part)


def _parse_optional_uuid(value: str | None) -> uuid.UUID | None:
    if value is None:
        return None
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc
