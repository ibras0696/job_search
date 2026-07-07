"""Application service for the `ai` module - use-case orchestration (CONVENTIONS §1).

Coordinates the LLM boundary adapters, the credential resolver and existing
domain services inside a UnitOfWork where DB access happens. No SQL and no pure
business rules here; the LLM call lives behind the ``cover_letter`` adapter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.ai.cover_letter import generate_cover_letter
from src.modules.ai.llm.routing import PROVIDER_MODEL_BY_CLASS
from src.modules.ai.schemas import (
    AnalyzeResumeRequest,
    AnalyzeResumeResult,
    CoverLetterRequest,
    CoverLetterResult,
    ProviderView,
    VacancyInsightsRequest,
    VacancyInsightsResult,
)
from src.modules.ai.usage import TASK_COVER_LETTER, track_ai_usage
from src.modules.ai.vacancy_insights import generate_vacancy_insights
from src.modules.credentials.models import CredentialKind
from src.modules.credentials.repository import CredentialsRepository
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.repository import ResumesRepository
from src.modules.resumes.service import ResumesService

if TYPE_CHECKING:
    import uuid


class AiService:
    """Use-cases: cover-letter generation, resume analysis, provider listing."""

    def __init__(self, resumes: ResumesService | None = None) -> None:
        self._resumes = resumes or ResumesService()

    async def generate_cover_letter(
        self, owner_id: uuid.UUID, payload: CoverLetterRequest
    ) -> CoverLetterResult:
        """Generate a cover letter for the owner via the AI layer (TZ §5.4, §24.3)."""
        async with UnitOfWork() as uow:
            resume_content = await self._resume_content(uow, owner_id, payload)
            cred = await resolve_llm_credential(uow.session, owner_id)
        input_chars = len(resume_content) + len(payload.vacancy_title) + len(payload.vacancy_text)
        async with track_ai_usage(
            user_id=owner_id,
            task=TASK_COVER_LETTER,
            provider=cred.provider,
            model=cred.model or cred.provider,
            input_chars=input_chars,
            used_platform_key=cred.is_platform,
        ) as usage:
            letter = await generate_cover_letter(
                resume_content=resume_content,
                vacancy_title=payload.vacancy_title,
                vacancy_text=payload.vacancy_text,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
            )
            usage["output_chars"] = len(letter.text)
            usage["model"] = letter.model
        return CoverLetterResult(text=letter.text, model=letter.model)

    async def analyze_resume(
        self, owner_id: uuid.UUID, payload: AnalyzeResumeRequest
    ) -> AnalyzeResumeResult:
        """Analyze an owned resume by reusing the resumes service (DRY, TZ §5.5)."""
        result = await self._resumes.analyze(owner_id, payload.resume_id)
        return AnalyzeResumeResult(id=result.id, model=result.model, fields=result.fields)

    async def vacancy_insights(
        self, owner_id: uuid.UUID, payload: VacancyInsightsRequest
    ) -> VacancyInsightsResult:
        """Analyze a vacancy for requirements, red flags and culture signals (TZ §24.3)."""
        async with UnitOfWork() as uow:
            cred = await resolve_llm_credential(uow.session, owner_id)
            resume_text: str | None = None
            if payload.resume_id is not None:
                resume = await ResumesRepository(uow.session).get_owned(
                    payload.resume_id, owner_id
                )
                if resume is None:
                    raise NotFoundError("Resume not found.", code="resume_not_found")
                resume_text = resume.raw_text or None
        data = await generate_vacancy_insights(
            vacancy_title=payload.vacancy_title,
            vacancy_text=payload.vacancy_text,
            resume_context=resume_text,
            provider=cred.provider,
            api_key=cred.api_key,
            base_url=cred.base_url,
            model=None,
        )
        return VacancyInsightsResult(**data)

    async def list_providers(self, owner_id: uuid.UUID) -> list[ProviderView]:
        """List the providers the owner has LLM credentials for + model classes (TZ §24)."""
        async with UnitOfWork() as uow:
            rows = await CredentialsRepository(uow.session).list_for_owner(owner_id)
        seen: set[str] = set()
        views: list[ProviderView] = []
        for cred in rows:
            if cred.kind is not CredentialKind.LLM or cred.provider in seen:
                continue
            seen.add(cred.provider)
            views.append(ProviderView(provider=cred.provider, models=_models_for(cred.provider)))
        return views

    async def _resume_content(
        self, uow: UnitOfWork, owner_id: uuid.UUID, payload: CoverLetterRequest
    ) -> str:
        """Return inline text or an owned resume's body (exactly one source required)."""
        has_text = bool(payload.resume_text and payload.resume_text.strip())
        has_id = payload.resume_id is not None
        if has_text == has_id:
            raise BadRequestError(
                "Provide exactly one of resume_id or resume_text.",
                code="resume_source_ambiguous",
            )
        if has_text:
            return payload.resume_text.strip()
        resume = await ResumesRepository(uow.session).get_owned(payload.resume_id, owner_id)
        if resume is None:
            raise NotFoundError("Resume not found.", code="resume_not_found")
        return resume.raw_text or (resume.file_ref or "")


def _models_for(provider: str) -> dict[str, str]:
    """Map a provider's per-class default model ids (read-only routing view)."""
    return {cls.value: model for cls, model in PROVIDER_MODEL_BY_CLASS.get(provider, {}).items()}
