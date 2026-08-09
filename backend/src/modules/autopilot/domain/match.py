"""Pure algorithmic resume↔vacancy fit for the no-AI engine (CONVENTIONS §1).

Tuned on REAL hh vacancies + a real resume (see the module's history): the generic
search score under-scores a rich resume (its skill ratio divides by many skills)
and skill-in-description matching is noisy - truncated descriptions, and unrelated
roles that happen to list common tools. The reliable signal is the VACANCY TITLE:

- ``python`` / ``backend`` in the title = this is the candidate's role (+40).
- a generic dev word (разработчик / developer) alone is too broad (+10).
- a clearly-different specialization in the title (php / java / qa / аналитик /
  ml / devops …) is a hard mismatch (−50).
- how many of the resume's skills (multi-word, matched as substrings) appear in
  the title + description is a secondary boost (×5, capped).

This separated real Python-backend roles (40-80) from noise (0-20) cleanly with a
threshold of 30. Keyword include/exclude (``domain/filters.py``) is the user's
primary Mode-1 filter; this is the secondary "does the stack fit" gate + ranking.
"""

from __future__ import annotations

# Strong signal: the vacancy title names the candidate's actual role.
_STRONG_ROLE = ("python", "backend", "бэкенд", "бекенд")
# Weak signal: a dev title without the specific stack (could be any developer).
_GENERIC_ROLE = ("разработчик", "developer", "программист", "инженер-программист")
# Clearly-different specialization in the TITLE -> hard mismatch for a Python backend.
_NEGATIVE_TITLE = (
    "php", "frontend", "фронтенд", "1с", "1c", "qa", "тестировщик", "автотест",
    "аналитик", "analyst", "golang", "java", "kotlin", "c++", "c#", ".net", "ios",
    "android", "верстальщик", "дизайнер", "преподавател", "учител", "администратор",
    "консультант", "security", "безопасн", "embedded", "data scientist", "сайентист",
    "data engineer", "devops", "sre", " go ", " ml ", "ml/llm", "риск",
)

_STRONG_WEIGHT = 40
_GENERIC_WEIGHT = 10
_SKILL_WEIGHT = 5
_SKILL_CAP = 40
_NEGATIVE_PENALTY = 50


def algorithmic_fit(
    resume_skills: list[str], *, title: str, text: str
) -> tuple[int, list[str]]:
    """Score 0-100 how well the resume fits this vacancy, with reasons (pure).

    ``resume_skills`` are the resume's skills (kept as-is; matched as substrings so
    multi-word skills like "Django Rest Framework" / "REST API" match). ``text`` is
    the vacancy's full (enriched) description; ``title`` its title.
    """
    title_l = f" {title.lower()} "
    haystack = f" {title} {text} ".lower()
    matched = [s for s in resume_skills if len(s) >= 2 and s.lower() in haystack]

    stack = min(len(matched) * _SKILL_WEIGHT, _SKILL_CAP)
    strong = _STRONG_WEIGHT if any(w in title_l for w in _STRONG_ROLE) else 0
    generic = _GENERIC_WEIGHT if (not strong and any(w in title_l for w in _GENERIC_ROLE)) else 0
    negative = -_NEGATIVE_PENALTY if any(w in title_l for w in _NEGATIVE_TITLE) else 0

    score = max(0, min(100, stack + strong + generic + negative))

    reasons: list[str] = []
    if strong:
        reasons.append("Роль в названии совпадает с профилем (Python/Backend).")
    elif generic:
        reasons.append("Название — разработка, но без явного Python/Backend.")
    if matched:
        reasons.append(f"Совпало навыков: {len(matched)} ({', '.join(matched[:5])}).")
    else:
        reasons.append("Навыки из резюме не найдены в тексте вакансии.")
    if negative:
        reasons.append("В названии — другая специализация.")
    return score, reasons
