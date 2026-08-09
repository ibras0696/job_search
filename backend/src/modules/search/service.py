"""Application service for the `search` module - use-case orchestration.

POST /search: resolve the user's resume, fetch vacancies from one or more source
connectors (through the ``SourceConnector`` abstraction, never hh directly - DIP),
score each against the resume via the pure ``domain/match.py``, and return them
merged and ranked by score (TZ §5.7, CONVENTIONS §1, §4). No SQL and no scoring
math live here.

The connector resolver is injected (defaulting to the sources registry) so tests
mock the external fetch at the abstraction boundary, exactly as CONVENTIONS §5
requires - the service never imports a concrete connector.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import AppError, BadRequestError, ForbiddenError, NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.resumes.repository import ResumesRepository
from src.modules.search.domain.extract import (
    resume_signals_from_meta,
    vacancy_signals_from_raw,
    vacancy_summary_from_raw,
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


# hh's vacancy item flags a required employer test/questionnaire under these keys
# (varies between the web state and API shapes); any truthy one means "test needed".
_TEST_FLAG_KEYS = ("userTestPresent", "@userTestPresent", "testRequired", "hasTest")


def _test_required(raw: dict) -> bool:
    """True when the source marks the vacancy as requiring a test/questionnaire."""
    return any(bool(raw.get(key)) for key in _TEST_FLAG_KEYS)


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
        """Fetch + score + rank vacancies for one resume across every requested source.

        Each source is queried independently and the results are merged into one
        ranked list (TZ §5.7) - a slow or failing source never blocks the others,
        it just contributes nothing (see ``_fetch_one``).
        """
        resume, credentials = await self._load_context(owner_id, payload)
        resume_signals = resume_signals_from_meta(resume.meta, title=resume.title)

        readable_sources = [s for s in payload.sources if self._connector_for(s).capabilities.can_read]
        if not readable_sources:
            raise ForbiddenError(
                f"None of the selected sources {payload.sources!r} support reading vacancies.",
                code="source_not_readable",
            )

        scored: list[ScoredVacancy] = []
        failed_sources: list[str] = []
        for source in readable_sources:
            try:
                vacancies = await self._fetch_one(source, payload, credentials.get(source))
            except AppError:
                # One source rejecting/erroring (e.g. hh.ru's anti-bot 403) must
                # not wipe out results from the others - skip and keep going.
                failed_sources.append(source)
                continue
            scored.extend(self._score(vacancies, resume_signals))
        scored.sort(key=lambda item: (-item.score, item.external_id))

        return SearchResult(
            resume_id=str(resume.id),
            sources=readable_sources,
            failed_sources=failed_sources,
            total=len(scored),
            items=scored[: payload.limit],
        )

    async def _fetch_one(
        self, source: str, payload: SearchRequest, credential: SourceCredential | None
    ) -> list[VacancyDTO]:
        connector = self._connector_for(source)
        # Use the owner's source token when present; public listings stay anonymous.
        return await connector.search(self._query(payload), credential=credential)

    async def _load_context(
        self, owner_id: uuid.UUID, payload: SearchRequest
    ) -> tuple[Resume, dict[str, SourceCredential | None]]:
        """Load the owner's resume and decrypt every requested source's credential.

        A missing source credential is not an error - reading public listings is
        anonymous (the connector treats ``None`` as no token).
        """
        parsed = self._parse_uuid(payload.resume_id)
        async with UnitOfWork() as uow:
            resume = await ResumesRepository(uow.session).get_owned(parsed, owner_id)
            if resume is None:
                raise NotFoundError("Resume not found.", code="resume_not_found")
            credentials = {
                source: await resolve_source_credential(uow.session, owner_id, source)
                for source in payload.sources
            }
            return resume, credentials

    @staticmethod
    def _query(payload: SearchRequest) -> SearchQuery:
        return SearchQuery(
            role=payload.role,
            stack=list(payload.stack),
            salary_from=payload.salary_from,
            location=payload.location,
            experience=payload.experience,
            is_remote=payload.is_remote,
            limit=payload.limit,
        )

    @staticmethod
    def _score(vacancies: list[VacancyDTO], resume_signals: ResumeSignals) -> list[ScoredVacancy]:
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
                    salary_from=vacancy.salary_from,
                    salary_to=vacancy.salary_to,
                    currency=vacancy.currency,
                    description=vacancy_summary_from_raw(vacancy.raw),
                    test_required=_test_required(vacancy.raw),
                    score=result.score,
                    reasons=result.reasons,
                )
            )
        return scored

    @staticmethod
    def _parse_uuid(value: str):
        import uuid

        try:
            return uuid.UUID(value)
        except ValueError as exc:
            raise BadRequestError("Invalid resume_id.", code="invalid_resume_id") from exc
