"""Autopilot vacancy screening collaborator (DIP - CONVENTIONS §0, §4).

Stage 1 of the two-stage auto-apply pipeline. The default ``AiVacancyScreener``
resolves the owner's LLM key and calls the provider-agnostic screening boundary
(``ai.vacancy_screening.screen_vacancies``): given the resume and a batch of
vacancy briefs, the model returns only the vacancies worth applying to. The
autopilot service keeps those (re-ranked by the model's fit score) and skips the
rest, so cover letters and real sends only happen for genuine matches.

Injected into ``AutopilotService`` so tests substitute a fake and never hit the
network. A missing LLM key surfaces as an ``AppError`` the service treats as
"screening unavailable" - it falls back to the keyword ranking rather than
blocking every send.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from src.infrastructure.uow import UnitOfWork
from src.modules.ai.usage import TASK_VACANCY_SCREENING, track_ai_usage
from src.modules.ai.vacancy_screening import ScreeningVacancy, screen_vacancies
from src.modules.autopilot.domain.rules import vacancy_identity
from src.modules.resumes.llm_credential import resolve_llm_credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from src.modules.search.schemas import ScoredVacancy


class VacancyScreener(Protocol):
    """Decide which candidates are worth applying to (TZ §5.7)."""

    async def screen(
        self,
        owner_id: uuid.UUID,
        *,
        resume_content: str,
        candidates: Sequence[ScoredVacancy],
        preferences: str | None = None,
    ) -> dict[str, int]:
        """Return ``{vacancy_identity: fit_score}`` for the vacancies to keep."""
        ...


class AiVacancyScreener:
    """Default screener - resolves the LLM key and calls the ai boundary (DIP)."""

    async def screen(
        self,
        owner_id: uuid.UUID,
        *,
        resume_content: str,
        candidates: Sequence[ScoredVacancy],
        preferences: str | None = None,
    ) -> dict[str, int]:
        if not candidates:
            return {}
        async with UnitOfWork() as uow:
            cred = await resolve_llm_credential(uow.session, owner_id)
        briefs = [
            ScreeningVacancy(
                external_id=vacancy_identity(c.source, c.external_id),
                source=c.source,
                title=c.title,
                company=c.company,
                salary=_salary_brief(c),
                description=c.description,
            )
            for c in candidates
        ]
        async with track_ai_usage(
            user_id=owner_id,
            task=TASK_VACANCY_SCREENING,
            provider=cred.provider,
            model=cred.model or cred.provider,
            input_chars=len(resume_content) + sum(len(b.description) for b in briefs),
            used_platform_key=cred.is_platform,
        ) as usage:
            kwargs = {}
            if cred.model:
                kwargs["model"] = cred.model
            if cred.account_id:
                kwargs["account_id"] = cred.account_id
            if cred.session_token:
                kwargs["session_token"] = cred.session_token
            result = await screen_vacancies(
                resume_content=resume_content,
                vacancies=briefs,
                provider=cred.provider,
                api_key=cred.api_key,
                base_url=cred.base_url,
                preferences=preferences,
                **kwargs,
            )
            usage["output_chars"] = sum(len(d.reason) for d in result.selected)
            usage["model"] = result.model
        return {d.external_id: d.score for d in result.selected}


def _salary_brief(candidate: ScoredVacancy) -> str | None:
    """Compact salary line for the screening brief ('от X до Y CUR')."""
    parts: list[str] = []
    if candidate.salary_from:
        parts.append(f"от {candidate.salary_from}")
    if candidate.salary_to:
        parts.append(f"до {candidate.salary_to}")
    if not parts:
        return None
    if candidate.currency:
        parts.append(candidate.currency)
    return " ".join(parts)
