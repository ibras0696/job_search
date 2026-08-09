"""Pure template cover-letter rendering for the algorithmic engine (no LLM).

Fills a user-provided template (or a sane default) with vacancy + resume values.
Placeholders: ``{vacancy_title} {company} {role} {skills}``. Pure/no-I/O.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

_DEFAULT_TEMPLATE = (
    "Здравствуйте!\n\n"
    "Меня заинтересовала вакансия «{vacancy_title}»{company_suffix}. "
    "Я работаю как {role} и уверенно владею стеком: {skills}. "
    "Опыт напрямую релевантен вашим задачам, и я готов быстро включиться в работу.\n\n"
    "Буду рад обсудить детали на созвоне."
)
_MAX_SKILLS = 12


def render_cover_template(
    template: str | None,
    *,
    vacancy_title: str,
    company: str | None,
    role: str | None,
    skills: Sequence[str] | None,
) -> str:
    """Render the algorithmic-mode cover letter from a template + vacancy/resume.

    An empty template falls back to a sensible default. Unknown ``{placeholders}``
    are left intact rather than raising, so a user template never breaks a send.
    """
    tpl = (template or "").strip() or _DEFAULT_TEMPLATE
    company_name = (company or "").strip()
    values = {
        "vacancy_title": (vacancy_title or "").strip(),
        "company": company_name,
        "company_suffix": f" в компании {company_name}" if company_name else "",
        "role": (role or "").strip() or "специалист",
        "skills": ", ".join(list(skills or [])[:_MAX_SKILLS]),
    }
    for key, value in values.items():
        tpl = tpl.replace("{" + key + "}", value)
    return tpl.strip()
