"""Vacancy-screening adapter - the LLM boundary that decides which vacancies a
candidate should actually apply to (TZ §5.7, §24, CONVENTIONS §4).

Stage 1 of the two-stage auto-apply pipeline: given the candidate's resume and a
batch of vacancy briefs (title, company, conditions, requirements), the model
judges *real* fit - role, seniority, stack overlap, domain, conditions - and
returns only the ones worth applying to, each with a 0-100 fit score and a short
reason. Stage 2 (``cover_letter``) then writes a tailored letter for the kept ones.

This replaces "apply to everything the keyword scorer ranked high": a keyword
overlap can't tell a junior posting from a senior one, or a Django role from a
data-engineering one that happens to mention Python. The model can.

Provider-agnostic (``Prompt`` + registry, never an SDK). Tests mock at this
boundary (patch ``screen_vacancies``) so they never hit the network.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — внимательный карьерный консультант. На вход даётся резюме кандидата и "
    "пронумерованный список вакансий (id, должность, компания, условия, требования). "
    "Твоя задача — решить, на какие из них кандидату стоит откликаться.\n"
    "Правило по умолчанию — ВКЛЮЧАТЬ: если роль и ключевой стек вакансии совпадают "
    "с профилем кандидата, оставляй её. В сомнении — тоже оставляй (лучше "
    "откликнуться, чем упустить подходящую вакансию).\n"
    "ОТКЛОНЯЙ только при явном несовпадении:\n"
    "- другая специализация (напр. кандидат — Python-бэкенд, а вакансия — чистый "
    "фронтенд, 1С, аналитик данных, чистый ML/DS, QA, DevOps без разработки);\n"
    "- уровень сильно выше (Senior/Lead/Head/Архитектор для мидла) или это стажировка "
    "для опытного;\n"
    "- условия прямо противоречат явным пожеланиям кандидата.\n"
    "Если описание вакансии скудное — оценивай по названию должности и стеку, и при "
    "совпадении профиля ОСТАВЛЯЙ; не отклоняй только из-за нехватки деталей.\n"
    "Совпадение по названию роли (напр. «Python-разработчик» для Python-бэкендера) — "
    "это подходящая вакансия, оставляй её.\n"
    "Верни СТРОГО JSON-объект без markdown:\n"
    '{"selected": [{"id": "<id вакансии>", "score": 0-100, '
    '"reason": "коротко, почему подходит"}]}\n'
    "Если подходящих нет — верни {\"selected\": []}. score — насколько кандидат "
    "хорош для этой вакансии. reason — на языке резюме, 1 короткое предложение. "
    "Верни только JSON."
)


@dataclass(slots=True)
class ScreeningVacancy:
    """One vacancy handed to the screener (a compact brief, not the full posting)."""

    external_id: str
    source: str
    title: str
    company: str | None = None
    salary: str | None = None
    description: str = ""


@dataclass(slots=True)
class ScreeningDecision:
    """The model's verdict for one vacancy that it judged a fit."""

    external_id: str
    score: int
    reason: str


@dataclass(slots=True)
class ScreeningResult:
    """The kept vacancies (fits only) plus the model that judged them."""

    selected: list[ScreeningDecision] = field(default_factory=list)
    model: str = ""


async def screen_vacancies(
    *,
    resume_content: str,
    vacancies: list[ScreeningVacancy],
    provider: str,
    api_key: str,
    base_url: str | None = None,
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
    preferences: str | None = None,
) -> ScreeningResult:
    """Ask the model which of ``vacancies`` the candidate should apply to.

    ``preferences`` is the user's free-text "доп-промт" (e.g. "продуктовые
    компании, без крипты, только remote") - it is added to the system prompt so
    the model weighs it alongside the resume when deciding fit.
    """
    if not vacancies:
        return ScreeningResult(selected=[], model="")
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.VACANCY_SCREENING, override=model)
    prompt = Prompt(
        system=_system_prompt(preferences),
        messages=[{"role": "user", "content": _user_message(resume_content, vacancies)}],
    )
    opts = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=model, **opts)
    return ScreeningResult(selected=_parse_selected(result.text), model=result.model)


def _system_prompt(preferences: str | None) -> str:
    """Base screening prompt, plus the user's extra preferences when provided."""
    if preferences and preferences.strip():
        return (
            _SYSTEM
            + "\n\nДОПОЛНИТЕЛЬНЫЕ ПОЖЕЛАНИЯ КАНДИДАТА (учитывай наравне с профилем; "
            "вакансии, противоречащие им, отклоняй):\n" + preferences.strip()
        )
    return _SYSTEM


def _user_message(resume_content: str, vacancies: list[ScreeningVacancy]) -> str:
    lines = ["РЕЗЮМЕ КАНДИДАТА:", resume_content.strip(), "", "ВАКАНСИИ:"]
    for vacancy in vacancies:
        head = f"[id={vacancy.external_id}] {vacancy.title}"
        if vacancy.company:
            head += f" — {vacancy.company}"
        lines.append(head)
        if vacancy.salary:
            lines.append(f"  Зарплата: {vacancy.salary}")
        if vacancy.description:
            lines.append("  " + vacancy.description.replace("\n", "\n  "))
        lines.append("")
    return "\n".join(lines).strip()


def _parse_selected(text: str) -> list[ScreeningDecision]:
    """Parse the model's ``{"selected": [...]}`` reply, tolerating prose/fences."""
    raw = _extract_json_object(text)
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []
    items = parsed.get("selected") if isinstance(parsed, dict) else None
    if not isinstance(items, list):
        return []
    decisions: list[ScreeningDecision] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        external_id = str(item.get("id") or "").strip()
        if not external_id:
            continue
        decisions.append(
            ScreeningDecision(
                external_id=external_id,
                score=_clamp_score(item.get("score")),
                reason=str(item.get("reason") or "").strip(),
            )
        )
    return decisions


def _clamp_score(value: object) -> int:
    try:
        return max(0, min(int(value), 100))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def _extract_json_object(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text
