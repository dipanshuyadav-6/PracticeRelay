"""Request bodies and response serializers: the JSON contract the frontend relies on."""

import datetime as dt

from pydantic import BaseModel

from practice_relay.services import records
from practice_relay.services.attention import Attention


class InteractionIn(BaseModel):
    contact_id: str
    type: str
    occurred_at: dt.date
    notes: str


class SignalIn(BaseModel):
    kind: str
    description: str
    source_ids: list[str] = []
    side: str | None = None
    tag: str | None = None
    due_date: dt.date | None = None


class ActionIn(BaseModel):
    action: str
    days: int | None = None


class NoteIn(BaseModel):
    note: str


class NewSignalIn(BaseModel):
    kind: str
    description: str
    side: str | None = None
    tag: str | None = None
    date: dt.date | None = None


class NoteConfirmIn(BaseModel):
    contact_id: str
    type: str
    occurred_at: dt.date
    notes: str
    mode: str = "rules"
    new_signals: list[NewSignalIn] = []
    close_signal_ids: list[str] = []


def signal_json(s) -> dict:
    return {
        "id": s.id,
        "kind": s.kind,
        "side": s.side,
        "tag": s.tag,
        "description": s.description,
        "due_date": s.due_date,
        "source_ids": s.source_ids,
        "origin": s.origin,
        "status": s.status,
    }


def attention_json(a: Attention) -> dict:
    n = a.next_action
    return {
        "id": a.account.id,
        "name": a.account.name,
        "status": a.account.status,
        "score": a.score,
        "urgency": a.urgency,
        "stage": a.stage,
        "health": a.health,
        "days_since": a.days_since,
        "reasons": [
            {"code": r.code, "text": r.text, "points": r.points, "source_ids": r.source_ids}
            for r in a.reasons
        ],
        "next_action": {
            "kind": n.kind,
            "text": n.text,
            "contact": n.contact.name if n.contact else None,
            "channel": n.channel,
            "source_ids": n.source_ids,
        },
        "hold_until": a.hold.due_date if a.hold else None,
        "all_good_reason": a.all_good_reason,
        "suppressed": a.suppressed_by.action if a.suppressed_by else None,
    }


def summary_json(r: records.AccountSummary) -> dict:
    return {
        "id": r.account.id,
        "name": r.account.name,
        "status": r.account.status,
        "contacts": r.contact_count,
        "last_contact": r.last_contact.occurred_at if r.last_contact else None,
        "last_contact_type": r.last_contact.type if r.last_contact else None,
        "days_since": r.days_since,
    }
