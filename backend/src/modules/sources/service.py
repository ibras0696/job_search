"""Application service for the `sources` module - use-case orchestration.

Coordinates the connector registry and the credential resolver to run a search
through a chosen source and to list registered sources (CONVENTIONS §1). No SQL,
no external HTTP here - those live in the repository and the connector adapter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.sources.connectors.base import SearchQuery
from src.modules.sources.connectors.registry import all_connectors, get_connector
from src.modules.sources.schemas import (
    SourceCapabilitiesView,
    SourceOnboardingView,
    SourceSearchRequest,
    SourceView,
    VacancyView,
)
from src.modules.sources.source_credential import resolve_source_credential

if TYPE_CHECKING:
    import uuid

    from src.modules.sources.connectors.base import SourceConnector, VacancyDTO


class SourcesService:
    """Use-cases: list registered sources / search a chosen source."""

    async def list_sources(self) -> list[SourceView]:
        """Return every registered source with capabilities + onboarding (TZ §8.5)."""
        return [_source_view(c) for c in all_connectors()]

    async def search(
        self, owner_id: uuid.UUID, payload: SourceSearchRequest
    ) -> list[VacancyView]:
        """Run a normalised query through the chosen source (TZ §8.2)."""
        connector = get_connector(payload.source)
        async with UnitOfWork() as uow:
            credential = await resolve_source_credential(
                uow.session, owner_id, payload.source
            )
        vacancies = await connector.search(_to_query(payload), credential=credential)
        return [_vacancy_view(v) for v in vacancies]


def _to_query(payload: SourceSearchRequest) -> SearchQuery:
    return SearchQuery(
        role=payload.role,
        stack=payload.stack,
        salary_from=payload.salary_from,
        location=payload.location,
        is_remote=payload.is_remote,
    )


def _vacancy_view(vacancy: VacancyDTO) -> VacancyView:
    return VacancyView(
        source=vacancy.source,
        external_id=vacancy.external_id,
        title=vacancy.title,
        company=vacancy.company,
        url=vacancy.url,
    )


def _source_view(connector: SourceConnector) -> SourceView:
    caps = connector.capabilities
    onb = connector.onboarding
    return SourceView(
        name=connector.name,
        capabilities=SourceCapabilitiesView(
            can_read=caps.can_read,
            can_apply=caps.can_apply,
            requires_oauth=caps.requires_oauth,
            rate_limit_per_min=caps.rate_limit_per_min,
        ),
        onboarding=SourceOnboardingView(
            auth_type=onb.auth_type,
            setup_url=onb.setup_url,
            docs_url=onb.docs_url,
            required_fields=onb.required_fields,
            instructions=onb.instructions,
        ),
    )
