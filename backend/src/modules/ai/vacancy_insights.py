"""Vacancy insights: key requirements, red flags, culture signals (TZ §24.3)."""

from __future__ import annotations

import json

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — аналитик рынка труда. Проанализируй вакансию и верни JSON-объект с ключами: "
    '"key_requirements" (массив строк, топ-5 обязательных требований), '
    '"red_flags" (массив строк, настораживающие моменты в вакансии), '
    '"culture_signals" (массив строк, сигналы о культуре компании), '
    '"fit_notes" (строка, оценка соответствия кандидата если резюме предоставлено, иначе пустая строка). '
    "Все текстовые значения — на русском языке. "
    "Верни только валидный JSON без markdown и лишнего текста."
)


async def generate_vacancy_insights(
    *,
    vacancy_title: str,
    vacancy_text: str,
    resume_context: str | None,
    provider: str,
    api_key: str,
    base_url: str | None,
    model: str | None,
    account_id: str | None = None,
    session_token: str | None = None,
) -> dict:
    """Call the LLM to extract requirements, red flags and culture signals.

    Returns a dict with keys: key_requirements, red_flags, culture_signals,
    fit_notes, model. On JSON parse failure the raw text is returned in fit_notes.
    """
    adapter = get_provider(provider)
    resolved_model = resolve_model(provider, AiTask.VACANCY_ANALYZE, override=model)
    user_content = f"Vacancy: {vacancy_title}\n\n{vacancy_text}"
    if resume_context:
        user_content += f"\n\nCandidate resume:\n{resume_context}"
    prompt = Prompt(system=_SYSTEM, messages=[{"role": "user", "content": user_content}])
    opts: dict = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=resolved_model, **opts)
    try:
        data = json.loads(result.text.strip())
    except (json.JSONDecodeError, ValueError):
        data = {
            "key_requirements": [],
            "red_flags": [],
            "culture_signals": [],
            "fit_notes": result.text.strip(),
        }
    data["model"] = result.model
    return data
