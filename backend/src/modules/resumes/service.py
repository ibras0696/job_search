"""Application service for the `resumes` module - use-case orchestration.

Coordinates domain rules, the repository and the analyzer adapter inside a
UnitOfWork (CONVENTIONS §1). One business op = one commit. No SQL, no pure rules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.ai.usage import TASK_RESUME_ANALYZE, TASK_RESUME_STRUCTURE, track_ai_usage
from src.modules.resumes.analyzer import analyze_resume
from src.modules.resumes.domain import rules
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.models import Resume, ResumeSourceKind
from src.modules.resumes.platforms.registry import all_resume_platforms, get_resume_platform
from src.modules.resumes.repository import ResumesRepository
from src.modules.resumes.resume_author import structure_resume
from src.modules.resumes.schemas import (
    PlatformPushResult,
    PlatformResumeRefView,
    PlatformResumeView,
    PlatformSyncRequest,
    ResumeAnalysisResult,
    ResumeAuthorRequest,
    ResumeCreate,
    ResumePlatformStatus,
    ResumeUpdate,
    ResumeView,
)
from src.modules.sources.source_credential import require_source_credential, resolve_source_credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from src.modules.resumes.platforms.base import PlatformResume

_DEFAULT_RESUME_TITLE = "Моё резюме"


def _parse_optional_uuid(value: str | None):
    import uuid as _uuid

    from src.common.exceptions import BadRequestError

    if value is None:
        return None
    try:
        return _uuid.UUID(value)
    except ValueError as exc:
        raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc


def _platform_resume_view(label: str, pr: PlatformResume) -> PlatformResumeView:
    fields = pr.fields
    return PlatformResumeView(
        platform=pr.platform,
        label=label,
        hash=pr.hash,
        title=pr.title,
        role=str(fields.get("role", "")),
        skills=list(fields.get("skills", [])),
        experience=list(fields.get("experience", [])),
        education=list(fields.get("education", [])),
        experience_years=int(fields.get("experience_years", 0) or 0),
    )


def _mark_synced(meta: dict, platform: str, resume_hash: str | None) -> dict:
    """Stamp when/what was last synced from a platform (for the sync panel)."""
    from datetime import UTC, datetime

    sync = dict(meta.get("platform_sync") or {})
    sync[platform] = {"hash": resume_hash, "pulled_at": datetime.now(UTC).isoformat()}
    return {**meta, "platform_sync": sync}


def _view(resume: Resume) -> ResumeView:
    return ResumeView(
        id=str(resume.id),
        title=resume.title,
        source_kind=resume.source_kind,
        file_ref=resume.file_ref,
        raw_text=resume.raw_text,
        meta=resume.meta,
        is_default=resume.is_default,
    )


class ResumesService:
    """Use-cases: list / get / create / update / delete / analyze resumes."""

    async def list_resumes(self, owner_id: uuid.UUID) -> list[ResumeView]:
        async with UnitOfWork() as uow:
            rows: Sequence[Resume] = await ResumesRepository(uow.session).list_for_owner(owner_id)
            return [_view(r) for r in rows]

    async def get(self, owner_id: uuid.UUID, resume_id: uuid.UUID) -> ResumeView:
        async with UnitOfWork() as uow:
            return _view(await self._require(uow, resume_id, owner_id))

    async def create(self, owner_id: uuid.UUID, payload: ResumeCreate) -> ResumeView:
        rules.validate_source(
            payload.source_kind, file_ref=payload.file_ref, raw_text=payload.raw_text
        )
        async with UnitOfWork() as uow:
            repo = ResumesRepository(uow.session)
            if payload.is_default:
                await repo.clear_default(owner_id)
            resume = Resume(
                owner_id=owner_id,
                title=payload.title,
                source_kind=payload.source_kind,
                file_ref=payload.file_ref,
                raw_text=payload.raw_text,
                meta=payload.meta,
                is_default=payload.is_default,
            )
            await repo.add(resume)
            return _view(resume)

    async def update(
        self, owner_id: uuid.UUID, resume_id: uuid.UUID, patch: ResumeUpdate
    ) -> ResumeView:
        async with UnitOfWork() as uow:
            repo = ResumesRepository(uow.session)
            resume = await self._require(uow, resume_id, owner_id)
            if patch.title is not None:
                resume.title = patch.title
            if patch.file_ref is not None:
                resume.file_ref = patch.file_ref
            if patch.raw_text is not None:
                resume.raw_text = patch.raw_text
            if patch.meta is not None:
                resume.meta = patch.meta
            rules.validate_source(
                resume.source_kind, file_ref=resume.file_ref, raw_text=resume.raw_text
            )
            if patch.is_default:
                await repo.clear_default(owner_id, exclude_id=resume.id)
                resume.is_default = True
            elif patch.is_default is False:
                resume.is_default = False
            await uow.session.flush()
            return _view(resume)

    async def delete(self, owner_id: uuid.UUID, resume_id: uuid.UUID) -> None:
        async with UnitOfWork() as uow:
            resume = await self._require(uow, resume_id, owner_id)
            resume.soft_delete()
            await uow.session.flush()

    async def analyze(self, owner_id: uuid.UUID, resume_id: uuid.UUID) -> ResumeAnalysisResult:
        """Analyze a resume via the AI layer and persist structured fields (TZ §5.5)."""
        async with UnitOfWork() as uow:
            resume = await self._require(uow, resume_id, owner_id)
            content = rules.content_for_analysis(
                raw_text=resume.raw_text, file_ref=resume.file_ref
            )
            cred = await resolve_llm_credential(uow.session, owner_id)
            async with track_ai_usage(
                user_id=owner_id,
                task=TASK_RESUME_ANALYZE,
                provider=cred.provider,
                model=cred.model or cred.provider,
                input_chars=len(content),
                used_platform_key=cred.is_platform,
            ) as usage:
                analysis = await analyze_resume(
                    content=content,
                    provider=cred.provider,
                    api_key=cred.api_key,
                    base_url=cred.base_url,
                    model=cred.model,
                    account_id=cred.account_id,
                    session_token=cred.session_token,
                )
                usage["output_chars"] = len(str(analysis.fields))
                usage["model"] = analysis.model
            resume.meta = {**resume.meta, "analysis": analysis.fields}
            await uow.session.flush()
            return ResumeAnalysisResult(
                id=str(resume.id), model=analysis.model, fields=analysis.fields
            )

    async def author_from_text(
        self, owner_id: uuid.UUID, payload: ResumeAuthorRequest
    ) -> ResumeView:
        """Build the canonical resume from a free-text description via the AI.

        Structures the text into ``meta`` (skills/experience/education/…), renders
        a ``raw_text`` body from it, and writes into the target resume (or the
        owner's default, creating one if none exists) as a TEXT resume set default
        - so the same canonical resume drives the builder, scoring and letters.
        """
        target_id = _parse_optional_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            repo = ResumesRepository(uow.session)
            resume = await self._author_target(repo, owner_id, target_id)
            cred = await resolve_llm_credential(uow.session, owner_id)
            async with track_ai_usage(
                user_id=owner_id,
                task=TASK_RESUME_STRUCTURE,
                provider=cred.provider,
                model=cred.model or cred.provider,
                input_chars=len(payload.free_text),
                used_platform_key=cred.is_platform,
            ) as usage:
                authored = await structure_resume(
                    free_text=payload.free_text,
                    provider=cred.provider,
                    api_key=cred.api_key,
                    base_url=cred.base_url,
                    model=cred.model,
                    account_id=cred.account_id,
                    session_token=cred.session_token,
                )
                usage["output_chars"] = len(str(authored.fields))
                usage["model"] = authored.model

            meta = rules.normalize_meta(
                authored.fields, existing=resume.meta if resume else None
            )
            title = (
                payload.title
                or (resume.title if resume else None)
                or (meta.get("contacts") or {}).get("role")
                or _DEFAULT_RESUME_TITLE
            )
            resume = await self._write_canonical(repo, owner_id, resume, title=title, meta=meta)
            return _view(resume)

    @staticmethod
    async def _write_canonical(
        repo: ResumesRepository,
        owner_id: uuid.UUID,
        resume: Resume | None,
        *,
        title: str,
        meta: dict,
    ) -> Resume:
        """Create or overwrite the canonical (TEXT, default) resume from ``meta``.

        Renders ``raw_text`` from the structure so the cover-letter/analyze AI has
        a body to read. Shared by AI authoring and platform import.
        """
        raw_text = rules.render_raw_text(title, meta)
        if resume is None:
            await repo.clear_default(owner_id)
            resume = Resume(
                owner_id=owner_id,
                title=title,
                source_kind=ResumeSourceKind.TEXT,
                raw_text=raw_text,
                meta=meta,
                is_default=True,
            )
            await repo.add(resume)
        else:
            resume.title = title
            resume.source_kind = ResumeSourceKind.TEXT
            resume.file_ref = None
            resume.raw_text = raw_text
            resume.meta = meta
            await repo.session.flush()
        return resume

    async def list_platforms(self, owner_id: uuid.UUID) -> list[ResumePlatformStatus]:
        """Every resume platform + whether the owner has a matching session connected."""
        async with UnitOfWork() as uow:
            statuses = []
            for platform in all_resume_platforms():
                cred = await resolve_source_credential(uow.session, owner_id, platform.name)
                statuses.append(
                    ResumePlatformStatus(
                        name=platform.name,
                        label=platform.label,
                        can_read=platform.capabilities.can_read,
                        can_write=platform.capabilities.can_write,
                        connected=cred is not None,
                    )
                )
            return statuses

    async def list_platform_resumes(
        self, owner_id: uuid.UUID, name: str
    ) -> list[PlatformResumeRefView]:
        """List the resumes the owner keeps on a platform, for a picker."""
        platform = get_resume_platform(name)
        cred = await self._platform_credential(owner_id, name)
        refs = await platform.list_resumes(credential=cred)
        return [PlatformResumeRefView(hash=r.hash, title=r.title) for r in refs]

    async def pull_platform(
        self, owner_id: uuid.UUID, name: str, resume_hash: str | None = None
    ) -> PlatformResumeView:
        """Read the owner's resume from a platform (Pull) for viewing/comparison."""
        platform = get_resume_platform(name)
        cred = await self._platform_credential(owner_id, name)
        pr = await platform.read_resume(credential=cred, resume_hash=resume_hash)
        return _platform_resume_view(platform.label, pr)

    async def import_platform(
        self, owner_id: uuid.UUID, name: str, payload: PlatformSyncRequest
    ) -> ResumeView:
        """Pull a platform resume and write it into the canonical resume."""
        platform = get_resume_platform(name)
        cred = await self._platform_credential(owner_id, name)
        pr = await platform.read_resume(credential=cred, resume_hash=payload.resume_hash)
        target_id = _parse_optional_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            repo = ResumesRepository(uow.session)
            resume = await self._author_target(repo, owner_id, target_id)
            meta = rules.normalize_meta(pr.fields, existing=resume.meta if resume else None)
            meta = _mark_synced(meta, name, pr.hash)
            title = pr.title or (resume.title if resume else None) or _DEFAULT_RESUME_TITLE
            resume = await self._write_canonical(repo, owner_id, resume, title=title, meta=meta)
            return _view(resume)

    async def push_platform(
        self, owner_id: uuid.UUID, name: str, payload: PlatformSyncRequest
    ) -> PlatformPushResult:
        """Write the canonical resume onto a platform (Push) - overwrites the live one."""
        platform = get_resume_platform(name)
        if not platform.capabilities.can_write:
            raise BadRequestError("Эта платформа не поддерживает выгрузку.", code="platform_not_writable")
        cred = await self._platform_credential(owner_id, name)
        target_id = _parse_optional_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            resume = await self._author_target(ResumesRepository(uow.session), owner_id, target_id)
        if resume is None:
            raise NotFoundError("Нет резюме для выгрузки.", code="resume_not_found")
        # ``resume_hash`` (when given) targets an existing platform resume to
        # OVERWRITE; omitted -> a new unpublished draft is created.
        result = await platform.write_resume(
            credential=cred,
            title=resume.title,
            meta=resume.meta,
            resume_hash=payload.resume_hash,
        )
        # Link the canonical resume to its platform identity, so applying with THIS
        # resume goes out with THIS platform resume (per-resume "candidate").
        if result.ok and result.hash:
            await self._link_platform_hash(owner_id, resume.id, name, result.hash)
        return PlatformPushResult(ok=result.ok, hash=result.hash, detail=result.detail)

    async def _link_platform_hash(
        self, owner_id: uuid.UUID, resume_id: uuid.UUID, name: str, resume_hash: str
    ) -> None:
        """Persist ``meta.platform_sync[name].hash`` on the resume after a push."""
        async with UnitOfWork() as uow:
            repo = ResumesRepository(uow.session)
            resume = await repo.get_owned(resume_id, owner_id)
            if resume is None:
                return
            resume.meta = _mark_synced(resume.meta, name, resume_hash)
            await uow.session.flush()

    async def _platform_credential(self, owner_id: uuid.UUID, name: str):
        async with UnitOfWork() as uow:
            return require_source_credential(
                await resolve_source_credential(uow.session, owner_id, name), source=name
            )

    @staticmethod
    async def _author_target(
        repo: ResumesRepository, owner_id: uuid.UUID, target_id: uuid.UUID | None
    ) -> Resume | None:
        """Resolve which resume authoring writes into: the named one, else the
        owner's default, else ``None`` (caller creates a fresh default)."""
        if target_id is not None:
            resume = await repo.get_owned(target_id, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")
            return resume
        rows = list(await repo.list_for_owner(owner_id))
        return next((r for r in rows if r.is_default), rows[0] if rows else None)

    async def _require(
        self, uow: UnitOfWork, resume_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Resume:
        resume = await ResumesRepository(uow.session).get_owned(resume_id, owner_id)
        if resume is None:
            raise NotFoundError("Resume not found.", code="resume_not_found")
        return resume
