"""Pure resume business rules - no I/O (CONVENTIONS §1).

Answers *"what is a valid resume source?"*: an upload must carry a file ref, a
text resume must carry non-empty text, and the two are mutually exclusive.
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError
from src.modules.resumes.models import ResumeSourceKind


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
