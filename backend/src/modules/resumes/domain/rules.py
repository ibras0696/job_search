"""Pure resume business rules - no I/O (CONVENTIONS §1).

Answers *"what is a valid resume source?"* and *"how does structured resume meta
map to a canonical text body?"*. No DB, no network, unit-testable.
"""

from __future__ import annotations

import uuid
from typing import Any

from src.common.exceptions import BadRequestError
from src.modules.resumes.models import ResumeSourceKind

# The canonical structured-resume meta shape, mirrored by the frontend builder
# (ResumesPage ``ResumeMeta``). Keeping one shape means the same resume drives the
# builder UI, the match-scoring signals and the cover letter with no translation.
_CONTACT_KEYS = ("name", "role", "email", "phone", "location", "github")


def validate_source(
    kind: ResumeSourceKind, *, file_ref: str | None, raw_text: str | None
) -> None:
    """Reject a source whose content does not match its kind (TZ §5.5)."""
    if kind is ResumeSourceKind.UPLOAD:
        if not file_ref:
            raise BadRequestError(
                "An upload resume requires a non-empty file_ref.",
                code="missing_file_ref",
            )
        if raw_text:
            raise BadRequestError(
                "An upload resume must not carry raw_text.",
                code="conflicting_source",
            )
        return
    # ResumeSourceKind.TEXT
    if not raw_text or not raw_text.strip():
        raise BadRequestError(
            "A text resume requires non-empty raw_text.",
            code="missing_raw_text",
        )
    if file_ref:
        raise BadRequestError(
            "A text resume must not carry a file_ref.",
            code="conflicting_source",
        )


def _str(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _desc(value: Any) -> str:
    """Experience description as text. The AI often returns a LIST of bullets -
    join them one per line instead of dropping them, so the tailored achievements
    actually reach the resume (a bare string is kept as-is)."""
    if isinstance(value, list):
        lines = [s.strip().lstrip("—-•* ").strip() for s in value if isinstance(s, str) and s.strip()]
        return "\n".join(f"— {ln}" for ln in lines if ln)
    return value.strip() if isinstance(value, str) else ""


def _str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [s.strip() for s in value if isinstance(s, str) and s.strip()]
    if isinstance(value, str) and value.strip():
        return [p.strip() for p in value.split(",") if p.strip()]
    return []


def normalize_meta(fields: dict[str, Any], *, existing: dict[str, Any] | None = None) -> dict:
    """Coerce loosely-typed resume fields (AI output / imported) into canonical
    ``meta`` the builder understands. Merges over ``existing`` so a partial import
    keeps whatever the user already had.

    Produces ``contacts, role, summary, skills[], experience[], education[],
    experience_years`` with stable ids on list rows (the UI keys on ``id``).
    """
    base = dict(existing or {})
    contacts_in = fields.get("contacts") if isinstance(fields.get("contacts"), dict) else {}
    contacts = dict(base.get("contacts") or {})
    for key in _CONTACT_KEYS:
        if contacts_in.get(key):
            contacts[key] = _str(contacts_in.get(key))
        contacts.setdefault(key, "")
    if fields.get("role"):
        contacts["role"] = _str(fields.get("role"))

    experience = [
        {
            "id": _str(item.get("id")) or uuid.uuid4().hex[:7],
            "title": _str(item.get("title")),
            "company": _str(item.get("company")),
            "period": _str(item.get("period")),
            "location": _str(item.get("location")),
            "description": _desc(item.get("description")),
        }
        for item in fields.get("experience", [])
        if isinstance(item, dict)
    ]
    education = [
        {
            "id": _str(item.get("id")) or uuid.uuid4().hex[:7],
            "school": _str(item.get("school")),
            "degree": _str(item.get("degree")),
            "period": _str(item.get("period")),
        }
        for item in fields.get("education", [])
        if isinstance(item, dict)
    ]

    meta: dict[str, Any] = {
        **base,
        "contacts": contacts,
        "role": _str(fields.get("role")) or base.get("role", ""),
        "summary": _str(fields.get("summary")) or base.get("summary", ""),
        "skills": _str_list(fields.get("skills")) or base.get("skills", []),
        "experience": experience or base.get("experience", []),
        "education": education or base.get("education", []),
        "template": base.get("template", "minimal"),
        "accent": base.get("accent", "#2f6bff"),
    }
    years = fields.get("experience_years")
    try:
        meta["experience_years"] = max(int(years), 0)
    except (TypeError, ValueError):
        meta["experience_years"] = base.get("experience_years", 0)
    return meta


def render_raw_text(title: str, meta: dict[str, Any]) -> str:
    """Render canonical ``meta`` to a plain-text resume body (mirrors the
    frontend ``metaToRawText``). This is what the AI cover-letter/analyze reads."""
    c = meta.get("contacts") or {}
    lines: list[str] = []
    if _str(c.get("name")):
        lines.append(_str(c.get("name")))
    role = _str(c.get("role")) or _str(meta.get("role"))
    if role:
        lines.append(role)
    contact_line = " | ".join(
        v for v in (_str(c.get("email")), _str(c.get("phone")), _str(c.get("location")), _str(c.get("github"))) if v
    )
    if contact_line:
        lines.append(contact_line)
    if _str(meta.get("summary")):
        lines.extend(["", _str(meta.get("summary"))])
    skills = _str_list(meta.get("skills"))
    if skills:
        lines.extend(["", "Навыки: " + ", ".join(skills)])
    experience = [e for e in meta.get("experience", []) if isinstance(e, dict)]
    if experience:
        lines.extend(["", "Опыт работы:"])
        for e in experience:
            head = " / ".join(v for v in (_str(e.get("title")), _str(e.get("company"))) if v)
            period = _str(e.get("period"))
            loc = _str(e.get("location"))
            suffix = f" ({period}{', ' + loc if loc else ''})" if period or loc else ""
            lines.append(f"- {head}{suffix}")
            if _str(e.get("description")):
                lines.append(f"  {_str(e.get('description'))}")
    education = [ed for ed in meta.get("education", []) if isinstance(ed, dict)]
    if education:
        lines.extend(["", "Образование:"])
        for ed in education:
            deg = ", ".join(v for v in (_str(ed.get("degree")), _str(ed.get("school"))) if v)
            period = _str(ed.get("period"))
            lines.append(f"- {deg}{f' ({period})' if period else ''}")
    return "\n".join(lines).strip() or title


def content_for_analysis(*, raw_text: str | None, file_ref: str | None) -> str:
    """Pick the text the analyzer should reason over (TZ §5.5, §24.3).

    Text resumes analyze their pasted body. Upload resumes have no extracted body
    in this slice, so we hand the analyzer a stable reference to the file.
    """
    if raw_text and raw_text.strip():
        return raw_text.strip()
    if file_ref:
        return f"Resume file reference: {file_ref}"
    raise BadRequestError("Resume has no analyzable content.", code="empty_resume")
