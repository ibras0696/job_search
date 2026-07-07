"""Cover-letter generation adapter - an LLM boundary (TZ §5.4, §24, CONVENTIONS §4).

Builds a provider-agnostic ``Prompt`` from a resume + a vacancy, resolves the
model via ``AiTask.COVER_LETTER`` routing (a strong model), and calls the provider
through the registry abstraction - never an SDK directly.

Tests mock at this boundary (patch ``generate_cover_letter``) so they never hit
the network, exactly as CONVENTIONS §5 requires.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — опытный карьерный консультант. Напиши краткое персонализированное "
    "сопроводительное письмо (120-200 слов) для кандидата, откликающегося на вакансию. "
    "Опирайся только на факты из резюме, отвечай на требования вакансии, "
    "сохраняй уверенный профессиональный тон. "
    "Пиши на том же языке, на котором написано резюме кандидата — "
    "если резюме на русском, письмо на русском; если на английском — на английском. "
    "Верни только текст письма без предисловий."
)


@dataclass(slots=True)
class CoverLetter:
    """Generated cover letter plus the model that produced it (TZ §5.4)."""

    text: str
    model: str


async def generate_cover_letter(
    *,
    resume_content: str,
    vacancy_title: str,
    vacancy_text: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
) -> CoverLetter:
    """Generate a cover letter via the provider registry (DIP).

    Goes through ``LLMProvider.complete``. The concrete model is resolved from
    ``AiTask.COVER_LETTER`` so this heavy task lands on a strong model (TZ §24.3),
    unless the credential pins an explicit ``model``.
    """
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.COVER_LETTER, override=model)
    prompt = Prompt(system=_SYSTEM, messages=[{"role": "user", "content": _user_message(
        resume_content=resume_content, vacancy_title=vacancy_title, vacancy_text=vacancy_text
    )}])
    opts = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=model, **opts)
    return CoverLetter(text=result.text.strip(), model=result.model)


def _user_message(*, resume_content: str, vacancy_title: str, vacancy_text: str) -> str:
    """Assemble the user turn from the resume and the target vacancy."""
    return (
        f"ВАКАНСИЯ: {vacancy_title}\n\n"
        f"ОПИСАНИЕ ВАКАНСИИ:\n{vacancy_text}\n\n"
        f"РЕЗЮМЕ КАНДИДАТА:\n{resume_content}"
    )
