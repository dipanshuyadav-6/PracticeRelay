"""Owner actions on Today items: done, snooze, dismiss."""

from datetime import date, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from practice_relay.data.models import Action
from practice_relay.services.records import ValidationError, get_account

ACTIONS = ("done", "snooze", "dismiss")


def latest_interaction_id(account) -> str | None:
    if not account.interactions:
        return None
    return max(account.interactions, key=lambda i: (i.occurred_at, i.id)).id


def record(
    session: Session, account_id: str, action: str, today: date, days: int | None = None
) -> Action:
    account = get_account(session, account_id)
    if action not in ACTIONS:
        raise ValidationError(f"action must be one of {', '.join(ACTIONS)}")
    if action == "snooze" and not days:
        raise ValidationError("snooze needs a number of days")
    row = Action(
        account_id=account.id,
        action=action,
        acted_on=today,
        until=today + timedelta(days=days) if action == "snooze" else None,
        last_interaction_id=latest_interaction_id(account),
    )
    session.add(row)
    session.commit()
    session.refresh(account)
    return row


def undo(session: Session, account_id: str) -> None:
    session.execute(delete(Action).where(Action.account_id == account_id))
    session.commit()
    session.expire_all()


def suppression(account, today: date) -> Action | None:
    """The action currently hiding this account from Needs action, if any."""
    if not account.actions:
        return None
    last = account.actions[-1]
    if last.action == "snooze":
        return last if last.until and today < last.until else None
    return last if last.last_interaction_id == latest_interaction_id(account) else None
