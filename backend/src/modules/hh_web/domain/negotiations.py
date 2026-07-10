"""Pure parser: hh.ru chat list -> per-vacancy negotiation state (CONVENTIONS §1).

The reverse-engineered chat API (``chatik.hh.ru/chatik/api/chats``, docs/research
§3.3/§3.6) returns every negotiation ("отклик") as a ``NEGOTIATION`` chat. Each
one carries enough to read back the employer's decision without opening the chat:

- ``resources.VACANCY`` -> the vacancy id we applied to (our ``vacancy_ref``).
- ``lastMessage.workflowTransition.applicantState`` -> the authoritative state
  machine value. ``DISCARD`` is a rejection; invitation/interview values mean the
  employer moved the applicant forward. This is the strongest signal.
- when there is no explicit transition, the interaction itself tells us:
  an employer-authored ``lastMessage`` means they replied; a non-null
  ``lastViewedByOpponentMessageId`` means they at least opened/viewed it.

No I/O here - the HTTP GET lives in ``client.list_chats`` and is mocked at that
boundary in tests. Verified against a real captured chat list (an employer
"К сожалению..." discard surfaces ``applicantState": "DISCARD"``).
"""

from __future__ import annotations

from dataclasses import dataclass

from src.modules.applications.domain.stages import FunnelStage

_NEGOTIATION = "NEGOTIATION"
# applicantState substrings that mean the employer moved the applicant forward
# (invited to an interview / next step). hh uses several concrete values across
# the pipeline; matching on substrings keeps us robust to ones we haven't seen.
_INVITE_MARKERS = ("INVIT", "INTERVIEW", "PHONE", "HIRED", "OFFER", "ASSESSMENT")


@dataclass(slots=True)
class NegotiationState:
    """The reconciled funnel stage of one vacancy's negotiation, from hh."""

    vacancy_id: str
    stage: FunnelStage
    last_message: str | None = None


def parse_negotiation_states(payload: dict) -> list[NegotiationState]:
    """Map an hh chat-list JSON payload to a negotiation state per vacancy."""
    items = ((payload or {}).get("chats") or {}).get("items") or []
    states: list[NegotiationState] = []
    for chat in items:
        state = _state_for_chat(chat)
        if state is not None:
            states.append(state)
    return states


def _state_for_chat(chat: object) -> NegotiationState | None:
    if not isinstance(chat, dict) or chat.get("type") != _NEGOTIATION:
        return None
    vacancy_ids = (chat.get("resources") or {}).get("VACANCY") or []
    if not vacancy_ids:
        return None
    vacancy_id = str(vacancy_ids[0])
    last = chat.get("lastMessage") or {}
    stage = _decided_stage(chat, last)
    return NegotiationState(vacancy_id=vacancy_id, stage=stage, last_message=last.get("text"))


def _decided_stage(chat: dict, last_message: dict) -> FunnelStage:
    transition = last_message.get("workflowTransition") or {}
    explicit = _stage_from_transition(str(transition.get("applicantState") or ""))
    if explicit is not None:
        return explicit
    # No explicit employer decision on the last message: infer from interaction.
    current_participant = str(chat.get("currentParticipantId") or "")
    sender = str(last_message.get("participantId") or "")
    if sender and sender != current_participant:
        return FunnelStage.REPLIED
    if chat.get("lastViewedByOpponentMessageId"):
        return FunnelStage.VIEWED
    return FunnelStage.SENT


def _stage_from_transition(applicant_state: str) -> FunnelStage | None:
    state = applicant_state.upper()
    if not state:
        return None
    if "DISCARD" in state:
        return FunnelStage.REJECTED
    if any(marker in state for marker in _INVITE_MARKERS):
        return FunnelStage.INVITED
    return None
