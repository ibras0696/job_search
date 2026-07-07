"""Celery задачи для источников — тяжёлые операции (Playwright, браузер).

linkedin_easy_apply: запускает Playwright, логинится в LinkedIn,
открывает вакансию и проходит форму Easy Apply со сгенерированным письмом.
"""

from __future__ import annotations

import asyncio
import logging

from src.infrastructure.celery_app import celery_app

logger = logging.getLogger(__name__)

# Один event loop на весь процесс (как в autopilot/tasks.py)
_loop = asyncio.new_event_loop()


def _run(coro):
    return _loop.run_until_complete(coro)


@celery_app.task(name="sources.linkedin_easy_apply", bind=True, max_retries=2)
def linkedin_easy_apply(self, vacancy_id: str, cover: str, email: str, password: str) -> dict:
    """Playwright Easy Apply для LinkedIn — запускается воркером асинхронно."""
    try:
        return _run(_playwright_apply(vacancy_id, cover, email, password))
    except Exception as exc:
        logger.error("LinkedIn Easy Apply failed for vacancy %s: %s", vacancy_id, exc)
        raise self.retry(exc=exc, countdown=60) from exc


async def _playwright_apply(vacancy_id: str, cover: str, email: str, password: str) -> dict:
    """Playwright-сессия: логин → открыть вакансию → Easy Apply."""
    try:
        from playwright.async_api import async_playwright  # noqa: PLC0415
    except ImportError:
        logger.error("Playwright не установлен. Запустите: playwright install chromium")
        return {"ok": False, "error": "playwright_not_installed"}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        ctx = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="ru-RU",
        )
        page = await ctx.new_page()
        try:
            result = await _do_apply(page, vacancy_id, cover, email, password)
        finally:
            await browser.close()
    return result


async def _do_apply(page, vacancy_id: str, cover: str, email: str, password: str) -> dict:
    """Полный флоу: логин → вакансия → Easy Apply → отправка."""
    # ── 1. Авторизация ────────────────────────────────────────────────────────
    await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
    await page.fill('input[name="session_key"]', email)
    await page.fill('input[name="session_password"]', password)
    await page.click('button[type="submit"]')
    await page.wait_for_timeout(3000)

    # Проверяем что залогинились
    if "checkpoint" in page.url or "login" in page.url:
        logger.warning("LinkedIn login failed or checkpoint required for %s", email)
        return {"ok": False, "error": "linkedin_login_failed"}

    # ── 2. Открываем вакансию ─────────────────────────────────────────────────
    job_url = _build_job_url(vacancy_id)
    await page.goto(job_url, wait_until="domcontentloaded")
    await page.wait_for_timeout(2000)

    # ── 3. Находим кнопку Easy Apply ─────────────────────────────────────────
    easy_apply_btn = page.locator(
        'button:has-text("Easy Apply"), button:has-text("Откликнуться"), '
        '.jobs-apply-button'
    ).first
    if not await easy_apply_btn.is_visible():
        logger.info("LinkedIn: no Easy Apply button for vacancy %s", vacancy_id)
        return {"ok": False, "error": "no_easy_apply_button"}

    await easy_apply_btn.click()
    await page.wait_for_timeout(1500)

    # ── 4. Заполняем форму Easy Apply (многошаговая) ──────────────────────────
    max_steps = 10
    for step in range(max_steps):
        await _fill_step(page, cover)

        # Пробуем кнопку Submit (последний шаг)
        submit = page.locator('button:has-text("Submit application"), button:has-text("Отправить")').first
        if await submit.is_visible():
            await submit.click()
            await page.wait_for_timeout(2000)
            logger.info("LinkedIn: Easy Apply submitted for vacancy %s (step %d)", vacancy_id, step + 1)
            return {"ok": True, "steps": step + 1}

        # Пробуем Next / Continue
        next_btn = page.locator(
            'button:has-text("Next"), button:has-text("Continue"), button:has-text("Далее")'
        ).first
        if await next_btn.is_visible():
            await next_btn.click()
            await page.wait_for_timeout(1000)
        else:
            break

    return {"ok": False, "error": "form_not_completed"}


async def _fill_step(page, cover: str) -> None:
    """Заполняем поля текущего шага формы Easy Apply."""
    # Поле сопроводительного письма
    cover_field = page.locator(
        'textarea[name*="coverLetter"], textarea[id*="cover"], '
        'textarea[placeholder*="cover"], textarea[aria-label*="cover" i], '
        'textarea[aria-label*="сопроводительн" i]'
    ).first
    if await cover_field.is_visible():
        await cover_field.fill(cover[:2000])  # LinkedIn лимит ~2000 символов

    # Радио-кнопки — выбираем первый вариант если не выбран
    radio_groups = page.locator('.fb-form-element:has(input[type="radio"])')
    count = await radio_groups.count()
    for i in range(count):
        group = radio_groups.nth(i)
        first_radio = group.locator('input[type="radio"]').first
        if not await first_radio.is_checked():
            await first_radio.check()

    # Select-поля — оставляем как есть (LinkedIn обычно предзаполняет)


def _build_job_url(vacancy_id: str) -> str:
    """Строим URL вакансии LinkedIn по ID."""
    if vacancy_id.startswith("http"):
        return vacancy_id
    # vacancy_id может быть числовым ID или полным URL
    clean = vacancy_id.lstrip("/").split("?")[0]
    if clean.isdigit():
        return f"https://www.linkedin.com/jobs/view/{clean}/"
    return f"https://www.linkedin.com/jobs/view/{clean}/"
