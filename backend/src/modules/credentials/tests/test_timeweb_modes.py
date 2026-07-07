"""Unit tests for Timeweb connection-mode normalization (pure, no I/O)."""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.credentials.domain.rules import normalize_meta


def test_agent_mode_builds_per_agent_base_url():
    meta = normalize_meta("timeweb", {"agent_id": "bot-uuid-9"})
    assert meta["mode"] == "agent"
    assert meta["base_url"] == (
        "https://agent.timeweb.cloud/api/v1/cloud-ai/agents/bot-uuid-9/v1"
    )


def test_agent_mode_requires_agent_id():
    with pytest.raises(BadRequestError) as exc:
        normalize_meta("timeweb", {"mode": "agent"})
    assert exc.value.code == "timeweb_agent_id_missing"


def test_gateway_mode_uses_gateway_base_and_needs_model():
    meta = normalize_meta("timeweb", {"mode": "gateway", "model": "some-model"})
    assert meta["base_url"] == "https://api.timeweb.ai/v1"
    assert "agent_id" not in meta


def test_gateway_mode_requires_model():
    with pytest.raises(BadRequestError) as exc:
        normalize_meta("timeweb", {"mode": "gateway"})
    assert exc.value.code == "timeweb_model_missing"


def test_invalid_mode_rejected():
    with pytest.raises(BadRequestError) as exc:
        normalize_meta("timeweb", {"mode": "nonsense", "agent_id": "x"})
    assert exc.value.code == "timeweb_mode_invalid"


def test_explicit_base_url_passes_through():
    meta = normalize_meta("timeweb", {"base_url": "https://custom/v1"})
    assert meta["base_url"] == "https://custom/v1"


def test_other_providers_untouched():
    meta = normalize_meta("openai", {"model": "gpt-4o"})
    assert meta == {"model": "gpt-4o"}
