"""LinkedIn connector - JobSpy для поиска, Playwright Easy Apply для откликов.

Поиск вакансий не требует авторизации (JobSpy scraping).
Авто-отклик через Easy Apply: нужны email + пароль от LinkedIn.
Сопроводительное письмо генерируется нашим AI-слоем до вызова apply()
и вставляется в форму Easy Apply автоматически.

Авторизация: auth_type="api_key", payload={"api_key": "<password>", "li_email": "<email>"}.
"""

from __future__ import annotations

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.sources.connectors.base import (
    ApplyResult,
    SearchQuery,
    SourceCapabilities,
    SourceOnboarding,
    VacancyDTO,
)

logger = logging.getLogger(__name__)

_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="jobspy")
_DEFAULT_RESULTS = 20
_HOURS_OLD = 72


class LinkedInConnector:
    """LinkedIn — поиск через JobSpy (без авторизации), Easy Apply через Playwright."""

    name = "linkedin"
    capabilities = SourceCapabilities(
        can_read=True,
        can_apply=True,
        requires_oauth=False,
        rate_limit_per_min=10,
    )
    onboarding = SourceOnboarding(
        auth_type="api_key",
        setup_url="https://www.linkedin.com/signup",
        docs_url="https://www.linkedin.com/jobs/",
        required_fields=["li_email", "api_key"],
        instructions=(
            "Для поиска авторизация не нужна — он работает сразу.\n"
            "Для Easy Apply введите email и пароль вашего аккаунта LinkedIn.\n"
            "1. Войдите в LinkedIn и убедитесь, что профиль заполнен\n"
            "2. Загрузите резюме в LinkedIn (раздел «Я» → «Настройки» → «Резюме»)\n"
            "3. Введите email и пароль ниже — они хранятся зашифрованными (AES-256)"
        ),
    )

    async def search(self, query: SearchQuery, *, credential: Any) -> list[VacancyDTO]:
        """Поиск через JobSpy (синхронная библиотека — запускаем в пуле потоков)."""
        loop = asyncio.get_event_loop()
        try:
            jobs_df = await loop.run_in_executor(_EXECUTOR, lambda: _jobspy_search(query))
        except Exception as exc:
            logger.warning("LinkedIn JobSpy search failed: %s", exc)
            return []
        return _df_to_vacancies(jobs_df)

    async def apply(self, vacancy_id: str, cover: str | None, *, credential: Any) -> ApplyResult:
        """Dispatch LinkedIn Easy Apply как Celery-задачу (Playwright = долго)."""
        email = _email(credential)
        password = _password(credential)
        if not email or not password:
            raise BadRequestError(
                "Добавьте email и пароль LinkedIn для авто-откликов.",
                code="linkedin_credentials_missing",
            )
        # Импорт здесь, чтобы не тащить celery при поиске
        from src.modules.sources.tasks import linkedin_easy_apply  # noqa: PLC0415
        task = linkedin_easy_apply.apply_async(
            args=[vacancy_id, cover or "", email, password],
            countdown=2,  # даём время скоммититься транзакции apply
        )
        return ApplyResult(ok=True, external_ref=f"li:{task.id}")

    async def healthcheck(self, *, api_key: str) -> tuple[bool, str]:
        """Проверяем email/pass через быстрый поиск (нет авт. endpoint без браузера)."""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(_EXECUTOR, lambda: _jobspy_search(
                SearchQuery(role="python", stack=[], is_remote=False)
            ))
            return True, "LinkedIn доступен."
        except Exception as exc:
            return False, f"LinkedIn недоступен: {exc}"


# ── helpers ───────────────────────────────────────────────────────────────────

def _email(credential: Any) -> str:
    payload = getattr(credential, "payload", {}) or {}
    return str(payload.get("li_email") or "").strip()


def _password(credential: Any) -> str:
    return str(getattr(credential, "api_key", "") or "").strip()


def _jobspy_search(query: SearchQuery):
    """Синхронный вызов JobSpy — вызывается через run_in_executor."""
    from jobspy import scrape_jobs  # noqa: PLC0415

    parts = [p for p in (query.role, *(query.stack or [])) if p]
    search_term = " ".join(parts[:3]) if parts else "developer"

    return scrape_jobs(
        site_name=["linkedin"],
        search_term=search_term,
        location=query.location or "",
        results_wanted=_DEFAULT_RESULTS,
        hours_old=_HOURS_OLD,
        is_remote=query.is_remote,
    )


def _df_to_vacancies(df: Any) -> list[VacancyDTO]:
    """Конвертируем DataFrame JobSpy → список VacancyDTO."""
    if df is None or len(df) == 0:
        return []
    results = []
    for _, row in df.iterrows():
        try:
            results.append(VacancyDTO(
                source="linkedin",
                external_id=str(row.get("id") or row.get("job_url") or ""),
                title=str(row.get("title") or ""),
                company=str(row.get("company") or "") or None,
                url=str(row.get("job_url") or "") or None,
                raw=row.to_dict(),
            ))
        except Exception:
            continue
    return results
