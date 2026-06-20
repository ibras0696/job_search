"""Application service for the `search` module - use-case orchestration.

POST /search: resolve the user's resume, fetch vacancies from a source connector
(through the ``SourceConnector`` abstraction, never hh directly - DIP), score each
against the resume via the pure ``domain/match.py``, and return them ranked by
score (TZ §5.7, CONVENTIONS §1, §4). No SQL and no scoring math live here.

The connector resolver is injected (defaulting to the sources registry) so tests
mock the external fetch at the abstraction boundary, exactly as CONVENTIONS §5
requires - the service never imports a concrete connector.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError, ForbiddenError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.resumes.repository import ResumesRepository
from src.modules.search.domain.extract import (
    resume_signals_from_meta,
    vacancy_signals_from_raw,
)
from src.modules.search.domain.match import score_match
from src.modules.search.schemas import ScoredVacancy, SearchRequest, SearchResult
from src.modules.sources.connectors.base import SearchQuery
from src.modules.sources.connectors.registry import get_connector
from src.modules.sources.source_credential import resolve_source_credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Callable

    from src.modules.resumes.models import Resume
    from src.modules.search.domain.match import ResumeSignals
    from src.modules.sources.connectors.base import SourceConnector, VacancyDTO
    from src.modules.sources.source_credential import SourceCredential


class SearchService:
    """Use-case: search a source and rank vacancies by resume match score."""

    def __init__(self, resolve_connector: Callable[[str], SourceConnector] | None = None) -> None:
        # None means "use the module-level registry resolver, looked up at call
        # time" so tests can patch ``get_connector`` at the abstraction boundary.
        self._resolve_connector = resolve_connector

    def _connector_for(self, source: str) -> SourceConnector:
        resolver = self._resolve_connector or get_connector
        return resolver(source)

    async def search(self, owner_id: uuid.UUID, payload: SearchRequest) -> SearchResult:
        """Fetch + score + rank vacancies for one resume (TZ §5.7)."""
        resume, credential = await self._load_context(owner_id, payload)
        connector = self._connector_for(payload.source)
        self._ensure_readable(connector)

        # Use the owner's source token when present; public listings stay anonymous.
        vacancies = await connector.search(self._query(payload), credential=credential)
        resume_signals = resume_signals_from_meta(resume.meta, title=resume.title)
        scored = self._rank(vacancies, resume_signals, limit=payload.limit)

        return SearchResult(
            resume_id=str(resume.id),
            source=payload.source,
            total=len(scored),
            items=scored,
        )

    async def _load_context(
        self, owner_id: uuid.UUID, payload: SearchRequest
    ) -> tuple[Resume, SourceCredential | None]:
        """Load the owner's resume and decrypt the source credential in one read.

        A missing source credential is not an error - reading public listings is
        anonymous (the connector treats ``None`` as no token).
        """
        parsed = self._parse_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            resume = await ResumesRepository(uow.session).get_owned(parsed, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")
            credential = await resolve_source_credential(uow.session, owner_id, payload.source)
            return resume, credential

    @staticmethod
    def _ensure_readable(connector: SourceConnector) -> None:
        if not connector.capabilities.can_read:
            raise ForbiddenError(
                f"Source {connector.name!r} does not support reading vacancies.",
                code="source_not_readable",
            )

    @staticmethod
    def _query(payload: SearchRequest) -> SearchQuery:
        return SearchQuery(
            role=payload.role,
            stack=list(payload.stack),
            salary_from=payload.salary_from,
            location=payload.location,
            is_remote=payload.is_remote,
        )

    @staticmethod
    def _rank(
        vacancies: list[VacancyDTO], resume_signals: ResumeSignals, *, limit: int
    ) -> list[ScoredVacancy]:
        scored: list[ScoredVacancy] = []
        for vacancy in vacancies:
            vacancy_signals = vacancy_signals_from_raw(title=vacancy.title, raw=vacancy.raw)
            result = score_match(resume_signals, vacancy_signals)
            scored.append(
                ScoredVacancy(
                    source=vacancy.source,
                    external_id=vacancy.external_id,
                    title=vacancy.title,
                    company=vacancy.company,
                    url=vacancy.url,
                    score=result.score,
                    reasons=result.reasons,
                )
            )
        # Highest score first; stable external_id tiebreak keeps ordering deterministic.
        scored.sort(key=lambda item: (-item.score, item.external_id))
        return scored[:limit]

    @staticmethod
    def _parse_uuid(value: str):
        import uuid

        try:
            return uuid.UUID(value)
        except ValueError as exc:
            raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc
