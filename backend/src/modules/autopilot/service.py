"""Autopilot application service: settings, preview, draft, send orchestration."""

from __future__ import annotations

import asyncio
import logging
import random
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.common.exceptions import AppError, BadRequestError, NotFoundError
from src.config import settings as app_config
from src.infrastructure.uow import UnitOfWork
from src.modules.applications.domain.stages import FunnelStage
from src.modules.applications.models import Application
from src.modules.applications.repository import ApplicationsRepository
from src.modules.applications.schemas import ApplicationApply
from src.modules.applications.service import ApplicationsService
from src.modules.autopilot.domain.filters import (
    drop_test_required,
    keyword_filter,
    min_score_filter,
)
from src.modules.autopilot.domain.match import algorithmic_fit
from src.modules.autopilot.domain.rules import remaining_daily_capacity, vacancy_identity
from src.modules.autopilot.domain.template import render_cover_template
from src.modules.autopilot.lock import owner_run_lock
from src.modules.autopilot.models import AutopilotSettings, AutopilotTask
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
    AutopilotTaskCreate,
    AutopilotTaskPatch,
    AutopilotTaskView,
    EngineMode,
    RunMode,
    TaskStatus,
)
from src.modules.autopilot.screening import AiVacancyScreener
from src.modules.autopilot.tailoring import TailoredResumeApplier
from src.modules.monitoring.domain.health import classify_run_status
from src.modules.monitoring.live import emit_live_event
from src.modules.monitoring.recorder import record_run
from src.modules.resumes.repository import ResumesRepository
from src.modules.search.domain.extract import resume_signals_from_meta
from src.modules.search.schemas import ScoredVacancy, SearchRequest
from src.modules.search.service import SearchService
from src.modules.sources.connectors.registry import get_connector
from src.modules.sources.source_credential import resolve_source_credential

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence

    from src.modules.autopilot.screening import VacancyScreener
    from src.modules.resumes.models import Resume
    from src.modules.search.domain.match import ResumeSignals
    from src.modules.sources.connectors.base import SourceConnector

    Pacer = Callable[[], Awaitable[None]]


DEFAULT_SOURCES = ["hh", "remoteok"]

# Description enrichment (before AI screening): a candidate below this many chars
# has no real posting text (the search list gives none), so we fetch the full
# vacancy. Bounded + lightly paced so a scan never bursts the source with reads.
_THIN_DESCRIPTION_CHARS = 80
_MAX_ENRICH = 25
_ENRICH_PACING = (0.2, 0.7)

# A scheduled scan pulls a wide, fresh pool (newest-first + pagination) so it
# keeps finding new vacancies instead of the same already-applied first page - the
# owner has applied to hundreds already, so most of a small pool is duplicates.
_CANDIDATE_POOL = 200
# The wide pool is processed in batches through the EXPENSIVE stages (description
# fetch + AI screening + apply); we stop once enough relevant vacancies are found
# to fill the daily limit, so a run never enriches/screens all 200 needlessly.
_BATCH_SIZE = 20
# PREVIEW (no sends) just displays this many of the pool.
_SCREEN_CAP = 20
# Minimum ``algorithmic_fit`` score the no-AI engine requires to apply. Tuned on
# real hh vacancies: genuine Python-backend roles score 40-80, unrelated ones 0-20,
# so 30 separates them cleanly. Keyword include/exclude is the user's primary gate.
_MIN_ALGO_SCORE = 30
# Lenient algorithmic pre-cut BEFORE the AI (screening / tailored engines): drops
# only clear wrong-specialization junk (score 0 - php/qa/аналитик/…), so the AI
# doesn't burn tokens on obvious mismatches but still judges every borderline role.
_AI_PREFILTER_SCORE = 5

# Skip reasons that are genuine failures of our system (vs. "nothing to send":
# duplicate / not_relevant / daily_limit / requires_test are NOT failures).
_FAILURE_REASONS = ("source_apply_failed", "anti_bot", "hh_web_apply_failed", "llm_unreachable")

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class TaskOverride:
    """Scopes a run to one campaign task: its platform, resume and remaining target."""

    task_id: uuid.UUID
    source: str
    resume_id: uuid.UUID
    limit: int


