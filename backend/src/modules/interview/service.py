"""Application service for the `interview` module - use-case orchestration.

Coordinates domain rules, the repository and the generator adapter inside a
UnitOfWork (CONVENTIONS §1). One business op = one commit. No SQL, no pure rules.
Reuses ``ResumesRepository`` and ``resolve_llm_credential`` rather than
re-implementing resume loading or credential decryption (DRY).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.interview.domain import rules
from src.modules.interview.generator import generate_questions, review_answer
from src.modules.interview.models import InterviewSession
from src.modules.interview.repository import InterviewRepository
from src.modules.interview.schemas import (
    InterviewFeedbackRequest,
    InterviewFeedbackResult,
    InterviewPrepRequest,
    InterviewSessionSummary,
    InterviewSessionView,
)
from src.modules.resumes.domain import rules as resume_rules
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.repository import ResumesRepository

if TYPE_CHECKING:
    from src.modules.resumes.models import Resume


def _summary(session: InterviewSession) -> InterviewSessionSummary:
    return InterviewSessionSummary(
        id=str(session.id),
        resume_id=str(session.resume_id),
        vacancy_title=session.vacancy_title,
        model=session.model,
        question_count=rules.count_questions(session.questions),
    )


def _view(session: InterviewSession) -> InterviewSessionView:
    return InterviewSessionView(
        id=str(session.id),
        resume_id=str(session.resume_id),
        vacancy_title=session.vacancy_title,
        vacancy_text=session.vacancy_text,
        model=session.model,
        questions=session.questions,
    )


class InterviewService:
    """Use-cases: prepare / list / get / feedback for interview sessions."""

    async def prepare(
        self, owner_id: uuid.UUID, payload: InterviewPrepRequest
    ) -> InterviewSessionView:
        """Generate questions from a resume + vacancy and persist them (TZ §7.6)."""
        resume_id = uuid.UUID(payload.resume_id)
        async with UnitOfWork() as uow:
            resume = await self._require_resume(uow, resume_id, owner_id)
            content = resume_rules.content_for_analysis(
                raw_text=resume.raw_text, file_ref=resume.file_ref
            )
            cred = await resolve_llm_credential(uow.session, owner_id)
            model_kwargs = {"model": cred.model} if cred.model else {}
            if cred.account_id:
                model_kwargs["account_id"] = cred.account_id
            if cred.session_token:
                model_kwargs["session_token"] = cred.session_token
            generated = await generate_questions(
                resume_content=content,
                vacancy_title=payload.vacancy_title,
                vacancy_text=payload.vacancy_text,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
                **model_kwargs,
            )
            rules.ensure_has_questions(generated.categories)
            session = InterviewSession(
                owner_id=owner_id,
                resume_id=resume_id,
                vacancy_title=payload.vacancy_title,
                vacancy_text=payload.vacancy_text,
                model=generated.model,
                questions=generated.categories,
            )
            await InterviewRepository(uow.session).add(session)
            return _view(session)

    async def list_sessions(self, owner_id: uuid.UUID) -> list[InterviewSessionSummary]:
        async with UnitOfWork() as uow:
            rows = await InterviewRepository(uow.session).list_for_owner(owner_id)
            return [_summary(s) for s in rows]

    async def get(
        self, owner_id: uuid.UUID, session_id: uuid.UUID
    ) -> InterviewSessionView:
        async with UnitOfWork() as uow:
            return _view(await self._require_session(uow, session_id, owner_id))

    async def feedback(
        self,
        owner_id: uuid.UUID,
        session_id: uuid.UUID,
        payload: InterviewFeedbackRequest,
    ) -> InterviewFeedbackResult:
        """Review a candidate's draft answer for an owned session (TZ §7.6)."""
        async with UnitOfWork() as uow:
            session = await self._require_session(uow, session_id, owner_id)
            cred = await resolve_llm_credential(uow.session, owner_id)
            model_kwargs = {"model": cred.model} if cred.model else {}
            if cred.account_id:
                model_kwargs["account_id"] = cred.account_id
            if cred.session_token:
                model_kwargs["session_token"] = cred.session_token
            result = await review_answer(
                question=payload.question,
                answer=payload.answer,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
                **model_kwargs,
            )
            return InterviewFeedbackResult(
                id=str(session.id), model=result.model, feedback=result.text
            )

    async def _require_resume(
        self, uow: UnitOfWork, resume_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Resume:
        resume = await ResumesRepository(uow.session).get_owned(resume_id, owner_id)
        if resume is None:
            raise NotFoundError("Resume not found.", code="resume_not_found")
        return resume

    async def _require_session(
        self, uow: UnitOfWork, session_id: uuid.UUID, owner_id: uuid.UUID
    ) -> InterviewSession:
        session = await InterviewRepository(uow.session).get_owned(session_id, owner_id)
        if session is None:
            raise NotFoundError(
                "Interview session not found.", code="interview_session_not_found"
            )
        return session
