"""Unit tests for robust LLM JSON extraction (reasoning-model output)."""

from __future__ import annotations

import json

from src.modules.ai.llm.json_extract import extract_json_object


def test_plain_json():
    assert json.loads(extract_json_object('{"a": 1}')) == {"a": 1}


def test_prefers_last_fenced_block_after_reasoning():
    text = (
        "Let me think. Draft: ```json\n{\"role\": \"draft\"}\n```\n"
        "Now final:\n```json\n{\"role\": \"final\", \"skills\": [\"Python\"]}\n```"
    )
    assert json.loads(extract_json_object(text)) == {"role": "final", "skills": ["Python"]}


def test_reasoning_with_braces_then_bare_object():
    text = 'Consider {maybe} and stuff. Final answer:\n{"role": "x", "n": 4}'
    assert json.loads(extract_json_object(text)) == {"role": "x", "n": 4}


def test_braces_inside_strings_do_not_break_balance():
    text = 'prose {"note": "use {curly} here", "ok": true}'
    assert json.loads(extract_json_object(text)) == {"note": "use {curly} here", "ok": True}


def test_no_json_returns_text():
    assert extract_json_object("no object here") == "no object here"
