"""Unit tests for the vacancy-screening reply parser (CONVENTIONS §5).

The model returns ``{"selected": [...]}``; the parser must be tolerant of prose,
markdown fences and junk items, and clamp scores. Pure - no network.
"""

from __future__ import annotations

from src.modules.ai.vacancy_screening import _parse_selected


def test_parses_selected_with_scores_and_reasons() -> None:
    text = '{"selected": [{"id": "hh:100", "score": 88, "reason": "стек совпадает"}]}'
    (decision,) = _parse_selected(text)
    assert decision.external_id == "hh:100"
    assert decision.score == 88
    assert decision.reason == "стек совпадает"


def test_tolerates_markdown_fence_and_prose() -> None:
    text = 'Вот результат:\n```json\n{"selected": [{"id": "hh:1", "score": 70}]}\n```'
    (decision,) = _parse_selected(text)
    assert decision.external_id == "hh:1"
    assert decision.reason == ""


def test_empty_selection_and_garbage_are_safe() -> None:
    assert _parse_selected('{"selected": []}') == []
    assert _parse_selected("not json at all") == []
    assert _parse_selected('{"selected": "nope"}') == []


def test_skips_items_without_id_and_clamps_score() -> None:
    text = '{"selected": [{"score": 50}, {"id": "hh:2", "score": 999}]}'
    (decision,) = _parse_selected(text)
    assert decision.external_id == "hh:2"
    assert decision.score == 100  # clamped to 0..100
