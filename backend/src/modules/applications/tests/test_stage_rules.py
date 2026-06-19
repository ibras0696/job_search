"""Focused unit tests for funnel transition rules (CONVENTIONS §5, TZ §9.2).

Pure domain logic with many branches, so it earns its own unit test - no DB.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError
from src.modules.applications.domain import rules
from src.modules.applications.domain.stages import FunnelStage

_LEGAL = [
    (FunnelStage.DRAFT, FunnelStage.SENT),
    (FunnelStage.DRAFT, FunnelStage.FAILED),
    (FunnelStage.SENT, FunnelStage.VIEWED),
    (FunnelStage.SENT, FunnelStage.REPLIED),
    (FunnelStage.SENT, FunnelStage.REJECTED),
    (FunnelStage.VIEWED, FunnelStage.REPLIED),
    (FunnelStage.REPLIED, FunnelStage.INVITED),
    (FunnelStage.REPLIED, FunnelStage.REJECTED),
]

_ILLEGAL = [
    (FunnelStage.DRAFT, FunnelStage.INVITED),
    (FunnelStage.SENT, FunnelStage.INVITED),
    (FunnelStage.VIEWED, FunnelStage.SENT),
    (FunnelStage.INVITED, FunnelStage.REPLIED),
    (FunnelStage.REJECTED, FunnelStage.SENT),
    (FunnelStage.FAILED, FunnelStage.SENT),
]


@pytest.mark.parametrize(("current", "target"), _LEGAL)
def test_legal_transitions_pass(current, target):
    assert rules.can_transition(current, target) is True
    rules.ensure_transition(current, target)  # must not raise


@pytest.mark.parametrize(("current", "target"), _ILLEGAL)
def test_illegal_transitions_rejected(current, target):
    assert rules.can_transition(current, target) is False
    with pytest.raises(BadRequestError) as exc:
        rules.ensure_transition(current, target)
    assert exc.value.code == "illegal_transition"


def test_same_stage_is_rejected():
    with pytest.raises(BadRequestError) as exc:
        rules.ensure_transition(FunnelStage.SENT, FunnelStage.SENT)
    assert exc.value.code == "stage_unchanged"


def test_terminal_stages_have_no_exits():
    for terminal in (FunnelStage.INVITED, FunnelStage.REJECTED, FunnelStage.FAILED):
        assert rules.is_terminal(terminal) is True
    for active in (FunnelStage.DRAFT, FunnelStage.SENT, FunnelStage.VIEWED, FunnelStage.REPLIED):
        assert rules.is_terminal(active) is False
