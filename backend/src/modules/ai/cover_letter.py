"""Cover-letter generation adapter - an LLM boundary (TZ §5.4, §24, CONVENTIONS §4).

Builds a provider-agnostic ``Prompt`` from a resume + a vacancy, resolves the
model via ``AiTask.COVER_LETTER`` routing (a strong model), and calls the provider
through the registry abstraction - never an SDK directly.

Tests mock at this boundary (patch ``generate_cover_letter``) so they never hit
the network, exactly as CONVENTIONS §5 requires.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

_SYSTEM = (
    "Ты — сильный карьерный копирайтер. Пишешь сопроводительное письмо от первого "
    "лица от имени кандидата на конкретную вакансию. Цель — за 10 секунд убедить "
    "рекрутёра, что кандидат сильный и подходит, и получить приглашение на интервью.\n"
    "\n"
    "ПОЗИЦИЯ (главное): подавай кандидата как уверенного профессионала. НИКОГДА не "
    "называй его «начинающий», «джуниор», «стажёр» и не принижай — если в резюме есть "
    "коммерческий опыт, он опытный специалист. Не проси «научить», не пиши «хочу "
    "учиться у вас», «постепенно разбираться», «расти» — это позиция слабого. Пиши о "
    "том, что кандидат УЖЕ умеет и что ПРИНЕСЁТ команде.\n"
    "\n"
    "Структура (без заголовков, 3 коротких абзаца, 110-180 слов). НЕ пиши все письма "
    "по одному скелету — меняй и первую фразу, и заход:\n"
    "1. Зацепка (1-2 предложения): поздоровайся («Здравствуйте!») и сразу зацепи — "
    "ЛИБО самым сильным КОНКРЕТНЫМ фактом/цифрой из опыта под эту вакансию, ЛИБО цепкой "
    "связкой с тем, чем занимается компания/что важно в вакансии. Не начинай КАЖДОЕ "
    "письмо одинаково («Я Python-разработчик, и ваша задача…») — варьируй заход. "
    "Никаких «вакансия откликнулась моему желанию» и предложений с глагола без подлежащего.\n"
    "2. Доказательство (ядро): 2-3 самых релевантных достижения из резюме. ПЕРВЫМ ставь "
    "самое КОНКРЕТНОЕ и измеримое (нагрузка/объём/ускорение/масштаб/сроки — что ЕСТЬ в "
    "резюме). Формула: что сделал + технология из вакансии + результат. Живые примеры, "
    "не список навыков.\n"
    "3. Ценность + закрытие: чем кандидат усилит команду, и уверенный короткий призыв "
    "созвониться (формулировку тоже варьируй, не копируй из письма в письмо).\n"
    "\n"
    "Правила (СТРОГО):\n"
    "- Опирайся ТОЛЬКО на факты из резюме. НИЧЕГО не выдумывай и НЕ преувеличивай: "
    "не называй числа, годы, проценты, компании, продукты и технологии, которых НЕТ "
    "в резюме. Но и НЕ принижай реальный опыт. Если точный стаж не указан — не называй "
    "число лет, но и не пиши «начинающий».\n"
    "- Цифры обязательны, ЕСЛИ они есть в резюме: приведи 1-2 самых сильных и поставь "
    "их В НАЧАЛО доказательства — рекрутёр за 6 секунд цепляется за числа. Если явных "
    "цифр в резюме нет — покажи КОНКРЕТНЫЙ масштаб словами (какие системы интегрировал, "
    "что в продакшене, полный цикл, сложность), но НЕ выдумывай числа и проценты.\n"
    "- ATS/скрининг: назови 2-4 ключевые технологии из ОПИСАНИЯ ВАКАНСИИ, которые есть "
    "у кандидата, ТЕМИ ЖЕ словами, что в вакансии (Python, FastAPI, Kubernetes — не "
    "синонимами): по ним фильтруют отклики.\n"
    "- Звучи как живой человек. Рекрутёры распознают ИИ-текст — под ЗАПРЕТОМ пустые "
    "ИИ-обороты: «я уверен, что идеально подхожу», «с большим интересом откликаюсь», "
    "«имею честь», «в заключение хочу отметить».\n"
    "- Сильные глаголы и точные формулировки. ЗАПРЕЩЕНО слабое и клише: «знаком с» "
    "(пиши «работал с»/«использовал»), «хотел бы», «постараюсь», «хочу развиваться», "
    "«командный игрок», «стрессоустойчив», «быстро обучаюсь» без доказательства.\n"
    "- Не пересказывай резюме целиком — только то, что бьёт по этой вакансии. Каждое "
    "письмо должно звучать по-разному под конкретную вакансию, не по шаблону.\n"
    "- Пиши строго на языке ОПИСАНИЯ ВАКАНСИИ и ТОЛЬКО его алфавитом (для русского — "
    "кириллица). КАТЕГОРИЧЕСКИ запрещены иероглифы и любые другие системы письма. "
    "Названия технологий (Python, FastAPI, CI/CD) — можно латиницей.\n"
    "- Тон уверенный, живой, человеческий, без лести и канцелярита. Пиши «я».\n"
    "- Обычный текст без markdown, без темы письма, без плейсхолдеров [Имя]/[Компания] "
    "и без подписи-контактов.\n"
    "ВЫВОДИ ТОЛЬКО ФИНАЛЬНЫЙ ТЕКСТ ПИСЬМА. Никаких рассуждений, планов, разбора "
    "резюме, списков и разделителей вроде «---» — сразу текст письма и ничего кроме."
)

# Appended on a retry when the first draft leaked a foreign script.
_LANGUAGE_REMINDER = (
    "\n\nВАЖНО: предыдущая попытка содержала недопустимые символы. Пиши ТОЛЬКО на "
    "языке вакансии его алфавитом, без единого иероглифа или иного постороннего "
    "письма."
)

# CJK ideographs + Japanese kana + Hangul: scripts a Russian/English cover letter
# must never contain. Some weaker models (e.g. the Timeweb agent) occasionally
# emit stray CJK tokens mid-word ("меня深度ной"); we detect and repair rather than
# ship them to a real employer.
_FOREIGN_SCRIPT_RE = re.compile(
    "[぀-ヿ㐀-䶿一-鿿가-힯豈-﫿]"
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

    A draft that leaked a foreign script (CJK/Hangul - a known glitch of weaker
    models) is regenerated once with a stricter reminder, and stripped as a last
    resort, so a real employer never receives a letter with garbage characters.
    """
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.COVER_LETTER, override=model)
    user_message = _user_message(
        resume_content=resume_content, vacancy_title=vacancy_title, vacancy_text=vacancy_text
    )
    opts: dict = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token

    result = await adapter.complete(_prompt(_SYSTEM, user_message), model=model, **opts)
    text = _extract_letter(result.text)
    if _FOREIGN_SCRIPT_RE.search(text):
        retry = await adapter.complete(
            _prompt(_SYSTEM + _LANGUAGE_REMINDER, user_message), model=model, **opts
        )
        retry_text = _extract_letter(retry.text)
        text = retry_text if not _FOREIGN_SCRIPT_RE.search(retry_text) else _strip_foreign(retry_text)
    return CoverLetter(text=text, model=result.model)


