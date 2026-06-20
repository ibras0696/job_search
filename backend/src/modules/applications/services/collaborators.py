"""Collaborator abstractions for the apply pipeline (DIP - CONVENTIONS §0, §4).

The apply service depends on these narrow Protocols, never on concrete modules.
Each has a real default adapter that delegates to the existing collaborator code
(ai cover-letter boundary, sources connector registry, notifications + compliance
services). Tests substitute fakes for any of them without touching the pipeline.

A new AI provider or job source needs zero changes here: the cover-letter writer
calls the provider-agnostic ai boundary, and the source applier resolves the
connector through the registry by name (OCP).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from src.common.exceptions import ForbiddenError
from src.modules.ai.cover_letter import generate_cover_letter
from src.modules.compliance.domain.rules import ConsentState, is_consent_active
from src.modules.compliance.repository import ComplianceRepository
from src.modules.compliance.service import ComplianceService
from src.modules.notifications.service import NotificationsService
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.sources.connectors.registry import get_connector
from src.modules.sources.source_credential import (
    require_source_credential,
    resolve_source_credential,
)

if TYPE_CHECKING:
    import uuid
    from collections.abc import Iterable, Mapping

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.modules.compliance.domain.consent_types import ConsentType
    from src.modules.compliance.models import Consent
    from src.modules.notifications.models import NotificationType
    from src.modules.sources.connectors.base import ApplyResult


@dataclass(slots=True)
class CoverLetterDraft:
    """A generated cover letter plus the model that wrote it (TZ §5.4)."""

    text: str
    model: str


class ConsentGuard(Protocol):
    """Gate the pipeline behind active 152-FZ consents (TZ §10)."""

    async def ensure_consents(
        self, session: AsyncSession, owner_id: uuid.UUID, consents: Iterable[ConsentType]
    ) -> None: ...


class CoverLetterWriter(Protocol):
    """Generate a cover letter from a resume + vacancy via the ai layer (TZ §5.4)."""

    async def write(
        self,
        session: AsyncSession,
        owner_id: uuid.UUID,
        *,
        resume_content: str,
        vacancy_title: str,
        vacancy_text: str,
    ) -> CoverLetterDraft: ...


class SourceApplier(Protocol):
    """Submit an application through a job-source connector (TZ §8, §9)."""

    async def apply(
        self,
        session: AsyncSession,
        owner_id: uuid.UUID,
        *,
        source: str,
        vacancy_id: str,
        cover: str | None,
    ) -> ApplyResult: ...


class Notifier(Protocol):
    """Inform the owner an application changed state (TZ §13)."""

    async def notify(
        self,
        owner_id: uuid.UUID,
        notification_type: NotificationType,
        title: str,
        body: str,
        payload: Mapping,
    ) -> None: ...


class Auditor(Protocol):
    """Append an audit event journaling the action (TZ §10, §11.4)."""

    async def record(
        self,
        owner_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: str,
        meta: dict,
    ) -> None: ...


class ComplianceConsentGuard:
    """Default consent guard - loads consents in the caller's UoW, gate is pure.

    Reads the consent rows on the pipeline's own session (so the check shares the
    business transaction) and delegates each decision to the compliance domain
    (``is_consent_active``), reusing the existing rule rather than re-deriving it.
    Raising ``ForbiddenError`` with the shared ``consent_required`` code keeps the
    contract identical to the compliance service's own gate.
    """

    async def ensure_consents(
        self, session: AsyncSession, owner_id: uuid.UUID, consents: Iterable[ConsentType]
    ) -> None:
        rows = await ComplianceRepository(session).list_consents(owner_id)
        states = _consent_states(rows)
        for consent_type in consents:
            if not is_consent_active(states, consent_type):
                raise ForbiddenError(
                    f"An active {consent_type.value!r} consent is required to apply.",
                    code="consent_required",
                )


class AiCoverLetterWriter:
    """Default cover-letter writer - resolves the LLM key, calls the ai boundary.

    The LLM credential is resolved on the pipeline session (shared transaction);
    the generation goes through ``ai.generate_cover_letter`` (the provider-agnostic
    boundary tests mock), so no provider SDK is touched here (DIP).
    """

    async def write(
        self,
        session: AsyncSession,
        owner_id: uuid.UUID,
        *,
        resume_content: str,
        vacancy_title: str,
        vacancy_text: str,
    ) -> CoverLetterDraft:
        cred = await resolve_llm_credential(session, owner_id)
        letter = await generate_cover_letter(
            resume_content=resume_content,
            vacancy_title=vacancy_title,
            vacancy_text=vacancy_text,
            provider=cred.provider,
            api_key=cred.api_key,
            base_url=cred.base_url,
        )
        return CoverLetterDraft(text=letter.text, model=letter.model)


class ConnectorSourceApplier:
    """Default source applier - resolves the owner token, calls the connector.

    Resolves the connector by name through the registry (OCP: a new source needs
    no change here) and the owner's SOURCE credential on the pipeline session,
    then submits through ``SourceConnector.apply`` (the abstraction, never hh).
    """

    async def apply(
        self,
        session: AsyncSession,
        owner_id: uuid.UUID,
        *,
        source: str,
        vacancy_id: str,
        cover: str | None,
    ) -> ApplyResult:
        connector = get_connector(source)
        credential = require_source_credential(
            await resolve_source_credential(session, owner_id, source), source=source
        )
        return await connector.apply(vacancy_id, cover, credential=credential)


class ServiceNotifier:
    """Default notifier - delegates to the notifications use-case (DRY, TZ §13)."""

    def __init__(self, notifications: NotificationsService | None = None) -> None:
        self._notifications = notifications or NotificationsService()

    async def notify(
        self,
        owner_id: uuid.UUID,
        notification_type: NotificationType,
        title: str,
        body: str,
        payload: Mapping,
    ) -> None:
        await self._notifications.notify(
            owner_id, notification_type, title, body, payload=dict(payload)
        )


class ServiceAuditor:
    """Default auditor - delegates to the compliance journal (DRY, TZ §10)."""

    def __init__(self, compliance: ComplianceService | None = None) -> None:
        self._compliance = compliance or ComplianceService()

    async def record(
        self,
        owner_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: str,
        meta: dict,
    ) -> None:
        await self._compliance.record_event(
            owner_id, action, entity_type, entity_id, meta
        )


def _consent_states(consents: Iterable[Consent]) -> list[ConsentState]:
    """Project ORM consent rows to pure domain states (mirrors compliance service)."""
    return [
        ConsentState(
            consent_type=c.consent_type,
            granted=c.granted,
            revoked=c.revoked_at is not None,
        )
        for c in consents
    ]
