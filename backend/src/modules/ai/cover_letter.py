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
    "You are an expert career writer. Write a concise, personalised cover letter "
    "(120-200 words) for the candidate applying to the given vacancy. Ground every "
    "claim in the resume, address the vacancy's requirements, and keep a confident, "
    "professional tone. Return the letter text only, no preamble."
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
    result = await adapter.complete(prompt, model=model, api_key=api_key, base_url=base_url)
    return CoverLetter(text=result.text.strip(), model=result.model)


def _user_message(*, resume_content: str, vacancy_title: str, vacancy_text: str) -> str:
    """Assemble the user turn from the resume and the target vacancy."""
    return (
        f"VACANCY TITLE:\n{vacancy_title}\n\n"
        f"VACANCY DESCRIPTION:\n{vacancy_text}\n\n"
        f"CANDIDATE RESUME:\n{resume_content}"
    )
