"""Application service for SuperJob web-session onboarding (CONVENTIONS §1).

Mirrors ``HhWebService.import_session`` for SuperJob: parse a pasted curl into a
cookie session and store it as a ``superjob`` credential, with the owner's
SuperJob resume id in meta so ``SuperJobConnector.apply`` can respond without
asking for it each time. No SQL / HTTP here - those live in ``client.py`` /
``credentials``.
"""

from __future__ import annotations

import json
import uuid

from src.common.exceptions import BadRequestError
from src.infrastructure.uow import UnitOfWork
from src.modules.credentials.domain.rules import AUTH_HH_COOKIE_SESSION
from src.modules.credentials.models import CredentialKind
from src.modules.credentials.schemas import CredentialCreate, CredentialUpdate, CredentialView
from src.modules.credentials.service import CredentialsService
from src.modules.hh_web.domain.curl_parser import SESSION_MARKERS, parse_curl
from src.modules.sj_web.client import SjWebClient
from src.modules.sj_web.domain.chats_parser import parse_chat_list, parse_chat_messages
from src.modules.sj_web.domain.resume_parser import extract_resume_ids
from src.modules.sources.source_credential import (
    require_source_credential,
    resolve_source_credential,
)

_SOURCE = "superjob"
_credentials = CredentialsService()


class SjWebService:
    """Use-case: connect a SuperJob browser session from a pasted curl."""

    async def import_session(
        self, owner_id: uuid.UUID, raw_curl: str, sj_resume_id: str | None = None
    ) -> CredentialView:
        """Parse a pasted curl and store its cookies as a ``superjob`` credential.

        Updates the owner's existing SuperJob credential in place (a fresh
        session cookie expires regularly, so re-pasting must not orphan the
        stored ``sj_resume_id``). A resume id typed this time overrides the
        stored one; leaving it blank keeps whatever was saved.
        """
        parsed = parse_curl(raw_curl, markers=SESSION_MARKERS[_SOURCE])
        payload = {"cookies_json": json.dumps(parsed.cookies)}
        if parsed.user_agent:
            payload["user_agent"] = parsed.user_agent

        # Auto-detect the owner's resume id from the just-connected session so the
        # user never has to paste it (SuperJob needs a resume to apply).
        if not sj_resume_id:
            client = SjWebClient(cookies=parsed.cookies, user_agent=parsed.user_agent)
            ids = extract_resume_ids(await client.get_resume_cabinet())
            sj_resume_id = ids[0] if ids else None

        existing = await self._existing_credential(owner_id)
        if existing is not None:
            meta = dict(existing.meta or {})
            if sj_resume_id:
                meta["sj_resume_id"] = sj_resume_id
            return await _credentials.update(
                owner_id,
                uuid.UUID(existing.id),
                CredentialUpdate(payload=payload, meta=meta, is_default=True),
            )

        meta = {"sj_resume_id": sj_resume_id} if sj_resume_id else {}
        return await _credentials.create(
            owner_id,
            CredentialCreate(
                kind=CredentialKind.SOURCE,
                provider=_SOURCE,
                auth_type=AUTH_HH_COOKIE_SESSION,
                payload=payload,
                meta=meta,
                is_default=True,
            ),
        )

    async def list_resumes(self, owner_id: uuid.UUID) -> list[dict[str, str]]:
        """The owner's own SuperJob resumes (id + position title) for a picker.

        Resume ids come from the cabinet HTML; each title is the resume's
        ``position`` attribute. Lets the user pick a resume by name instead of
        pasting an id.
        """
        client = await self._client_for(owner_id)
        ids = extract_resume_ids(await client.get_resume_cabinet())
        out: list[dict[str, str]] = []
        for rid in ids:
            position = ""
            try:
                attrs = (await client.get_resume(rid)).get("data", {}).get("attributes", {})
                position = str(attrs.get("position") or "")
            except BadRequestError:
                pass
            out.append({"id": rid, "position": position})
        return out

    async def select_resume(self, owner_id: uuid.UUID, resume_id: str) -> CredentialView:
        """Save a picked resume id on the connected SuperJob credential."""
        existing = await self._existing_credential(owner_id)
        if existing is None:
            raise BadRequestError(
                "Connect a SuperJob session before selecting a resume.",
                code="sj_web_session_missing",
            )
        meta = dict(existing.meta or {})
        meta["sj_resume_id"] = resume_id
        return await _credentials.update(
            owner_id, uuid.UUID(existing.id), CredentialUpdate(meta=meta)
        )

    async def list_chats(self, owner_id: uuid.UUID) -> list[dict]:
        """The owner's SuperJob employer chats (hh-compatible summaries)."""
        client = await self._client_for(owner_id)
        return parse_chat_list(await client.list_chats(limit=50))

    async def get_chat(self, owner_id: uuid.UUID, chat_id: str) -> dict:
        """One SuperJob chat's message thread (hh-compatible detail)."""
        client = await self._client_for(owner_id)
        return parse_chat_messages(await client.get_chat_messages(chat_id), chat_id)

    async def send_message(self, owner_id: uuid.UUID, chat_id: str, text: str) -> dict:
        """Send a message into a SuperJob chat, then return the refreshed thread."""
        client = await self._client_for(owner_id)
        await client.send_chat_message(chat_id, text)
        return parse_chat_messages(await client.get_chat_messages(chat_id), chat_id)

    async def _client_for(self, owner_id: uuid.UUID) -> SjWebClient:
        async with UnitOfWork() as uow:
            cred = require_source_credential(
                await resolve_source_credential(uow.session, owner_id, _SOURCE), source=_SOURCE
            )
        cookies = json.loads(cred.payload.get("cookies_json", "{}"))
        return SjWebClient(cookies=cookies, user_agent=cred.payload.get("user_agent"))

    async def _existing_credential(self, owner_id: uuid.UUID) -> CredentialView | None:
        creds = await _credentials.list_credentials(owner_id)
        return next((c for c in creds if c.provider == _SOURCE), None)
