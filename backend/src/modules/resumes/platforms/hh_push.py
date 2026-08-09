"""Push the canonical resume onto hh.ru (write side of the hh resume platform).

Two modes, both on plain ``curl_cffi`` (no Playwright), per the reverse-engineered
flow in docs/research/hh_web_api.md §3.10:

- **create** (no ``resume_hash``): make an unpublished draft (role + title) via
  ``HhWebClient.create_resume_draft``, then fill its professional fields
  (skills / experience / education) one-by-one via ``save_resume_field``. The
  draft stays invisible to employers until the user completes the personal data
  and publishes it on hh.ru.
- **update** (``resume_hash`` given): field-save the canonical resume straight
  onto an existing (live) resume - changes persist immediately.

Personal data (birthday / area / citizenship / phone) is intentionally NOT written:
the canonical resume does not carry it, so the user completes it on hh.ru.
"""

from __future__ import annotations

import asyncio
import json
import random
from typing import Any

from src.common.exceptions import AppError, BadRequestError
from src.modules.hh_web.client import HhWebClient
from src.modules.resumes.platforms.base import WriteResult
from src.modules.resumes.platforms.hh_mapping import build_resume_fields

# "Программист, разработчик" - default hh professional role when the canonical
# resume does not pin a specific role id.
_DEFAULT_ROLE_ID = "96"
# Anti-ban pause between per-field saves so a push never bursts hh.
_FIELD_PACING = (0.4, 1.1)


async def push_resume(
    *, credential: Any, title: str, meta: dict[str, Any], resume_hash: str | None = None
) -> WriteResult:
    """Create a new hh resume from the canonical one, or update an existing one.

    Returns a ``WriteResult`` with the target resume hash and a human summary of
    which fields were written (and which hh rejected, best-effort).
    """
    cookies = _cookies(credential)
    if not cookies.get("_xsrf"):
        raise BadRequestError(
            "Сессия hh.ru без _xsrf - переподключите сессию.", code="hh_web_xsrf_missing"
        )
    client = HhWebClient(cookies=cookies, user_agent=_user_agent(credential))

    target_hash = (resume_hash or "").strip()
    created = False
    if not target_hash:
        target_hash = await client.create_resume_draft(
            professional_role_ids=_role_ids(meta), title=title
        )
        created = True

    fields = build_resume_fields(title, meta)
    saved: list[str] = []
    failed: list[str] = []
    for index, (field, value) in enumerate(fields.items()):
        if index > 0:
            await asyncio.sleep(random.uniform(*_FIELD_PACING))
        try:
            await client.save_resume_field(target_hash, {field: value})
            saved.append(field)
        except AppError as exc:  # a single bad field must not abort the whole push
            failed.append(f"{field} ({exc.code})")

    return WriteResult(
        ok=bool(saved) or not created,
        hash=target_hash,
        detail=_detail(created=created, saved=saved, failed=failed),
    )


def _detail(*, created: bool, saved: list[str], failed: list[str]) -> str:
    head = (
        "Создан черновик резюме на hh.ru — заполните личные данные и опубликуйте."
        if created
        else "Резюме на hh.ru обновлено."
    )
    parts = [head]
    if saved:
        parts.append(f"Записаны поля: {', '.join(saved)}.")
    if failed:
        parts.append(f"Не удалось: {', '.join(failed)}.")
    return " ".join(parts)


def _role_ids(meta: dict[str, Any]) -> list[str]:
    ids = meta.get("hh_professional_role_ids")
    if isinstance(ids, list) and ids:
        return [str(i) for i in ids]
    return [_DEFAULT_ROLE_ID]


def _cookies(credential: Any) -> dict[str, str]:
    payload = getattr(credential, "payload", {}) or {}
    try:
        return json.loads(payload.get("cookies_json") or "{}")
    except ValueError:
        return {}


def _user_agent(credential: Any) -> str | None:
    return (getattr(credential, "payload", {}) or {}).get("user_agent")
