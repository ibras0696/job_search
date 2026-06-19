"""Unit tests for AI task→model routing (TZ §24.3, CONVENTIONS §5).

Pure config logic: model-class per task, provider model resolution, overrides.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.routing import AiTask, ModelClass, model_class_for, resolve_model


def test_task_model_class_matches_tz_table():
    assert model_class_for(AiTask.COVER_LETTER) is ModelClass.STRONG
    assert model_class_for(AiTask.RESUME_ANALYZE) is ModelClass.STRONG
    assert model_class_for(AiTask.MATCH) is ModelClass.MEDIUM
    assert model_class_for(AiTask.SCORE_BATCH) is ModelClass.CHEAP


def test_resolve_model_uses_provider_defaults():
    assert resolve_model("anthropic", AiTask.COVER_LETTER) == "claude-opus-4-8"
    assert resolve_model("anthropic", AiTask.SCORE_BATCH) == "claude-haiku-4-5"
    assert resolve_model("openai", AiTask.COVER_LETTER) == "gpt-4o"


def test_resolve_model_user_override_wins():
    assert resolve_model("anthropic", AiTask.MATCH, override="custom-model") == "custom-model"


def test_resolve_model_unknown_provider_raises():
    with pytest.raises(BadRequestError) as exc:
        resolve_model("nonexistent", AiTask.MATCH)
    assert exc.value.code == "model_unresolved"
