"""Pure match-score domain - no I/O (CONVENTIONS §1, §5; TZ §5.7, §12.3).

Answers *"how well does this resume fit this vacancy?"*. Pure functions with many
branches, fully unit-testable without a DB or network. The service orchestrates
(fetch vacancies, persist nothing here); the scoring rule lives here.

The score is a 0-100 integer built from three weighted signals:

- skills overlap  (weight 55) - fraction of the vacancy's required skills the
  resume covers; this is the strongest signal of a technical fit.
- title affinity  (weight 30) - token overlap between the resume title/role and
  the vacancy title (e.g. "backend python" vs "Python Backend Engineer").
- experience fit  (weight 15) - whether the resume's years of experience meet the
  vacancy's minimum; partial credit below the bar, full credit at/above it.

Each signal also yields a short human-readable reason so the UI can explain
*why* a vacancy ranked where it did (TZ §5.7 "pochemu podhodit").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Signal weights. They sum to 100 so a perfect match across every signal is 100.
_WEIGHT_SKILLS = 55
_WEIGHT_TITLE = 30
_WEIGHT_EXPERIENCE = 15

# Tokens too generic to carry title-affinity meaning; ignored when comparing.
_TITLE_STOPWORDS = frozenset(
    {"a", "an", "the", "and", "or", "of", "for", "to", "in", "engineer", "developer"}
)

_TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


@dataclass(slots=True, frozen=True)
class ResumeSignals:
    """Resume side of the match - extracted, normalised, no I/O."""

    skills: frozenset[str] = field(default_factory=frozenset)
    title_tokens: frozenset[str] = field(default_factory=frozenset)
    experience_years: int = 0


@dataclass(slots=True, frozen=True)
class VacancySignals:
    """Vacancy side of the match - extracted, normalised, no I/O."""

    required_skills: frozenset[str] = field(default_factory=frozenset)
    title_tokens: frozenset[str] = field(default_factory=frozenset)
    min_experience_years: int = 0
    # All meaningful tokens from the vacancy's free text (title + requirement /
    # responsibility / description). Used as a fallback skill signal for sources
    # that never return a structured skill list (hh's vacancy list is one - it
    # only carries requirement/responsibility snippets, not `key_skills`), so the
    # resume's stack still influences the score instead of everyone getting a
    # free full-marks skills component.
    text_tokens: frozenset[str] = field(default_factory=frozenset)


@dataclass(slots=True, frozen=True)
class MatchResult:
    """Outcome of scoring one resume against one vacancy."""

    score: int
    reasons: list[str]


def normalize_skill(skill: str) -> str:
    """Lowercase + trim a skill so 'Python ' and 'python' compare equal."""
    return skill.strip().lower()


def tokenize(text: str) -> frozenset[str]:
    """Split free text into meaningful lowercase tokens, dropping stopwords."""
    tokens = _TOKEN_RE.findall(text.lower())
    return frozenset(t for t in tokens if t not in _TITLE_STOPWORDS)


def _normalize_skills(skills: list[str]) -> frozenset[str]:
    return frozenset(s for s in (normalize_skill(x) for x in skills) if s)


def build_resume_signals(
    *, skills: list[str], title: str, experience_years: int
) -> ResumeSignals:
    """Pure constructor: normalise raw resume fields into match signals."""
    return ResumeSignals(
        skills=_normalize_skills(skills),
        title_tokens=tokenize(title),
        experience_years=max(experience_years, 0),
    )


def build_vacancy_signals(
    *, required_skills: list[str], title: str, min_experience_years: int, text: str = ""
) -> VacancySignals:
    """Pure constructor: normalise raw vacancy fields into match signals.

    ``text`` is the vacancy's free description (requirement/responsibility
    snippets); it feeds ``text_tokens`` for the fallback skill match.
    """
    return VacancySignals(
        required_skills=_normalize_skills(required_skills),
        title_tokens=tokenize(title),
        min_experience_years=max(min_experience_years, 0),
        text_tokens=tokenize(f"{title} {text}"),
    )


def _skills_component(resume: ResumeSignals, vacancy: VacancySignals) -> tuple[float, str]:
    """Skills fit (0-1), plus a reason.

    Two modes: when the vacancy declares a structured skill list, score the
    fraction of *its* requirements the resume covers. When it does not (hh's
    vacancy list never does), fall back to how much of the *resume's* stack the
    vacancy text mentions - otherwise every such vacancy would get a free 1.0
    and the resume's stack would not affect ranking at all.
    """
    if vacancy.required_skills:
        matched = resume.skills & vacancy.required_skills
        ratio = len(matched) / len(vacancy.required_skills)
        if matched:
            shown = ", ".join(sorted(matched)[:5])
            reason = f"Совпадение {len(matched)}/{len(vacancy.required_skills)} навыков: {shown}."
        else:
            reason = "Требуемые навыки не совпадают с резюме."
        return ratio, reason

    if resume.skills and vacancy.text_tokens:
        matched = resume.skills & vacancy.text_tokens
        ratio = len(matched) / len(resume.skills)
        if matched:
            shown = ", ".join(sorted(matched)[:5])
            reason = f"Вакансия упоминает {len(matched)}/{len(resume.skills)} навыков из резюме: {shown}."
        else:
            reason = "В тексте вакансии не найдено навыков из резюме."
        return ratio, reason

    return 1.0, "Вакансия не указывает конкретных требований к стеку."


def _title_component(resume: ResumeSignals, vacancy: VacancySignals) -> tuple[float, str]:
    """Token overlap (0-1) between resume and vacancy titles, plus a reason."""
    if not vacancy.title_tokens or not resume.title_tokens:
        return 0.0, "Недостаточно данных для оценки совпадения по роли."
    overlap = resume.title_tokens & vacancy.title_tokens
    ratio = len(overlap) / len(vacancy.title_tokens)
    if overlap:
        return ratio, f"Роль совпадает по словам: {', '.join(sorted(overlap)[:5])}."
    return 0.0, "Роль в вакансии не пересекается с позицией в резюме."


def _experience_component(resume: ResumeSignals, vacancy: VacancySignals) -> tuple[float, str]:
    """Experience fit (0-1): partial credit below the bar, full at/above it."""
    required = vacancy.min_experience_years
    if required <= 0:
        return 1.0, "Требования к опыту не указаны."
    if resume.experience_years >= required:
        return 1.0, f"Опыт соответствует: {required}+ лет."
    ratio = resume.experience_years / required
    return ratio, (
        f"Опыт {resume.experience_years} из {required} требуемых лет."
    )


def score_match(resume: ResumeSignals, vacancy: VacancySignals) -> MatchResult:
    """Compute a 0-100 match score with human-readable reasons (pure)."""
    skills_ratio, skills_reason = _skills_component(resume, vacancy)
    title_ratio, title_reason = _title_component(resume, vacancy)
    exp_ratio, exp_reason = _experience_component(resume, vacancy)

    raw = (
        skills_ratio * _WEIGHT_SKILLS
        + title_ratio * _WEIGHT_TITLE
        + exp_ratio * _WEIGHT_EXPERIENCE
    )
    score = max(0, min(100, round(raw)))
    return MatchResult(score=score, reasons=[skills_reason, title_reason, exp_reason])
