"""Robust JSON-object extraction from an LLM reply (CONVENTIONS §1, pure).

Reasoning-style models (e.g. the Timeweb ``deepseek`` agent) emit their chain of
thought first, often with intermediate ```json blocks, then the final answer -
so a naive "first ``{`` .. last ``}``" slice captures the reasoning and fails to
parse. This picks the LAST fenced ```json block (the final answer), falling back
to the last balanced ``{...}`` object, then the naive slice. Shared by every AI
JSON boundary (screening, resume authoring/tailoring).
"""

from __future__ import annotations

import re

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def extract_json_object(text: str) -> str:
    """Best-effort JSON-object substring from a model reply (may still be re-parsed)."""
    fences = _FENCE_RE.findall(text)
    if fences:
        return fences[-1].strip()
    balanced = _last_balanced_object(text)
    if balanced:
        return balanced
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _last_balanced_object(text: str) -> str | None:
    """The last top-level balanced ``{...}`` block (ignoring braces inside strings)."""
    end = text.rfind("}")
    while end != -1:
        depth = 0
        in_string = False
        for i in range(end, -1, -1):
            ch = text[i]
            if in_string:
                # walking backwards: a quote not preceded by a backslash ends the string
                if ch == '"' and not _escaped_backwards(text, i):
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "}":
                depth += 1
            elif ch == "{":
                depth -= 1
                if depth == 0:
                    return text[i : end + 1]
        end = text.rfind("}", 0, end)
    return None


def _escaped_backwards(text: str, quote_index: int) -> bool:
    """True if the quote at ``quote_index`` is escaped (odd run of backslashes)."""
    backslashes = 0
    j = quote_index - 1
    while j >= 0 and text[j] == "\\":
        backslashes += 1
        j -= 1
    return backslashes % 2 == 1
