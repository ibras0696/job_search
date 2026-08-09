"""Resume authoring adapter - the LLM boundary that turns a free-text description
of a candidate's experience into the structured resume ``meta`` the builder uses.

Mirrors ``analyzer.py``: builds a provider-agnostic ``Prompt``, resolves the
model via ``AiTask.RESUME_STRUCTURE`` routing, calls the provider through the
registry (DIP), and parses a strict JSON reply. Tests mock ``structure_resume``.

The output shape matches the frontend builder's ``ResumeMeta``
(``contacts, role, summary, skills[], experience[], education[], experience_years``)
so the same structured resume drives the page, the scoring signals and the cover
letter without any translation layer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.json_extract import extract_json_object
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — опытный резюме-райтер. На вход дан свободный текст кандидата о себе и "
    "своём опыте. Верни СТРОГО JSON-объект (без markdown) со структурой резюме:\n"
    '{"role": "желаемая должность", '
    '"summary": "краткое саммари 1-3 предложения", '
    '"skills": ["навык", ...], '
    '"experience": [{"title": "должность", "company": "компания", '
    '"period": "2019 — 2024", "location": "город", "description": "что делал, '
    'достижения"}], '
    '"education": [{"school": "вуз", "degree": "специальность/степень", '
    '"period": "2014 — 2018"}], '
    '"experience_years": 5, '
    '"contacts": {"name": "", "email": "", "phone": "", "location": "", "github": ""}}\n'
    "Правила: опирайся ТОЛЬКО на факты из текста, ничего не выдумывай; поля, "
    "которых нет в тексте, оставляй пустыми ([] или \"\"). experience_years — "
    "целое число суммарного релевантного опыта. Все тексты — на языке ввода.\n"
    "Формулировки (по Harvard Career Services): каждый пункт опыта начинай с "
    "СИЛЬНОГО ГЛАГОЛА (Разработал, Внедрил, Оптимизировал, Автоматизировал, "
    "Ускорил, Сократил), НЕ с «отвечал за»/«занимался». СОХРАНИ все числа и "
    "метрики из текста (нагрузка, %, объёмы, команда) — рекрутёр цепляется за "
    "цифры. summary — без клише («командный игрок», «стрессоустойчивый»): роль + "
    "сильнейшие факты. Ничего не выдумывай, только переформулируй красиво.\n"
    "Верни только JSON."
)

# The keys the builder's meta understands; anything else the model returns is
# dropped so a chatty model cannot inject unexpected structure.
_ALLOWED_KEYS = frozenset(
    {"role", "summary", "skills", "experience", "education", "experience_years", "contacts"}
)


@dataclass(slots=True)
class AuthoredResume:
    """Structured resume fields produced from free text plus the model used."""

    fields: dict
    model: str


async def structure_resume(
    *,
    free_text: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
) -> AuthoredResume:
    """Turn ``free_text`` into structured resume fields via the provider registry."""
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.RESUME_STRUCTURE, override=model)
    prompt = Prompt(system=_SYSTEM, messages=[{"role": "user", "content": free_text}])
    opts = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=model, **opts)
    return AuthoredResume(fields=_parse_fields(result.text), model=result.model)


def _parse_fields(text: str) -> dict:
    """Best-effort parse of the model's JSON reply, keeping only known keys."""
    raw = extract_json_object(text)
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {"summary": text.strip()}
    if not isinstance(parsed, dict):
        return {"summary": text.strip()}
    return {k: v for k, v in parsed.items() if k in _ALLOWED_KEYS}