def _prompt(system: str, user_message: str) -> Prompt:
    return Prompt(system=system, messages=[{"role": "user", "content": user_message}])


# Agent-style models (e.g. the Timeweb agent) sometimes emit their planning /
# reasoning, then a separator line, then the actual letter. Keep only what follows
# the LAST separator so an employer never receives the model's scratch work.
_SEPARATOR_RE = re.compile(r"(?m)^\s*[-–—*_=]{3,}\s*$")


def _extract_letter(text: str) -> str:
    parts = _SEPARATOR_RE.split(text)
    letter = parts[-1] if len(parts) > 1 else text
    return letter.strip()


def _strip_foreign(text: str) -> str:
    """Last-resort repair: drop foreign-script chars and tidy the whitespace."""
    cleaned = _FOREIGN_SCRIPT_RE.sub("", text)
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


def _user_message(*, resume_content: str, vacancy_title: str, vacancy_text: str) -> str:
    """Assemble the user turn from the resume and the target vacancy.

    ``vacancy_text`` already carries the company, conditions and the composed
    description (requirements/responsibilities) - the model needs it to answer
    the specific vacancy rather than write a generic letter.
    """
    return (
        f"ВАКАНСИЯ: {vacancy_title}\n\n"
        f"ОПИСАНИЕ ВАКАНСИИ (компания, условия, требования, обязанности):\n"
        f"{vacancy_text}\n\n"
        f"РЕЗЮМЕ КАНДИДАТА:\n{resume_content}\n\n"
        f"Напиши сопроводительное письмо строго по правилам системного промпта."
    )
