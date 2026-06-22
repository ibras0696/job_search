"""Application service for the `resumes` module - use-case orchestration.

Coordinates domain rules, the repository and the analyzer adapter inside a
UnitOfWork (CONVENTIONS §1). One business op = one commit. No SQL, no pure rules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.resumes.analyzer import analyze_resume
from src.modules.resumes.domain import rules
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.models import Resume
from src.modules.resumes.repository import ResumesRepository
from src.modules.resumes.schemas import (
    ResumeAnalysisResult,
    ResumeCreate,
    ResumeUpdate,
    ResumeView,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence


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
            analysis = await analyze_resume(
                content=content,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
                model=cred.model,
            )
            resume.meta = {**resume.meta, "analysis": analysis.fields}
            await uow.session.flush()
            return ResumeAnalysisResult(
                id=str(resume.id), model=analysis.model, fields=analysis.fields
            )

    async def _require(
        self, uow: UnitOfWork, resume_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Resume:
        resume = await ResumesRepository(uow.session).get_owned(resume_id, owner_id)
        if resume is None:
            raise NotFoundError("Resume not found.", code="resume_not_found")
        return resume