class AutopilotService:
    """Use-cases for user autopilot settings and manual autopilot runs."""

    def __init__(
        self,
        *,
        search_service: SearchService | None = None,
        applications_service: ApplicationsService | None = None,
        resolve_connector: Callable[[str], SourceConnector] | None = None,
        screener: VacancyScreener | None = None,
        tailoring: TailoredResumeApplier | None = None,
    ) -> None:
        self._search = search_service or SearchService()
        self._applications = applications_service or ApplicationsService()
        self._resolve_connector = resolve_connector
        self._screener = screener or AiVacancyScreener()
        self._tailoring = tailoring or TailoredResumeApplier()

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
                elif field in {
                    "resume_id",
                    "role",
                    "salary_from",
                    "location",
                    "experience",
                    "preferences",
                    "cover_template",
                    "autopilot_hh_resume_hash",
                }:
                    setattr(settings, field, None)
            await uow.session.flush()
            return _settings_view(settings)

    async def list_enabled_owners(self) -> list[uuid.UUID]:
        """Owner ids with autopilot enabled - the scheduled scan's work list."""
        async with UnitOfWork() as uow:
            return list(await AutopilotRepository(uow.session).list_enabled_owner_ids())

    async def list_active_task_owners(self) -> list[uuid.UUID]:
        """Owner ids with at least one active campaign task - for the scan."""
        async with UnitOfWork() as uow:
            return list(await AutopilotRepository(uow.session).list_active_task_owner_ids())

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
        trigger: str = "manual",
        override: TaskOverride | None = None,
    ) -> AutopilotRunResult:
        """Run the autopilot for one owner.

        SEND runs are serialised per owner (Redis lock): a manual run and the
        scheduled scan must never send concurrently for the same owner, or each
        would read the same daily-limit / dedup snapshot and double-send. Non-SEND
        modes (preview/draft) don't mutate the funnel, so they skip the lock.
        """
        if payload.mode != RunMode.SEND:
            return await self._execute_run(
                owner_id, payload, pacer=pacer, trigger=trigger, override=override
            )
        async with owner_run_lock(owner_id) as acquired:
            if not acquired:
                await emit_live_event(
                    owner_id,
                    kind="autopilot",
                    stage="skipped_locked",
                    message="Пропуск: для этого пользователя уже идёт отправка",
                    level="warn",
                )
                return AutopilotRunResult(
                    mode=payload.mode,
                    resume_id="",
                    daily_limit=0,
                    sent_today=0,
                    candidates=[],
                    applications=[],
                    skipped=[],
                )
            return await self._execute_run(
                owner_id, payload, pacer=pacer, trigger=trigger, override=override
            )

    # ── Campaign tasks ─────────────────────────────────────────────────────────

    async def create_task(
        self, owner_id: uuid.UUID, payload: AutopilotTaskCreate
    ) -> AutopilotTaskView:
        """Create a campaign: apply until ``target_count``, a resume per platform."""
        async with UnitOfWork() as uow:
            task = await AutopilotRepository(uow.session).add_task(
                AutopilotTask(
                    owner_id=owner_id,
                    name=payload.name,
                    target_count=payload.target_count,
                    sources=list(payload.sources),
                    source_resumes=dict(payload.source_resumes),
                    engine_mode=payload.engine_mode.value,
                )
            )
            await uow.session.flush()
            return _task_view(task)

    async def list_tasks(self, owner_id: uuid.UUID) -> list[AutopilotTaskView]:
        async with UnitOfWork() as uow:
            tasks = await AutopilotRepository(uow.session).list_tasks(owner_id)
            return [_task_view(t) for t in tasks]

    async def patch_task(
        self, owner_id: uuid.UUID, task_id: uuid.UUID, patch: AutopilotTaskPatch
    ) -> AutopilotTaskView:
        async with UnitOfWork() as uow:
            repo = AutopilotRepository(uow.session)
            task = await repo.get_task(task_id, owner_id)
            if task is None:
                raise NotFoundError("Задача не найдена.", code="task_not_found")
            if patch.name is not None:
                task.name = patch.name
            if patch.target_count is not None:
                task.target_count = patch.target_count
            if patch.status is not None:
                task.status = patch.status.value
                task.finished_at = datetime.now(UTC) if patch.status == TaskStatus.DONE else None
            await uow.session.flush()
            return _task_view(task)

    async def delete_task(self, owner_id: uuid.UUID, task_id: uuid.UUID) -> None:
        async with UnitOfWork() as uow:
            repo = AutopilotRepository(uow.session)
            task = await repo.get_task(task_id, owner_id)
            if task is None:
                raise NotFoundError("Задача не найдена.", code="task_not_found")
            task.soft_delete()
            await uow.session.flush()

    async def run_tasks(self, owner_id: uuid.UUID, *, pacer: Pacer | None = None) -> int:
        """Advance every active campaign task for one owner (called by the scan).

        Each task applies with its per-platform resume until its target is met,
        then flips to ``done``. Applications are attributed to the task
        (``Application.task_id``) so progress survives restarts. Returns total sent.
        """
        async with UnitOfWork() as uow:
            tasks = list(await AutopilotRepository(uow.session).list_active_tasks(owner_id))
        total_sent = 0
        for task in tasks:
            total_sent += await self._advance_task(owner_id, task, pacer=pacer)
        return total_sent

    async def _advance_task(
        self, owner_id: uuid.UUID, task: AutopilotTask, *, pacer: Pacer | None
    ) -> int:
        sent = 0
        for source in task.sources:
            resume_raw = (task.source_resumes or {}).get(source)
            remaining = task.target_count - (task.sent_count + sent)
            if remaining <= 0 or not resume_raw:
                continue
            try:
                resume_id = uuid.UUID(str(resume_raw))
            except ValueError:
                continue
            result = await self.run(
                owner_id,
                AutopilotRunRequest(mode=RunMode.SEND, limit=remaining),
                pacer=pacer,
                trigger="task",
                override=TaskOverride(
                    task_id=task.id, source=source, resume_id=resume_id, limit=remaining
                ),
            )
            app_ids = [
                uuid.UUID(a.application_id)
                for a in result.applications
                if a.application_id and a.action == "sent"
            ]
            if app_ids:
                async with UnitOfWork() as uow:
                    await AutopilotRepository(uow.session).stamp_task_applications(app_ids, task.id)
            sent += len(app_ids)
        # Persist progress + completion.
        async with UnitOfWork() as uow:
            fresh = await AutopilotRepository(uow.session).get_task(task.id, owner_id)
            if fresh is not None:
                fresh.sent_count += sent
                if fresh.sent_count >= fresh.target_count:
                    fresh.status = TaskStatus.DONE.value
                    fresh.finished_at = datetime.now(UTC)
                await uow.session.flush()
        return sent

    async def _execute_run(
        self,
        owner_id: uuid.UUID,
        payload: AutopilotRunRequest,
        *,
        pacer: Pacer | None = None,
        trigger: str = "manual",
        override: TaskOverride | None = None,
    ) -> AutopilotRunResult:
        started_at = datetime.now(UTC)
        await emit_live_event(
            owner_id,
            kind="autopilot",
            stage="started",
            message=f"Запуск автопилота: режим {payload.mode.value}",
            meta={"mode": payload.mode.value, "trigger": trigger, "limit": payload.limit},
        )
        (
            settings,
            resume_id,
            resume_content,
            resume_signals,
            resume_hh_hash,
            sent_today,
            existing_refs,
        ) = await self._run_context(
            owner_id, resume_id_override=override.resume_id if override else None
        )
        # Dedup is RESUME-SCOPED (existing_refs = only the selected resume's own
        # applications, from _run_context). We deliberately do NOT merge hh's
        # account-wide negotiations here: on hh a different resume is a different
        # "candidate" (the same vacancy accepts one response per resume), and hh's
        # chat data does not attribute a negotiation to a resume - so an
        # account-wide exclusion would wrongly block resume B for resume A's
        # responses. hh's own per-(resume, vacancy) "alreadyApplied" at apply time
        # is the correct, resume-scoped safety net for out-of-JobPilot responses.
        await emit_live_event(
            owner_id,
            kind="autopilot",
            stage="context",
            message="Контекст готов: резюме и лимиты загружены",
            meta={"resume_id": str(resume_id), "sent_today": sent_today, "daily_limit": settings.daily_limit},
        )
        candidates, skipped = await self._search_candidates(
            owner_id, settings, resume_id, mode=payload.mode, limit=payload.limit,
            sources_override=[override.source] if override else None,
        )
        await emit_live_event(
            owner_id,
            kind="autopilot",
            stage="search_done",
            message=f"Поиск вернул {len(candidates)} вакансий",
            meta={"candidates": len(candidates), "skipped": len(skipped)},
        )
        # Index every found vacancy by identity (with its URL) so the run journal
        # can show links for the kept/skipped/sent lists in the drill-down.
        found_index = {
            vacancy_identity(c.source, c.external_id): {
                "title": c.title,
                "url": c.url,
                "company": c.company,
            }
            for c in candidates
        }
        candidates, duplicate_skips = self._remove_duplicates(candidates, existing_refs)
        skipped.extend(duplicate_skips)
        if duplicate_skips:
            await emit_live_event(
                owner_id,
                kind="autopilot",
                stage="dedupe",
                message=f"Отсеяно дублей: {len(duplicate_skips)}",
                meta={"duplicates": len(duplicate_skips)},
            )
        pool = candidates  # up to _CANDIDATE_POOL fresh, non-duplicate vacancies
        searched = len(pool)
        screened_rejected = 0
        engine = _engine_mode(settings)
        capacity = remaining_daily_capacity(daily_limit=settings.daily_limit, sent_today=sent_today)
        if override is not None:
            # A campaign task never exceeds its remaining target this run.
            capacity = min(capacity, override.limit)

        if payload.mode == RunMode.PREVIEW:
            # Cheap: show a slice of the pool, no detail fetches / AI.
            candidates = pool[:_SCREEN_CAP]
            screened_kept = len(candidates)
        else:
            # Process the wide pool in batches through the expensive stages
            # (enrich + keyword/test filter + algorithmic score + AI screen), and
            # STOP once enough relevant vacancies are found to fill the daily limit
            # - so a run never enriches/screens all 200 when the first batches suffice.
            target = capacity if payload.mode == RunMode.SEND else (payload.limit or _BATCH_SIZE)
            kept: list[ScoredVacancy] = []
            remaining = list(pool)
            batch_no = 0
            while remaining and len(kept) < max(target, 1):
                batch, remaining = remaining[:_BATCH_SIZE], remaining[_BATCH_SIZE:]
                batch_no += 1
                await emit_live_event(
                    owner_id, kind="autopilot", stage="batch",
                    message=f"Батч {batch_no}: обрабатываю {len(batch)} вакансий (набрано {len(kept)}/{target})",
                    meta={"batch": batch_no, "size": len(batch), "kept": len(kept), "target": target},
                )
                await self._enrich_descriptions(owner_id, batch)
                batch, pre_skips = self._prefilter(settings, batch)
                skipped.extend(pre_skips)
                self._score_algorithmically(batch, resume_signals)
                if engine == EngineMode.ALGORITHMIC:
                    batch, rel_skips = self._score_gate(batch, _MIN_ALGO_SCORE)
                else:
                    batch, pre_cut = self._score_gate(batch, _AI_PREFILTER_SCORE)
                    batch, ai_skips = await self._screen(
                        owner_id, resume_content, batch, preferences=settings.preferences
                    )
                    rel_skips = pre_cut + ai_skips
                screened_rejected += len(rel_skips)
                skipped.extend(rel_skips)
                kept.extend(batch)
            candidates = kept
            screened_kept = len(candidates)
            await emit_live_event(
                owner_id, kind="autopilot", stage="screening_done",
                message=(
                    f"Отбор ({engine.value}): {batch_no} батч(ей), "
                    f"оставлено {screened_kept}, отклонено {screened_rejected}"
                ),
                meta={
                    "engine": engine.value, "batches": batch_no,
                    "kept": screened_kept, "rejected": screened_rejected,
                },
            )
        if payload.mode == RunMode.PREVIEW:
            applications = []
        elif payload.mode == RunMode.DRAFT:
            applications = await self._draft(owner_id, resume_id, candidates, limit=payload.limit)
        else:
            selected = candidates[: min(len(candidates), capacity)]
            limit_skips = self._daily_limit_skips(candidates[len(selected) :])
            await emit_live_event(
                owner_id,
                kind="autopilot",
                stage="send_queue",
                message=f"Очередь отправки: {len(selected)} вакансий",
                meta={"selected": len(selected), "capacity": capacity, "daily_limit_skips": len(limit_skips)},
            )
            # Mode 3 tailors + applies with the DEDICATED platform resume when set
            # (so the user's own resumes are never touched), else the selected one.
            mode3_hash = settings.autopilot_hh_resume_hash or resume_hh_hash
            applications, send_skips = await self._send(
                owner_id,
                resume_id,
                selected,
                pacer=pacer,
                cover_letter_for=self._cover_letter_builder(
                    engine, settings, owner_id, resume_content, mode3_hash
                ),
                resume_hash_override=(
                    mode3_hash if engine == EngineMode.AI_TAILORED_RESUME else None
                ),
            )
            skipped.extend(limit_skips)
            skipped.extend(send_skips)

        result = AutopilotRunResult(
            mode=payload.mode,
            resume_id=str(resume_id),
            daily_limit=settings.daily_limit,
            sent_today=sent_today,
            candidates=[_candidate_view(item) for item in candidates],
            applications=applications,
            skipped=skipped,
        )
        if payload.mode in (RunMode.SEND, RunMode.DRAFT):
            await self._record_run(
                owner_id,
                trigger=trigger,
                started_at=started_at,
                searched=searched,
                screened_kept=screened_kept,
                screened_rejected=screened_rejected,
                result=result,
                found_index=found_index,
            )
        await emit_live_event(
            owner_id,
            kind="autopilot",
            stage="finished",
            message=f"Готово: отправлено {len(applications)}, пропущено {len(skipped)}",
            meta={"sent": len(applications), "skipped": len(skipped), "mode": payload.mode.value},
        )
        return result

    @staticmethod
    async def _record_run(
        owner_id: uuid.UUID,
        *,
        trigger: str,
        started_at: datetime,
        searched: int,
        screened_kept: int,
        screened_rejected: int,
        result: AutopilotRunResult,
        found_index: dict[str, dict],
    ) -> None:
        """Journal this run for the monitoring dashboard (best-effort telemetry).

        ``breakdown`` carries per-vacancy lists WITH links so the drill-down can
        show exactly which vacancies passed AI screening, which were sent, and
        which were skipped and why - the user can click through to verify.
        """
        reasons = Counter(row.reason for row in result.skipped)
        kind = "autopilot_scan" if trigger == "beat" else "autopilot_manual"

        def _link(source: str, external_id: str) -> dict:
            info = found_index.get(vacancy_identity(source, external_id), {})
            return {
                "title": info.get("title") or external_id,
                "url": info.get("url"),
                "company": info.get("company"),
            }

        passed = [
            {"title": c.title, "url": c.url, "company": c.company, "score": c.score}
            for c in result.candidates
        ]
        sent_list = [
            _link(row.source, row.external_id)
            for row in result.applications
            if row.action == "sent"
        ]
        skipped_list = [
            {**_link(row.source, row.external_id), "reason": row.reason}
            for row in result.skipped
        ]
        # Only genuine errors count as "failed": a run that found only duplicates or
        # vacancies that require a manual test is NOT broken - status stays honest.
        genuine_failed = sum(reasons.get(r, 0) for r in _FAILURE_REASONS)
        produced = sum(1 for row in result.applications if row.action in ("sent", "drafted"))
        status = classify_run_status(
            searched=searched, sent=produced, failed=genuine_failed, error=False
        )
        await record_run(
            owner_id=owner_id,
            kind=kind,
            trigger=trigger,
            status=status,
            started_at=started_at,
            finished_at=datetime.now(UTC),
            searched=searched,
            screened_kept=screened_kept,
            screened_rejected=screened_rejected,
            sent=len(sent_list),
            skipped=len(result.skipped),
            failed=genuine_failed,
            breakdown={
                "mode": result.mode.value,
                "skip_reasons": dict(reasons),
                "passed": passed[:50],
                "sent": sent_list[:50],
                "skipped": skipped_list[:50],
            },
        )

    async def _run_context(
        self, owner_id: uuid.UUID, *, resume_id_override: uuid.UUID | None = None
    ) -> tuple[AutopilotSettings, uuid.UUID, str, ResumeSignals, str | None, int, set[str]]:
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session, owner_id)
            # A campaign task supplies its own per-platform resume.
            resume = await self._resolve_resume(
                uow.session, owner_id, resume_id_override or settings.resume_id
            )
            repo = AutopilotRepository(uow.session)
            sent_today = await repo.count_sent_today(owner_id)
            # Resume-scoped dedup: only the SELECTED resume's own applications count
            # as duplicates (a different resume is a different "candidate" on hh).
            existing_refs = await repo.list_applied_identities(owner_id, resume_id=resume.id)
            resume_content = resume.raw_text or (resume.file_ref or "")
            resume_signals = resume_signals_from_meta(resume.meta or {}, title=resume.title)
            # The selected resume's own hh hash - Mode 3 must tailor THIS resume
            # (the one apply goes out with), not the session's global default.
            sync = (resume.meta or {}).get("platform_sync") or {}
            entry = sync.get("hh_web") if isinstance(sync, dict) else None
            resume_hh_hash = str(entry.get("hash")) if isinstance(entry, dict) and entry.get("hash") else None
            return (
                settings, resume.id, resume_content, resume_signals,
                resume_hh_hash, sent_today, existing_refs,
            )

    async def _enrich_descriptions(
        self, owner_id: uuid.UUID, candidates: Sequence[ScoredVacancy]
    ) -> None:
        """Fill in real vacancy descriptions in place before AI screening.

        The hh.ru search list carries no requirement/responsibility text, so a
        candidate arrives with an almost-empty description and the AI screener
        rejects it blind. For candidates whose source connector can fetch the full
        posting, we pull it (bounded + lightly paced to stay under the anti-bot
        radar) and overwrite the description. Best-effort: any failure just leaves
        the thin description untouched.
        """
        thin = [c for c in candidates if len(c.description or "") < _THIN_DESCRIPTION_CHARS]
        if not thin:
            return
        sources = {c.source for c in thin}
        async with UnitOfWork() as uow:
            creds = {s: await resolve_source_credential(uow.session, owner_id, s) for s in sources}

        await emit_live_event(
            owner_id,
            kind="autopilot",
            stage="reading_vacancies",
            message=f"Читаю описания вакансий: {min(len(thin), _MAX_ENRICH)}",
            meta={"count": min(len(thin), _MAX_ENRICH)},
        )
        enriched = 0
        for index, candidate in enumerate(thin[:_MAX_ENRICH]):
            fetch = getattr(self._connector_or_none(candidate.source), "fetch_description", None)
            cred = creds.get(candidate.source)
            if fetch is None or cred is None:
                continue
            if index > 0:
                await asyncio.sleep(random.uniform(*_ENRICH_PACING))
            try:
                description = await fetch(candidate.external_id, credential=cred)
            except Exception:  # a single bad fetch must not abort the run
                description = None
            if description:
                candidate.description = description
                enriched += 1
        if enriched:
            logger.info("autopilot enriched %d vacancy descriptions", enriched)

    def _connector_or_none(self, source: str) -> SourceConnector | None:
        try:
            resolver = self._resolve_connector or get_connector
            return resolver(source)
        except BadRequestError:
            return None

    async def _screen(
        self,
        owner_id: uuid.UUID,
        resume_content: str,
        candidates: Sequence[ScoredVacancy],
        *,
        preferences: str | None = None,
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        """Keep only the vacancies the AI judged a real fit, re-ranked by fit score.

        If screening is unavailable (no LLM key, provider error) it must not block
        sending: fall back to the keyword ranking untouched. Vacancies the model
        rejected are reported as skips with reason ``not_relevant`` so the run log
        explains why a keyword-strong vacancy was not applied to.
        """
        if not candidates:
            return [], []
        await emit_live_event(
            owner_id,
            kind="ai",
            stage="screening_started",
            message=f"ИИ читает {len(candidates)} вакансий против резюме",
            meta={"candidates": len(candidates)},
        )
        try:
            fit_scores = await self._screener.screen(
                owner_id,
                resume_content=resume_content,
                candidates=candidates,
                preferences=preferences,
            )
        except AppError:
            await emit_live_event(
                owner_id,
                kind="ai",
                stage="screening_unavailable",
                message="ИИ-отбор недоступен, оставляю keyword ranking",
                level="warn",
            )
            return list(candidates), []

        kept: list[tuple[int, ScoredVacancy]] = []
        skips: list[AutopilotSkippedResult] = []
        for item in candidates:
            score = fit_scores.get(vacancy_identity(item.source, item.external_id))
            if score is None:
                skips.append(_skip(item.source, item.external_id, "not_relevant"))
            else:
                kept.append((score, item))
        kept.sort(key=lambda pair: -pair[0])
        await emit_live_event(
            owner_id,
            kind="ai",
            stage="screening_result",
            message=f"ИИ оставил {len(kept)} из {len(candidates)} вакансий",
            meta={"kept": len(kept), "rejected": len(skips)},
        )
        return [item for _, item in kept], skips

    @staticmethod
    def _prefilter(
        settings: AutopilotSettings, candidates: Sequence[ScoredVacancy]
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        """Keyword include/exclude + drop-test-required, before any AI (all engines)."""
        kept, kw = keyword_filter(
            candidates, settings.include_keywords, settings.exclude_keywords
        )
        kept, tests = drop_test_required(kept, settings.skip_tests)
        skips = [_skip(v.source, v.external_id, reason) for v, reason in (*kw, *tests)]
        return kept, skips

    @staticmethod
    def _score_algorithmically(
        candidates: Sequence[ScoredVacancy], resume_signals: ResumeSignals
    ) -> None:
        """Score every candidate in place by ``algorithmic_fit`` (title role signal +
        substring stack match + wrong-specialization penalty), tuned on real hh data.
        Used as the no-AI decision AND as a cheap pre-cut before the AI in every mode.
        """
        skills = list(resume_signals.skills)
        for vacancy in candidates:
            score, reasons = algorithmic_fit(
                skills, title=vacancy.title, text=vacancy.description
            )
            vacancy.score = score
            vacancy.reasons = reasons

    @staticmethod
    def _score_gate(
        candidates: Sequence[ScoredVacancy], threshold: int
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        """Keep vacancies whose algorithmic score meets ``threshold``, re-ranked."""
        ranked = sorted(candidates, key=lambda v: -v.score)
        kept, low = min_score_filter(ranked, threshold)
        return kept, [_skip(v.source, v.external_id, reason) for v, reason in low]

    def _cover_letter_builder(
        self,
        engine: EngineMode,
        settings: AutopilotSettings,
        owner_id: uuid.UUID,
        base_resume: str,
        resume_hh_hash: str | None,
    ) -> Callable[[ScoredVacancy], Awaitable[str | None]] | None:
        """Per-vacancy cover-letter source for ``_send`` (async).

        - algorithmic       -> render the template (no LLM).
        - ai_tailored_resume-> tailor + rewrite the hh resume, return a tailored letter.
        - ai_screening      -> ``None`` so the apply pipeline's LLM writes the letter.
        """
        if engine == EngineMode.ALGORITHMIC:

            async def build_template(item: ScoredVacancy) -> str | None:
                return render_cover_template(
                    settings.cover_template,
                    vacancy_title=item.title,
                    company=item.company,
                    role=settings.role,
                    skills=list(settings.stack or []),
                )

            return build_template

        if engine == EngineMode.AI_TAILORED_RESUME:
            title = settings.role or "Резюме"

            async def build_tailored(item: ScoredVacancy) -> str | None:
                return await self._tailoring.prepare_for(
                    owner_id,
                    base_resume=base_resume,
                    title=title,
                    vacancy_title=item.title,
                    vacancy_text=_vacancy_text(item),
                    resume_hash=resume_hh_hash,
                )

            return build_tailored

        return None

    async def _search_candidates(
        self,
        owner_id: uuid.UUID,
        settings: AutopilotSettings,
        resume_id: uuid.UUID,
        *,
        mode: RunMode,
        limit: int | None,
        sources_override: list[str] | None = None,
    ) -> tuple[list[ScoredVacancy], list[AutopilotSkippedResult]]:
        # A scan (limit=None) wants a wide fresh pool; a bounded request honours it.
        pool = limit if limit is not None else _CANDIDATE_POOL
        items: list[ScoredVacancy] = []
        skipped: list[AutopilotSkippedResult] = []
        # A campaign task scopes the search to ONE platform (its per-platform resume).
        for source in sources_override or settings.sources or DEFAULT_SOURCES:
            await emit_live_event(
                owner_id,
                kind="autopilot",
                stage="source_search",
                message=f"Ищу вакансии в {source}",
                meta={"source": source},
            )
            connector = self._connector_or_skip(source, skipped)
            if connector is None:
                continue
            if not connector.capabilities.can_read:
                skipped.append(_skip(source, "", "source_not_readable"))
                continue
            if mode == RunMode.SEND and not connector.capabilities.can_apply:
                skipped.append(_skip(source, "", "source_not_applyable"))
                continue
            result = await self._search.search(owner_id, self._search_request(settings, resume_id, source, pool))
            items.extend(result.items)
            await emit_live_event(
                owner_id,
                kind="autopilot",
                stage="source_result",
                message=f"{source}: получено {len(result.items)} вакансий",
                meta={"source": source, "count": len(result.items)},
            )
        items.sort(key=lambda item: (-item.score, item.source, item.external_id))
        return items[:pool], skipped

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
        # Keep the query wide: the connector uses only role + a couple stack terms
        # for the text (a long AND-query collapses hh's results). include_keywords
        # stay a precise POST-filter in ``_prefilter`` - dumping them into the query
        # would over-narrow the pool and defeat the whole point of a wide scan.
        return SearchRequest(
            resume_id=str(resume_id),
            sources=[source],
            role=settings.role,
            stack=list(settings.stack),
            salary_from=settings.salary_from,
            location=settings.location,
            experience=settings.experience,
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
        cover_letter_for: Callable[[ScoredVacancy], Awaitable[str | None]] | None = None,
        resume_hash_override: str | None = None,
    ) -> tuple[list[AutopilotApplicationResult], list[AutopilotSkippedResult]]:
        """Send each candidate, returning (sent, skipped).

        ``cover_letter_for`` supplies a precomputed cover letter per vacancy (the
        algorithmic engine's template; the tailored-resume engine also rewrites the
        hh resume as a side effect here). When it returns a non-empty string the
        apply pipeline uses it verbatim and does NOT call the LLM; when ``None`` the
        LLM writes the letter (ai_screening).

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
            cover = await cover_letter_for(item) if cover_letter_for is not None else None
            payload = ApplicationApply(
                resume_id=str(resume_id),
                source=item.source,
                vacancy_id=item.external_id,
                vacancy_title=item.title,
                vacancy_text=_vacancy_text(item),
                cover_letter=cover or None,
                resume_hash=resume_hash_override,
                auto_apply=True,
            )
            try:
                await emit_live_event(
                    owner_id,
                    kind="autopilot",
                    stage="send_started",
                    message=f"Готовлю отклик: {item.title}",
                    meta={"source": item.source, "external_id": item.external_id, "title": item.title},
                )
                view = await self._applications.apply(owner_id, payload)
            except AppError as exc:
                skips.append(_skip(item.source, item.external_id, exc.code))
                await emit_live_event(
                    owner_id,
                    kind="autopilot",
                    stage="send_skipped",
                    message=f"Пропуск: {item.title} — {exc.code}",
                    level="warn",
                    meta={"source": item.source, "external_id": item.external_id, "reason": exc.code},
                )
            else:
                sent.append(_app_result(item, view.vacancy_ref, "sent", view.id, view.stage))
                await emit_live_event(
                    owner_id,
                    kind="autopilot",
                    stage="send_done",
                    message=f"Отклик отправлен: {item.title}",
                    meta={"source": item.source, "external_id": item.external_id, "application_id": view.id},
                )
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
                daily_limit=app_config.autopilot_daily_limit_default,  # дефолт из конфига/.env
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


def _task_view(task: AutopilotTask) -> AutopilotTaskView:
    return AutopilotTaskView(
        id=str(task.id),
        name=task.name,
        target_count=task.target_count,
        sent_count=task.sent_count,
        status=TaskStatus(task.status),
        sources=list(task.sources or []),
        source_resumes=dict(task.source_resumes or {}),
        engine_mode=EngineMode(task.engine_mode),
        created_at=task.created_at.isoformat() if task.created_at else "",
        finished_at=task.finished_at.isoformat() if task.finished_at else None,
    )


def _settings_view(settings: AutopilotSettings) -> AutopilotSettingsView:
    return AutopilotSettingsView(
        enabled=settings.enabled,
        resume_id=str(settings.resume_id) if settings.resume_id else None,
        role=settings.role,
        salary_from=settings.salary_from,
        location=settings.location,
        experience=settings.experience,
        preferences=settings.preferences,
        stack=list(settings.stack or []),
        remote_only=settings.remote_only,
        daily_limit=settings.daily_limit,
        cover_tone=settings.cover_tone,
        sources=list(settings.sources or []),
        engine_mode=settings.engine_mode,
        include_keywords=list(settings.include_keywords or []),
        exclude_keywords=list(settings.exclude_keywords or []),
        skip_tests=settings.skip_tests,
        cover_template=settings.cover_template,
        autopilot_hh_resume_hash=settings.autopilot_hh_resume_hash,
        followup_enabled=settings.followup_enabled,
        followup_days=settings.followup_days,
        followup_max_attempts=settings.followup_max_attempts,
        followup_mode=settings.followup_mode,
    )


def _candidate_view(item: ScoredVacancy) -> AutopilotCandidate:
    return AutopilotCandidate(**item.model_dump())


def _engine_mode(settings: AutopilotSettings) -> EngineMode:
    """The owner's configured engine, defaulting to ai_screening on any bad value."""
    try:
        return EngineMode(settings.engine_mode)
    except ValueError:
        return EngineMode.AI_SCREENING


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
    """Vacancy context handed to the cover-letter model.

    Includes the composed description (requirements/responsibilities/conditions)
    so the letter answers *this* vacancy instead of the title alone - the whole
    point of carrying ``description`` through the pipeline.
    """
    parts: list[str] = []
    if item.company:
        parts.append(f"Компания: {item.company}")
    salary = _salary_line(item)
    if salary:
        parts.append(f"Зарплата: {salary}")
    if item.url:
        parts.append(item.url)
    if item.description:
        parts.append(f"\n{item.description}")
    return "\n".join(parts).strip() or item.title


def _salary_line(item: ScoredVacancy) -> str:
    parts: list[str] = []
    if item.salary_from:
        parts.append(f"от {item.salary_from}")
    if item.salary_to:
        parts.append(f"до {item.salary_to}")
    if parts and item.currency:
        parts.append(item.currency)
    return " ".join(parts)


def _parse_optional_uuid(value: str | None) -> uuid.UUID | None:
    if value is None:
        return None
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc
