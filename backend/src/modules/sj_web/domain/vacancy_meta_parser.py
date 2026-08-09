"""Extract salary / canonical url / publish date from a SuperJob vacancy page.

SuperJob's vacancy page is a server-rendered React app with obfuscated class
names, so the DOM body is not a stable parse target. Its ``og:``/``meta`` tags,
however, are clean and stable (they exist for social/preview cards) and carry
exactly what the pipeline needs to enrich a thin search row:

    og:title       "Вакансия <title> в <city>, работа в компании <company>, ..."
    og:description "Вакансия <title> в компании <company>, зарплата 45 000 - 80 000 руб, ..."
    og:url         canonical https://www.superjob.ru/vakansii/<slug>-<id>.html

Salary appears as a range ("45 000 - 80 000 руб"), one-sided ("от 45 000 руб" /
"до 80 000 руб"), a single figure, or the literal "по договорённости" (no
number). Pure parsing, no I/O (CONVENTIONS §1).
"""

from __future__ import annotations

import html as _html
import re
from dataclasses import dataclass

_META_RE_TMPL = (
    r"<meta[^>]+(?:property|name)=[\"']{key}[\"'][^>]*content=[\"']([^\"']*)[\"']"
)
_SALARY_RE = re.compile(r"зарплата\s+([^,.;]+)", re.IGNORECASE)
_NUM_RE = re.compile(r"\d[\d\s  ]*\d|\d")
_CURRENCY = (
    ("руб", "RUB"), ("₽", "RUB"), ("usd", "USD"), ("$", "USD"),
    ("eur", "EUR"), ("€", "EUR"),
)


@dataclass(slots=True)
class SjVacancyMeta:
    """Salary + canonical fields recovered from a vacancy page's meta tags."""

    url: str | None = None
    title: str | None = None
    salary_from: int | None = None
    salary_to: int | None = None
    currency: str | None = None
    description: str | None = None


def parse_vacancy_meta(html: str) -> SjVacancyMeta:
    """Recover salary/url/title/summary from a vacancy page's ``og:``/meta tags."""
    url = _meta(html, "og:url")
    title = _clean_title(_meta(html, "og:title"))
    description = _meta(html, "og:description") or _meta(html, "description")
    salary_from, salary_to, currency = _parse_salary(description or "")
    return SjVacancyMeta(
        url=url or None,
        title=title or None,
        salary_from=salary_from,
        salary_to=salary_to,
        currency=currency,
        description=description or None,
    )


def _meta(html: str, key: str) -> str | None:
    match = re.search(_META_RE_TMPL.format(key=re.escape(key)), html, re.IGNORECASE)
    return _html.unescape(match.group(1)).strip() if match else None


def _clean_title(raw: str | None) -> str | None:
    """``og:title`` reads "Вакансия <title> в <city>, работа ..." - take <title>."""
    if not raw:
        return None
    text = re.sub(r"^Вакансия\s+", "", raw, flags=re.IGNORECASE)
    return re.split(r"\s+в\s+|,", text)[0].strip() or None


def _parse_salary(text: str) -> tuple[int | None, int | None, str | None]:
    """Parse the "зарплата ..." clause into (from, to, currency)."""
    match = _SALARY_RE.search(text)
    if not match:
        return None, None, None
    clause = match.group(1).strip()
    low = clause.lower()
    if "договор" in low:  # "по договорённости" - no figure
        return None, None, None
    currency = next((code for token, code in _CURRENCY if token in low), None)
    numbers = [_to_int(n) for n in _NUM_RE.findall(clause)]
    numbers = [n for n in numbers if n is not None]
    if not numbers:
        return None, None, currency
    if len(numbers) >= 2:
        return numbers[0], numbers[1], currency
    only = numbers[0]
    if low.startswith("до"):  # "до 80 000 руб" - upper bound only
        return None, only, currency
    return only, None, currency  # single figure or "от N" - lower bound


def _to_int(raw: str) -> int | None:
    digits = re.sub(r"[^\d]", "", raw)
    return int(digits) if digits else None
