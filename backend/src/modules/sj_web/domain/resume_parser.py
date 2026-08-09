"""Extract the applicant's own SuperJob resume ids from the cabinet HTML.

SuperJob's own-resumes cabinet (``/user/resume/``) is server-rendered and has no
clean jsapi3 list endpoint, but the resume ids are embedded in the page markup
(``resume/<id>`` / ``resume":<id>`` references). Pull them out so the UI can
auto-detect the resume to apply with instead of asking the user to paste an id.
Pure parsing, no I/O (CONVENTIONS §1).
"""

from __future__ import annotations

import html as _html
import re

# SuperJob references a resume two ways (spelled "resume" in JSON, "rezume" in
# URL slugs), so match both: JSON/attr refs (``"resume":56636149``,
# ``resume/56636149``) and cabinet edit-link slugs (``/rezume/<slug>-56636149.html``).
_RESUME_ID_RES = (
    re.compile(r"re[sz]ume[\\/\"':\s]+(\d{6,})"),
    re.compile(r"/re[sz]ume/[a-z0-9-]*?(\d{6,})\.html"),
)


def extract_resume_ids(html: str) -> list[str]:
    """Return the owner's resume ids found in the cabinet HTML, de-duplicated.

    Order-preserving so the first id is the primary resume the UI defaults to.
    """
    text = _html.unescape(html)
    seen: dict[str, None] = {}
    for pattern in _RESUME_ID_RES:
        for match in pattern.finditer(text):
            seen.setdefault(match.group(1), None)
    return list(seen)
