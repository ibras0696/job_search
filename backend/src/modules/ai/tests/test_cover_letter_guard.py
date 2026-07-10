"""Unit tests for the cover-letter foreign-script guard (CONVENTIONS §5).

Weaker models occasionally leak CJK/Hangul into an otherwise-Russian letter. The
adapter must detect that and regenerate once, falling back to stripping, so a real
employer never receives garbage characters. The provider is faked at the registry
boundary - no network.
"""

from __future__ import annotations

import pytest

from src.modules.ai import cover_letter as cl
from src.modules.ai.llm.base import LLMResult

pytestmark = pytest.mark.asyncio


class _FakeAdapter:
    """Returns each queued text in order across successive complete() calls."""

    def __init__(self, texts: list[str]) -> None:
        self._texts = texts
        self.calls = 0

    async def complete(self, prompt, *, model, **opts):  # noqa: ARG002 - contract signature
        text = self._texts[min(self.calls, len(self._texts) - 1)]
        self.calls += 1
        return LLMResult(text=text, model="fake-model")


async def _generate(monkeypatch, texts: list[str]) -> tuple[cl.CoverLetter, _FakeAdapter]:
    adapter = _FakeAdapter(texts)
    monkeypatch.setattr(cl, "get_provider", lambda _p: adapter)
    letter = await cl.generate_cover_letter(
        resume_content="Python, FastAPI",
        vacancy_title="Python Developer",
        vacancy_text="Компания X. Требуется Python.",
        provider="anthropic",
        api_key="tok",
    )
    return letter, adapter


def test_extract_letter_drops_reasoning_before_separator():
    raw = (
        "Разбор резюме:\n- FastAPI\n- PostgreSQL\nТеперь напишу письмо.\n"
        "---\n"
        "Здравствуйте! Я Python-разработчик. Готов обсудить детали."
    )
    out = cl._extract_letter(raw)
    assert out.startswith("Здравствуйте!")
    assert "Разбор резюме" not in out
    assert "---" not in out


def test_extract_letter_keeps_plain_letter_untouched():
    plain = "Здравствуйте! Я разработчик — и мне интересна ваша вакансия."
    assert cl._extract_letter(plain) == plain


def test_detects_and_strips_foreign_script():
    assert cl._FOREIGN_SCRIPT_RE.search("меня深度ной работой")
    assert not cl._FOREIGN_SCRIPT_RE.search("Здравствуйте! Я разработчик.")
    assert "深" not in cl._strip_foreign("текст 深度 конец")


async def test_clean_first_draft_is_returned_without_retry(monkeypatch):
    letter, adapter = await _generate(monkeypatch, ["Здравствуйте! Я Python-разработчик."])
    assert adapter.calls == 1  # no retry needed
    assert letter.text == "Здравствуйте! Я Python-разработчик."


async def test_foreign_script_triggers_one_retry(monkeypatch):
    letter, adapter = await _generate(
        monkeypatch,
        ["Меня深度 привлекла вакансия", "Здравствуйте! Меня привлекла вакансия."],
    )
    assert adapter.calls == 2  # regenerated once
    assert not cl._FOREIGN_SCRIPT_RE.search(letter.text)
    assert letter.text == "Здравствуйте! Меня привлекла вакансия."


async def test_persistent_foreign_script_is_stripped_as_last_resort(monkeypatch):
    letter, adapter = await _generate(
        monkeypatch, ["плохой 深 текст", "снова 度 плохой текст"]
    )
    assert adapter.calls == 2  # retried once, still bad -> stripped
    assert not cl._FOREIGN_SCRIPT_RE.search(letter.text)
