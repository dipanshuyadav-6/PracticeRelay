"""Owner-facing operations on signals (open items, holds, deadlines, tags)."""

import json
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from practice_relay.config import AttentionWeights
from practice_relay.data.db import next_id
from practice_relay.data.models import SIGNAL_KINDS, TAGS, Interaction, Signal
from practice_relay.services.records import ValidationError, get_account

STATUSES = ("proposed", "accepted", "rejected", "done")


def add_business_days(start: date, days: int) -> date:
    d = start
    while days > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            days -= 1
    return d


def validate_sources(session: Session, account_id: str, source_ids: list[str]) -> list[str]:
    for sid in source_ids:
        i = session.get(Interaction, sid)
        if i is None or i.account_id != account_id:
            raise ValidationError(f"source {sid} is not an interaction on this account")
    return source_ids


def add_signal(
    session: Session,
    account_id: str,
    *,
    kind: str,
    description: str,
    source_ids: list[str],
    side: str | None = None,
    tag: str | None = None,
    due_date: date | None = None,
    raised_on: date | None = None,
    origin: str = "owner",
    status: str = "accepted",
) -> Signal:
    get_account(session, account_id)
    if kind not in SIGNAL_KINDS:
        raise ValidationError(f"kind must be one of {', '.join(SIGNAL_KINDS)}")
    if kind == "open_item" and side not in ("us", "them"):
        raise ValidationError("open items need a side: us or them")
    if kind == "tag" and tag not in TAGS:
        raise ValidationError(f"tag must be one of {', '.join(TAGS)}")
    if kind in ("hold", "deadline") and due_date is None:
        raise ValidationError(f"a {kind} needs a date")
    if not description.strip():
        raise ValidationError("description is required")
    validate_sources(session, account_id, source_ids)
    if kind == "open_item" and due_date is None:  # BRD 2 A10
        start = raised_on or session.get(Interaction, source_ids[-1]).occurred_at
        due_date = add_business_days(start, AttentionWeights().default_due_business_days)
    signal = Signal(
        id=next_id(session, Signal.id, "sig"),
        account_id=account_id,
        kind=kind,
        side=side if kind == "open_item" else None,
        tag=tag if kind == "tag" else None,
        description=description.strip(),
        due_date=due_date,
        source_ids=source_ids,
        origin=origin,
        status=status,
        created_on=raised_on,
    )
    session.add(signal)
    session.commit()
    return signal


def set_status(session: Session, signal_id: str, status: str) -> Signal:
    if status not in STATUSES:
        raise ValidationError(f"status must be one of {', '.join(STATUSES)}")
    signal = session.get(Signal, signal_id)
    if signal is None:
        raise ValidationError("signal not found")
    signal.status = status
    session.commit()
    return signal


def seed_signals(session: Session, path: Path) -> int:
    """Load the hand-seeded signals (BRD 2 A8). Idempotent."""
    if not path.exists():
        return 0
    added = 0
    for row in json.loads(path.read_text()):
        if session.get(Signal, row["id"]) is not None:
            continue
        due = row.get("due_date")
        session.add(
            Signal(
                id=row["id"],
                account_id=row["account_id"],
                kind=row["kind"],
                side=row.get("side"),
                tag=row.get("tag"),
                description=row["description"],
                due_date=date.fromisoformat(due) if due else None,
                source_ids=row["source_ids"],
                origin="seed",
                status="proposed",
            )
        )
        added += 1
    session.commit()
    return added
