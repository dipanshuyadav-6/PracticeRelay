"""PRD 2: the structured account brief. Every field points to its source interaction."""

from dataclasses import dataclass
from datetime import date

from practice_relay.config import AttentionWeights
from practice_relay.data.models import Account, Contact, Interaction, Signal
from practice_relay.services.attention import Attention, assess_account, last_ask, primary_contact


@dataclass
class Brief:
    attention: Attention
    stage: str
    health: str | None
    primary_contact: Contact | None
    last_contact: Interaction | None
    last_ask: Interaction | None
    open_items: list[Signal]
    deadlines: list[Signal]
    tags: list[Signal]
    hold: Signal | None


def build_brief(account: Account, today: date, w: AttentionWeights) -> Brief:
    a = assess_account(account, today, w)
    active = [s for s in account.signals if s.active]
    return Brief(
        attention=a,
        stage=a.stage,
        health=a.health,
        primary_contact=primary_contact(account),
        last_contact=a.last_contact,
        last_ask=last_ask(account.interactions),
        open_items=[s for s in active if s.kind == "open_item"],
        deadlines=[s for s in active if s.kind == "deadline"],
        tags=[s for s in active if s.kind == "tag"],
        hold=a.hold,
    )
