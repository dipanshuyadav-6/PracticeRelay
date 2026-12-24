"""PRD 1: the relationship record. Read models for the account list and detail, and logging."""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from practice_relay.data.db import next_id
from practice_relay.data.models import INTERACTION_TYPES, Account, Contact, Interaction


class ValidationError(ValueError):
    pass


class NotFound(LookupError):
    pass


@dataclass
class AccountSummary:
    account: Account
    contact_count: int
    last_contact: Interaction | None  # most recent email/call/meeting
    days_since: int | None


@dataclass
class AccountDetail:
    account: Account
    contacts: list[Contact]
    interactions: list[Interaction]  # newest first


def last_contact(interactions: list[Interaction]) -> Interaction | None:
    real = [i for i in interactions if i.is_contact]
    return max(real, key=lambda i: (i.occurred_at, i.id)) if real else None


def summarize(account: Account, today: date) -> AccountSummary:
    last = last_contact(account.interactions)
    days = (today - last.occurred_at).days if last else None
    return AccountSummary(account, len(account.contacts), last, days)


def load_accounts(session: Session) -> list[Account]:
    stmt = select(Account).options(
        selectinload(Account.contacts),
        selectinload(Account.interactions),
        selectinload(Account.signals),
        selectinload(Account.actions),
    )
    return list(session.scalars(stmt))


def list_accounts(
    session: Session,
    today: date,
    status: str | None = None,
    q: str | None = None,
    sort: str = "silence",
) -> list[AccountSummary]:
    rows = [summarize(a, today) for a in load_accounts(session)]
    if status:
        rows = [r for r in rows if r.account.status == status]
    if q:
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.account.name.lower()
            or any(needle in c.name.lower() for c in r.account.contacts)
        ]
    if sort == "name":
        rows.sort(key=lambda r: r.account.name)
    elif sort == "status":
        rows.sort(key=lambda r: (r.account.status, r.account.name))
    else:  # longest silence first; never contacted counts as most silent
        rows.sort(
            key=lambda r: (-(r.days_since if r.days_since is not None else 10**6), r.account.name)
        )
    return rows


def get_account(session: Session, account_id: str) -> Account:
    account = session.get(Account, account_id)
    if account is None:
        raise NotFound(account_id)
    return account


def get_account_summary(session: Session, account_id: str, today: date) -> AccountSummary:
    return summarize(get_account(session, account_id), today)


def get_account_detail(session: Session, account_id: str) -> AccountDetail:
    account = get_account(session, account_id)
    timeline = sorted(account.interactions, key=lambda i: (i.occurred_at, i.id), reverse=True)
    return AccountDetail(account, list(account.contacts), timeline)


def log_interaction(
    session: Session,
    account_id: str,
    *,
    contact_id: str,
    type: str,
    occurred_at: date,
    notes: str,
    today: date,
) -> Interaction:
    account = get_account(session, account_id)
    if type not in INTERACTION_TYPES:
        raise ValidationError(f"type must be one of {', '.join(INTERACTION_TYPES)}")
    contact = session.get(Contact, contact_id)
    if contact is None or contact.account_id != account.id:
        raise ValidationError("contact must belong to this account")
    if occurred_at > today:
        raise ValidationError("date cannot be in the future")
    if not notes.strip():
        raise ValidationError("notes are required")
    interaction = Interaction(
        id=next_id(session, Interaction.id, "int"),
        account_id=account.id,
        contact_id=contact.id,
        type=type,
        occurred_at=occurred_at,
        notes=notes.strip(),
    )
    session.add(interaction)
    session.commit()
    session.refresh(account)
    return interaction


def interaction_timeline(session: Session, today: date, range_: str) -> dict:
    """Interaction counts over time for the Overview chart.

    "7" and "30": one point per day, ending today. "all": one point per month, from the
    first interaction to today's month. Empty buckets are included so the line is continuous.
    """
    if range_ not in ("7", "30", "all"):
        raise ValidationError("range must be 7, 30 or all")
    dates = list(session.scalars(select(Interaction.occurred_at)))
    if range_ == "all":
        first = min(dates, default=today).replace(day=1)
        months, y, m = [], first.year, first.month
        while (y, m) <= (today.year, today.month):
            months.append(date(y, m, 1))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        counts = {d: 0 for d in months}
        for d in dates:
            if d <= today:
                counts[d.replace(day=1)] += 1
        return {
            "granularity": "month",
            "points": [{"date": d, "count": n} for d, n in counts.items()],
        }
    n_days = int(range_)
    days = [today - timedelta(days=i) for i in range(n_days - 1, -1, -1)]
    counts = {d: 0 for d in days}
    for d in dates:
        if d in counts:
            counts[d] += 1
    return {"granularity": "day", "points": [{"date": d, "count": n} for d, n in counts.items()]}
