"""Unit tests for the hh chat-list -> negotiation state parser (CONVENTIONS §5).

Fixtures are trimmed from a real captured ``chatik/api/chats`` payload: an
employer discard ("К сожалению..."), an active reply, a view-only chat, and an
untouched send. Pure function, no DB or network.
"""

from __future__ import annotations

from src.modules.applications.domain.stages import FunnelStage
from src.modules.hh_web.domain.negotiations import parse_negotiation_states

_APPLICANT = "168285976"

_PAYLOAD = {
    "chats": {
        "items": [
            {
                "id": 1,
                "type": "NEGOTIATION",
                "resources": {"VACANCY": ["134847445"]},
                "currentParticipantId": _APPLICANT,
                "lastMessage": {
                    "text": "К сожалению, сейчас мы не готовы рассмотреть Вас.",
                    "participantId": "168362260",
                    "workflowTransition": {"applicantState": "DISCARD", "declinedByApplicant": False},
                },
                "lastViewedByOpponentMessageId": 111,
            },
            {
                "id": 2,
                "type": "NEGOTIATION",
                "resources": {"VACANCY": ["134539762"]},
                "currentParticipantId": _APPLICANT,
                "lastMessage": {
                    "text": "Направила ваше резюме руководителю.",
                    "participantId": "128590449",
                    "workflowTransition": None,
                },
                "lastViewedByOpponentMessageId": 222,
            },
            {
                "id": 3,
                "type": "NEGOTIATION",
                "resources": {"VACANCY": ["555000001"]},
                "currentParticipantId": _APPLICANT,
                "lastMessage": {
                    "text": "Здравствуйте! Актуальна ли вакансия?",
                    "participantId": _APPLICANT,
                    "workflowTransition": None,
                },
                "lastViewedByOpponentMessageId": 333,
            },
            {
                "id": 4,
                "type": "NEGOTIATION",
                "resources": {"VACANCY": ["555000002"]},
                "currentParticipantId": _APPLICANT,
                "lastMessage": {"text": "Отклик отправлен", "participantId": _APPLICANT},
                "lastViewedByOpponentMessageId": None,
            },
            {
                # Not a negotiation (direct employer chat) - must be ignored.
                "id": 5,
                "type": "COMMON",
                "resources": {"EMPLOYER": ["5331842"]},
                "currentParticipantId": _APPLICANT,
                "lastMessage": {"text": "Написала вам в телеграм."},
            },
        ]
    }
}


def test_parses_states_by_vacancy() -> None:
    states = {s.vacancy_id: s.stage for s in parse_negotiation_states(_PAYLOAD)}

    assert states["134847445"] == FunnelStage.REJECTED  # employer discard
    assert states["134539762"] == FunnelStage.REPLIED  # employer replied, no decision
    assert states["555000001"] == FunnelStage.VIEWED  # only viewed, last word is ours
    assert states["555000002"] == FunnelStage.SENT  # nothing happened yet


def test_ignores_non_negotiation_chats() -> None:
    vacancy_ids = {s.vacancy_id for s in parse_negotiation_states(_PAYLOAD)}
    assert "5331842" not in vacancy_ids
    assert len(vacancy_ids) == 4


def test_empty_payload_is_safe() -> None:
    assert parse_negotiation_states({}) == []
    assert parse_negotiation_states({"chats": {"items": []}}) == []


def test_invitation_state_maps_to_invited() -> None:
    payload = {
        "chats": {
            "items": [
                {
                    "type": "NEGOTIATION",
                    "resources": {"VACANCY": ["999"]},
                    "currentParticipantId": _APPLICANT,
                    "lastMessage": {
                        "text": "Приглашаем на интервью!",
                        "participantId": "700",
                        "workflowTransition": {"applicantState": "INVITATION"},
                    },
                }
            ]
        }
    }
    (state,) = parse_negotiation_states(payload)
    assert state.stage == FunnelStage.INVITED
