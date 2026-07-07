"""Parse an OpenAI connection from a pasted JSON blob (no I/O).

Users can copy a JSON snippet from the OpenAI dashboard / a session export and
paste it; we pull the api key (and optional base_url / model / organization) out
of it rather than making them hand-pick fields. Tolerant of the common key
spellings seen in those exports.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.common.exceptions import BadRequestError

# Accepted spellings, in priority order, for each field we care about.
_API_KEY_KEYS = ("api_key", "apiKey", "OPENAI_API_KEY", "openai_api_key", "key", "secret_key")
_BASE_URL_KEYS = ("base_url", "baseURL", "base_url_override", "OPENAI_BASE_URL", "endpoint")
_MODEL_KEYS = ("model", "model_name", "default_model")
_ORG_KEYS = ("organization", "org", "organization_id", "OPENAI_ORG_ID")


@dataclass(slots=True)
class ParsedOpenAI:
    """Connection fields lifted out of a pasted OpenAI JSON blob."""

    api_key: str
    base_url: str | None = None
    model: str | None = None
    organization: str | None = None

    def to_payload_meta(self) -> tuple[dict[str, str], dict[str, str]]:
        """Split into the encrypted payload (secret) and the plaintext meta."""
        payload = {"api_key": self.api_key}
        meta: dict[str, str] = {}
        if self.base_url:
            meta["base_url"] = self.base_url
        if self.model:
            meta["model"] = self.model
        if self.organization:
            meta["org"] = self.organization
        return payload, meta


def _first(data: dict, keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _flatten(raw: object) -> dict:
    """Merge top-level and one level of nested dicts so keys are easy to find."""
    if not isinstance(raw, dict):
        return {}
    merged: dict = {}
    for key, value in raw.items():
        if isinstance(value, dict):
            merged.update(value)
        else:
            merged[key] = value
    merged.update({k: v for k, v in raw.items() if not isinstance(v, dict)})
    return merged


def parse_openai_json(raw: str) -> ParsedOpenAI:
    """Extract an OpenAI connection from a JSON string, or fail clearly."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise BadRequestError("Not valid JSON.", code="invalid_json") from exc

    flat = _flatten(data)
    api_key = _first(flat, _API_KEY_KEYS)
    if not api_key:
        raise BadRequestError(
            "Could not find an API key in the JSON (looked for api_key / key).",
            code="openai_key_not_found",
        )
    if not api_key.startswith("sk-"):
        raise BadRequestError(
            "OpenAI API-key JSON must contain a Platform key starting with 'sk-'. "
            "Use OpenAI Account for Codex/ChatGPT access tokens.",
            code="openai_api_key_invalid",
        )
    return ParsedOpenAI(
        api_key=api_key,
        base_url=_first(flat, _BASE_URL_KEYS),
        model=_first(flat, _MODEL_KEYS),
        organization=_first(flat, _ORG_KEYS),
    )
