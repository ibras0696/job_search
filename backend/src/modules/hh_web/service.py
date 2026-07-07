"""Application service for the `hh_web` module - orchestration (CONVENTIONS §1).

Wires the credential (a captured browser session) to the reverse-engineered
hh.ru web client, and maps its raw JSON onto our schemas. No SQL, no direct
HTTP calls - those live in `client.py` / `credentials`.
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
from src.modules.hh_web.client import HhWebClient
from src.modules.hh_web.domain.curl_parser import parse_curl
from src.modules.hh_web.domain.resume_parser import extract_resumes
from src.modules.hh_web.domain.rules import ensure_writable
from src.modules.hh_web.schemas import (
    ApplyRequest,
    ApplyResultView,
    HhChatDetailView,
    HhChatListView,
    HhChatMessage,
    HhChatSummary,
    HhResumeListView,
    HhResumeSummary,
)
from src.modules.sources.source_credential import require_source_credential, resolve_source_credential

_SOURCE = "hh_web"
_credentials = CredentialsService()


class HhWebService:
    """Use-cases: import a session, read/send chats, apply with a resume."""

    async def import_session(
        self, owner_id: uuid.UUID, raw_curl: str, hh_resume_id: str | None = None
    ) -> CredentialView:
        """Parse a pasted curl command and store its cookies as a credential.

        ``hh_resume_id`` (the hash from hh.ru/resume/<id>) is stored in meta so
        ``HhWebSourceConnector.apply`` (search + autopilot) can auto-apply
        without asking for a resume id on every single application.

        Updates the owner's existing hh_web credential in place rather than
        always inserting a new row: re-pasting a curl (a fresh session cookie
        expires regularly) previously created a second row and orphaned the
        first, so a resume id saved earlier silently stopped being used once
        ``resolve_source_credential`` picked the newer, resume-id-less row.
        A resume id typed this time overrides the stored one; leaving the
        field blank keeps whatever was already saved.
        """
        parsed = parse_curl(raw_curl)
        payload = {"cookies_json": json.dumps(parsed.cookies)}
        if parsed.user_agent:
            payload["user_agent"] = parsed.user_agent

        existing = await self._existing_credential(owner_id)
        if existing is not None:
            meta = dict(existing.meta or {})
            if hh_resume_id:
                meta["hh_resume_id"] = hh_resume_id
            return await _credentials.update(
                owner_id,
                uuid.UUID(existing.id),
                CredentialUpdate(payload=payload, meta=meta, is_default=True),
            )

        meta = {"hh_resume_id": hh_resume_id} if hh_resume_id else {}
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

    async def _existing_credential(self, owner_id: uuid.UUID) -> CredentialView | None:
        creds = await _credentials.list_credentials(owner_id)
        return next((c for c in creds if c.provider == _SOURCE), None)

    async def list_resumes(self, owner_id: uuid.UUID) -> HhResumeListView:
        """List the owner's own hh.ru resumes so they can pick one by title
        instead of copying a hash out of a URL by hand."""
        client = await self._client_for(owner_id)
        html = await client.list_resumes()
        raw = extract_resumes(html)
        return HhResumeListView(items=[HhResumeSummary(**r) for r in raw])

    async def select_resume(self, owner_id: uuid.UUID, resume_hash: str) -> CredentialView:
        """Save a picked resume hash on the connected hh_web credential."""
        existing = await self._existing_credential(owner_id)
        if existing is None:
            raise BadRequestError(
                "Connect an hh.ru session before selecting a resume.",
                code="hh_web_session_missing",
            )
        meta = dict(existing.meta or {})
        meta["hh_resume_id"] = resume_hash
        return await _credentials.update(
            owner_id, uuid.UUID(existing.id), CredentialUpdate(meta=meta)
        )

    async def delete_resume(self, owner_id: uuid.UUID, resume_hash: str) -> None:
        """Delete one of the owner's own resumes on hh.ru.

        Clears the stored ``hh_resume_id`` if it pointed at the deleted
        resume, so search/autopilot don't keep trying to apply with a hash
        that no longer exists.
        """
        client = await self._client_for(owner_id)
        await client.delete_resume(resume_hash)

        existing = await self._existing_credential(owner_id)
        if existing is not None and (existing.meta or {}).get("hh_resume_id") == resume_hash:
            meta = dict(existing.meta or {})
            meta.pop("hh_resume_id", None)
            await _credentials.update(owner_id, uuid.UUID(existing.id), CredentialUpdate(meta=meta))

    async def list_chats(self, owner_id: uuid.UUID) -> HhChatListView:
        client = await self._client_for(owner_id)
        raw = await client.list_chats()
        chats = raw.get("chats", {}).get("items", [])
        display = raw.get("chatsDisplayInfo", {})
        items = [_to_chat_summary(item, display.get(str(item.get("id")), {})) for item in chats]
        return HhChatListView(items=items)

    async def get_chat(self, owner_id: uuid.UUID, chat_id: str) -> HhChatDetailView:
        client = await self._client_for(owner_id)
        raw = await client.get_chat(chat_id)
        return _to_chat_detail(raw.get("chat", {}))

    async def send_message(self, owner_id: uuid.UUID, chat_id: str, text: str) -> HhChatDetailView:
        client = await self._client_for(owner_id)
        current = await client.get_chat(chat_id)
        ensure_writable(current.get("chat", {}).get("writePossibility"))
        await client.send_message(chat_id, text)
        refreshed = await client.get_chat(chat_id)
        return _to_chat_detail(refreshed.get("chat", {}))

    async def apply(self, owner_id: uuid.UUID, req: ApplyRequest) -> ApplyResultView:
        client = await self._client_for(owner_id)
        result = await client.apply(req.vacancy_id, req.resume_hash, req.cover_letter)
        return ApplyResultView(
            ok=result.ok, needs_additional_info=result.needs_additional_info, detail=result.detail
        )

    async def _client_for(self, owner_id: uuid.UUID) -> HhWebClient:
        async with UnitOfWork() as uow:
            cred = require_source_credential(
                await resolve_source_credential(uow.session, owner_id, _SOURCE), source=_SOURCE
            )
        cookies = json.loads(cred.payload.get("cookies_json", "{}"))
        return HhWebClient(cookies=cookies, user_agent=cred.payload.get("user_agent"))


def _to_chat_summary(item: dict, display: dict) -> HhChatSummary:
    last_message = item.get("lastMessage") or {}
    return HhChatSummary(
        id=str(item.get("id")),
        title=display.get("title"),
        subtitle=display.get("subtitle"),
        unread_count=int(item.get("unreadCount") or 0),
        last_message_text=last_message.get("text"),
        last_activity_time=item.get("lastActivityTime"),
    )


def _to_chat_detail(chat: dict) -> HhChatDetailView:
    write_possibility = chat.get("writePossibility") or {}
    own_participant_id = str(chat.get("currentParticipantId") or "")
    messages = [
        HhChatMessage(
            id=str(m.get("id")),
            text=m.get("text", ""),
            creation_time=m.get("creationTime"),
            author_name=(m.get("participantDisplay") or {}).get("name"),
            is_own=bool(own_participant_id) and str(m.get("participantId")) == own_participant_id,
        )
        for m in (chat.get("messages") or {}).get("items", [])
    ]
    return HhChatDetailView(
        id=str(chat.get("id")),
        can_write=write_possibility.get("name") in {"ENABLED_FOR_ALL", "ENABLED_FOR_ALL_BY_EMPLOYER"},
        write_disabled_reason=write_possibility.get("writeDisabledReason"),
        messages=messages,
    )
