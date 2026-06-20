"""Interview-prep generation adapter - the LLM boundary (TZ §7.6, CONVENTIONS §4).

The only place the interview module touches the AI layer. It builds a provider-
agnostic ``Prompt`` from a resume + a vacancy, resolves the model via
``AiTask.INTERVIEW_PREP`` routing (a strong model), and calls the provider through
the registry abstraction - never an SDK directly.

Tests mock at this boundary (patch ``generate_questions`` / ``review_answer``) so
they never hit the network, exactly as CONVENTIONS §5 requires.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_PREP_SYSTEM = (
    "You are an expert technical interviewer. Given a candidate resume and a target "
    "vacancy, produce a structured set of likely interview questions. Return a JSON "
    "object with a single key 'categories', an array of objects each having: 'name' "
    "(one of 'technical', 'behavioral', 'role_specific') and 'questions' (an array of "
    "objects with 'question' (string) and 'talking_points' (string with a suggested "
    "answer outline)). Reply with JSON only, no preamble."
)

_FEEDBACK_SYSTEM = (
    "You are an expert interview coach. Given an interview question and the "
    "candidate's draft answer, return concise, actionable feedback: what is strong, "
    "what to improve, and a better-answer outline. Return the feedback text only, no "
    "preamble."
)


@dataclass(slots=True)
class GeneratedQuestions:
    """Structured interview questions grouped by category (TZ §7.6)."""

    categories: list[dict]
    model: str


@dataclass(slots=True)
class AnswerFeedback:
    """AI review of a candidate's draft answer (TZ §7.6)."""

    text: str
    model: str


async def generate_questions(
    *,
    resume_content: str,
    vacancy_title: str,
    vacancy_text: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
) -> GeneratedQuestions:
    """Generate categorised interview questions via the provider registry (DIP).

    Goes through ``LLMProvider.complete``. The concrete model is resolved from
    ``AiTask.INTERVIEW_PREP`` so this heavy task lands on a strong model.
    """
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.INTERVIEW_PREP)
    user = _prep_message(
        resume_content=resume_content,
        vacancy_title=vacancy_title,
        vacancy_text=vacancy_text,
    )
    prompt = Prompt(system=_PREP_SYSTEM, messages=[{"role": "user", "content": user}])
    result = await adapter.complete(prompt, model=model, api_key=api_key, base_url=base_url)
    return GeneratedQuestions(categories=_parse_categories(result.text), model=result.model)


async def review_answer(
    *,
    question: str,
    answer: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
) -> AnswerFeedback:
    """Review a candidate's draft answer via the provider registry (DIP)."""
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.INTERVIEW_PREP)
    user = f"QUESTION:\n{question}\n\nCANDIDATE ANSWER:\n{answer}"
    prompt = Prompt(system=_FEEDBACK_SYSTEM, messages=[{"role": "user", "content": user}])
    result = await adapter.complete(prompt, model=model, api_key=api_key, base_url=base_url)
    return AnswerFeedback(text=result.text.strip(), model=result.model)


def _prep_message(*, resume_content: str, vacancy_title: str, vacancy_text: str) -> str:
    """Assemble the user turn from the resume and the target vacancy."""
    return (
        f"VACANCY TITLE:\n{vacancy_title}\n\n"
        f"VACANCY DESCRIPTION:\n{vacancy_text}\n\n"
        f"CANDIDATE RESUME:\n{resume_content}"
    )


def _parse_categories(text: str) -> list[dict]:
    """Best-effort parse of the model's JSON reply into question categories."""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    if isinstance(parsed, dict):
        categories = parsed.get("categories", [])
        return categories if isinstance(categories, list) else []
    if isinstance(parsed, list):
        return parsed
    return []
