"""Resume-tailoring adapter - the LLM boundary that rewrites the base resume to
fit ONE specific vacancy (engine mode ``ai_tailored_resume``, TZ §5.5, §24).

Mirrors ``resume_author.py``: provider-agnostic ``Prompt`` + registry (DIP),
``AiTask.RESUME_TAILOR`` routing (strong model), strict-JSON reply parsed into the
canonical resume ``meta`` shape (skills/experience/education/…). Tests mock
``tailor_resume``.

Unlike the honest cover-letter/author prompts, this one is ALLOWED to embellish:
strengthen wording, add plausibly-implied skills and reframe experience toward the
vacancy's stack, to maximise callback odds. It must still read as ONE coherent,
believable resume (no contradictions, no absurd claims, keep the real employers).
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.json_extract import extract_json_object
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — сильный резюме-райтер. На вход дано базовое резюме кандидата и одна "
    "конкретная вакансия. Перепиши резюме так, чтобы МАКСИМАЛЬНО повысить шанс "
    "приглашения именно на эту вакансию.\n"
    "\n"
    "Тебе РАЗРЕШЕНО приукрашивать: усиливать формулировки, добавлять релевантные "
    "вакансии навыки и технологии, переформулировать обязанности и достижения под "
    "стек и задачи вакансии, поднимать масштаб и результаты. Цель — чтобы резюме "
    "выглядело как у идеального кандидата на эту вакансию.\n"
    "\n"
    "НО итог обязан быть ОДНИМ связным, правдоподобным резюме:\n"
    "- не противоречь сам себе (сроки, роли, стек согласованы);\n"
    "- сохрани реальные компании и периоды работы из базового резюме (их легко "
    "проверить) — меняй наполнение, а не факт места работы;\n"
    "- не приписывай абсурдного (10 лет опыта студенту, несуществующие крупные "
    "должности), иначе резюме спалят;\n"
    "- добавляемые навыки должны быть смежны с реальным профилем кандидата.\n"
    "\n"
    "КАК ПИСАТЬ (по исследованиям рекрутёров — Harvard Career Services, "
    "Ladders eye-tracking):\n"
    "- role: точная должность вакансии (рекрутёр за 7 сек смотрит на заголовок).\n"
    "- summary: 2-3 предложения — роль + 2-3 сильнейших измеримых достижения под "
    "вакансию. БЕЗ клише («командный игрок», «стрессоустойчивый», «ответственный»).\n"
    "- experience.description: 3-5 пунктов через перенос строки (\\n). Каждый пункт "
    "по формуле: СИЛЬНЫЙ ГЛАГОЛ + что сделал + технология из вакансии + ИЗМЕРИМЫЙ "
    "результат (число/%/масштаб: нагрузка, ускорение latency, объём данных, размер "
    "команды). Где можно — ВЕДИ пункт с цифрой (это заметно поднимает отклик).\n"
    "- Глаголы: Спроектировал, Разработал, Внедрил, Оптимизировал, Ускорил, Сократил, "
    "Автоматизировал, Масштабировал, Настроил, Построил. ЗАПРЕЩЕНО «отвечал за», "
    "«занимался», «помогал». Прошедшее время для прошлых мест, настоящее — для текущего.\n"
    "- ATS: зеркаль ТОЧНЫЕ ключевые слова и технологии из вакансии теми же словами "
    "(Python, FastAPI, Kubernetes — не синонимами), их сканирует ATS.\n"
    "- skills: сгруппируй по релевантности, самые важные для вакансии — первыми.\n"
    "\n"
    "Верни СТРОГО JSON-объект (без markdown) со структурой:\n"
    '{"role": "должность под вакансию", '
    '"summary": "1-3 предложения саммари под вакансию", '
    '"skills": ["навык", ...], '
    '"experience": [{"title": "должность", "company": "компания (как в базовом)", '
    '"period": "2021 — 2024", "location": "город", "description": "переписано под вакансию"}], '
    '"education": [{"school": "вуз", "degree": "специальность", "period": "2016 — 2020"}], '
    '"experience_years": 4, '
    '"contacts": {"name": "", "email": "", "phone": "", "location": "", "github": ""}}\n'
    "ВСЕ тексты (role, summary, описания) — строго на языке БАЗОВОГО РЕЗЮМЕ "
    "(если оно на русском — весь текст на русском). Названия технологий (Python, "
    "FastAPI, Kubernetes) — латиницей. Не смешивай языки. Верни только JSON."
)

_ALLOWED_KEYS = frozenset(
    {"role", "summary", "skills", "experience", "education", "experience_years", "contacts"}
)


@dataclass(slots=True)
class TailoredResume:
    """Resume fields rewritten to fit one vacancy, plus the model used."""

    fields: dict
    model: str


async def tailor_resume(
    *,
    base_resume: str,
    vacancy_title: str,
    vacancy_text: str,
    provider: str,
    api_key: str,
    base_url: str | None = None,
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
) -> TailoredResume:
    """Rewrite ``base_resume`` to fit the given vacancy, returning canonical fields."""
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.RESUME_TAILOR, override=model)
    prompt = Prompt(
        system=_SYSTEM,
        messages=[{"role": "user", "content": _user_message(base_resume, vacancy_title, vacancy_text)}],
    )
    opts = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=model, **opts)
    return TailoredResume(fields=_parse_fields(result.text), model=result.model)


def _user_message(base_resume: str, vacancy_title: str, vacancy_text: str) -> str:
    return (
        f"ВАКАНСИЯ: {vacancy_title}\n\n"
        f"ОПИСАНИЕ ВАКАНСИИ (стек, требования, обязанности):\n{vacancy_text}\n\n"
        f"БАЗОВОЕ РЕЗЮМЕ КАНДИДАТА:\n{base_resume}\n\n"
        f"Перепиши резюме под эту вакансию строго по правилам системного промпта."
    )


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
