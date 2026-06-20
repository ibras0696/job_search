"""Unit tests for the pure 152-FZ consent rules (CONVENTIONS §5, TZ §10).

Domain rules carry many branches (active / not-granted / revoked / missing,
gated vs ungated actions), so they get focused unit tests with no DB or network.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import ForbiddenError
from src.modules.compliance.domain.consent_types import ConsentType
from src.modules.compliance.domain.rules import (
    ConsentState,
    ensure_consent,
    is_consent_active,
    required_consent,
    requires_consent,
)


def _state(t: ConsentType, *, granted: bool, revoked: bool) -> ConsentState:
    return ConsentState(consent_type=t, granted=granted, revoked=revoked)


def test_active_when_granted_and_not_revoked():
    states = [_state(ConsentType.PERSONAL_DATA, granted=True, revoked=False)]
    assert is_consent_active(states, ConsentType.PERSONAL_DATA) is True


def test_inactive_when_revoked():
    states = [_state(ConsentType.PERSONAL_DATA, granted=True, revoked=True)]
    assert is_consent_active(states, ConsentType.PERSONAL_DATA) is False


def test_inactive_when_not_granted():
    states = [_state(ConsentType.PERSONAL_DATA, granted=False, revoked=False)]
    assert is_consent_active(states, ConsentType.PERSONAL_DATA) is False


def test_inactive_when_missing():
    states = [_state(ConsentType.MARKETING, granted=True, revoked=False)]
    assert is_consent_active(states, ConsentType.PERSONAL_DATA) is False


def test_inactive_on_empty():
    assert is_consent_active([], ConsentType.PERSONAL_DATA) is False


def test_active_picks_the_matching_type_only():
    states = [
        _state(ConsentType.MARKETING, granted=True, revoked=False),
        _state(ConsentType.PERSONAL_DATA, granted=True, revoked=False),
    ]
    assert is_consent_active(states, ConsentType.AUTO_APPLY) is False
    assert is_consent_active(states, ConsentType.MARKETING) is True


def test_required_consent_maps_sensitive_actions():
    assert required_consent("application.create") is ConsentType.PERSONAL_DATA
    assert required_consent("resume.analyze") is ConsentType.PERSONAL_DATA
    assert required_consent("data.export") is ConsentType.PERSONAL_DATA


def test_required_consent_none_for_ungated_action():
    assert required_consent("dashboard.view") is None
    assert requires_consent("dashboard.view") is False
    assert requires_consent("application.create") is True


def test_ensure_consent_passes_when_active():
    states = [_state(ConsentType.PERSONAL_DATA, granted=True, revoked=False)]
    ensure_consent(states, "application.create")  # no raise


def test_ensure_consent_noop_for_ungated_action():
    ensure_consent([], "dashboard.view")  # ungated: no raise even with no consents


def test_ensure_consent_raises_when_missing():
    with pytest.raises(ForbiddenError) as exc:
        ensure_consent([], "application.create")
    assert exc.value.code == "consent_required"


def test_ensure_consent_raises_when_revoked():
    states = [_state(ConsentType.PERSONAL_DATA, granted=True, revoked=True)]
    with pytest.raises(ForbiddenError) as exc:
        ensure_consent(states, "resume.analyze")
    assert exc.value.code == "consent_required"


def test_ensure_consent_raises_when_not_granted():
    states = [_state(ConsentType.PERSONAL_DATA, granted=False, revoked=False)]
    with pytest.raises(ForbiddenError):
        ensure_consent(states, "data.export")
