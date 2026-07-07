"""Unit tests for the OpenAI JSON-blob parser (pure, no I/O)."""

from __future__ import annotations

import base64
import json

import pytest

from src.common.exceptions import BadRequestError
from src.modules.credentials.domain.openai_account_import import parse_openai_account_json
from src.modules.credentials.domain.openai_import import parse_openai_json


def test_parses_flat_blob_with_extras():
    raw = '{"api_key": "sk-ABC123", "base_url": "https://api.openai.com/v1", "model": "gpt-4o"}'
    parsed = parse_openai_json(raw)
    assert parsed.api_key == "sk-ABC123"
    assert parsed.base_url == "https://api.openai.com/v1"
    assert parsed.model == "gpt-4o"


def test_parses_nested_and_alternate_keys():
    raw = '{"openai": {"OPENAI_API_KEY": "sk-NESTED9", "organization": "org-42"}}'
    parsed = parse_openai_json(raw)
    assert parsed.api_key == "sk-NESTED9"
    assert parsed.organization == "org-42"


def test_to_payload_meta_splits_secret_from_meta():
    parsed = parse_openai_json('{"apiKey": "sk-XY", "model": "gpt-4o-mini"}')
    payload, meta = parsed.to_payload_meta()
    assert payload == {"api_key": "sk-XY"}
    assert meta == {"model": "gpt-4o-mini"}


def test_missing_key_is_rejected():
    with pytest.raises(BadRequestError) as exc:
        parse_openai_json('{"foo": "bar"}')
    assert exc.value.code == "openai_key_not_found"


def test_invalid_json_is_rejected():
    with pytest.raises(BadRequestError) as exc:
        parse_openai_json("not json{")
    assert exc.value.code == "invalid_json"


def test_openai_account_json_accepts_chatgpt_export_shape():
    raw = """
    {
      "accessToken": "account-token",
      "sessionToken": "session-token",
      "expires": "2026-09-21T11:36:07.876Z",
      "account": {"id": "acct-123", "planType": "plus"}
    }
    """
    parsed = parse_openai_account_json(raw)
    payload, meta = parsed.to_payload_meta()

    assert payload == {
        "access_token": "account-token",
        "session_token": "session-token",
        "expires_at": "2026-09-21T11:36:07.876Z",
    }
    assert meta["account_id"] == "acct-123"
    assert meta["token_source"] == "account_json"


def test_openai_account_json_rejects_web_session_token_without_refresh():
    token = _jwt({"client_id": "app_X8zY6vW2pQ9tR3dE7nK1jL5gH"})
    raw = json.dumps({"accessToken": token, "sessionToken": "browser-session"})

    with pytest.raises(BadRequestError) as exc:
        parse_openai_account_json(raw)

    assert exc.value.code == "openai_account_token_invalid"


def _jwt(payload: dict) -> str:
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{encoded}.signature"
