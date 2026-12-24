"""PRD 2: deterministic attention engine.

Pure functions over an account and its already-loaded interactions, contacts, signals and
actions. No I/O and no randomness, so the same data and "today" always give the same result.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from practice_relay.config import AttentionWeights
from practice_relay.data.models import Account, Action, Contact, Interaction, Signal
from practice_relay.services import actions as owner_actions
from practice_relay.services.records import last_contact, load_accounts

OURS_PREFIXES = ("sent", "shared", "explained", "checked in")
OFFER_WORDS = ("proposal", "pricing", "contract")
ASK_RE = re.compile(r"\b(asked|requested)\b", re.I)


@dataclass
class Reason:
    code: str
    text: str
    points: int
    source_ids: list[str]


@dataclass
class NextAction:
    kind: str
    text: str
    contact: Contact | None = None
    channel: str | None = None
    source_ids: list[str] = field(default_factory=list)


@dataclass
class Attention:
    account: Account
    score: int
    urgency: str  # urgent | soon | watch | good | hold
    reasons: list[Reason]
    next_action: NextAction
    stage: str
    health: str | None
    hold: Signal | None
    all_good_reason: str | None
    last_contact: Interaction | None
    days_since: int | None
    suppressed_by: Action | None = None


# ---- text rules over interactions ----


def is_ours(i: Interaction) -> bool:
    return i.notes.lower().startswith(OURS_PREFIXES)


def offer_word(i: Interaction) -> str | None:
    if not is_ours(i):
        return None
    text = i.notes.lower()
    return next((w for w in OFFER_WORDS if w in text), None)


def chronological(interactions: list[Interaction]) -> list[Interaction]:
    return sorted(interactions, key=lambda i: (i.occurred_at, i.id))


def unanswered_offer(interactions: list[Interaction]) -> Interaction | None:
    """Our latest offer (proposal/pricing/contract) if the account has not replied since."""
    for i in reversed(chronological([i for i in interactions if i.is_contact])):
        if not is_ours(i):
            return None
        if offer_word(i):
            return i
    return None


def last_ask(interactions: list[Interaction]) -> Interaction | None:
    asks = [i for i in interactions if i.is_contact and not is_ours(i) and ASK_RE.search(i.notes)]
    return chronological(asks)[-1] if asks else None


def primary_contact(account: Account) -> Contact | None:
    if not account.contacts:
        return None
    counts = {c.id: 0 for c in account.contacts}
    for i in account.interactions:
        counts[i.contact_id] = counts.get(i.contact_id, 0) + 1
    return min(account.contacts, key=lambda c: (-counts[c.id], c.id))


def stage(account: Account, days_since: int | None, w: AttentionWeights) -> str:
    ints = account.interactions
    if account.status == "customer":
        return "Active" if days_since is not None and days_since <= w.check_in_days else "Dormant"
    if any(offer_word(i) for i in ints):
        return "Proposal out"
    if any(i.type == "meeting" for i in ints):
        return "Demo done"
    if any(i.type == "call" for i in ints):
        return "Engaged"
    return "New lead"


def fmt(d: date) -> str:
    return f"{d.day} {d:%b}"


def lower_first(s: str) -> str:
    return s[:1].lower() + s[1:] if s else s


# ---- the engine ----


def assess_account(account: Account, today: date, w: AttentionWeights) -> Attention:
    by_id = {i.id: i for i in account.interactions}
    last = last_contact(account.interactions)
    days = (today - last.occurred_at).days if last else None
    active = [s for s in account.signals if s.active]
    prospect = account.status == "prospect"
    primary = primary_contact(account)

    def contact_for(source_ids: list[str]) -> Contact | None:
        srcs = [by_id[s] for s in source_ids if s in by_id]
        return chronological(srcs)[-1].contact if srcs else primary

    def channel_for(contact: Contact | None) -> str | None:
        if contact is None:
            return None
        used = [i for i in account.interactions if i.contact_id == contact.id and i.is_contact]
        return chronological(used)[-1].type if used else "email"

    def first(contact: Contact | None) -> str:
        return contact.first_name if contact else "the account"

    def of(kind: str, **match) -> list[Signal]:
        return [
            s
            for s in active
            if s.kind == kind and all(getattr(s, k) == v for k, v in match.items())
        ]

    reasons: list[Reason] = []
    promises: list[Signal] = []
    for s in of("open_item", side="us"):
        if s.due_date is None:
            continue
        who = first(contact_for(s.source_ids))
        if s.due_date < today:
            late = (today - s.due_date).days
            pts = w.overdue_us + min(late * w.overdue_per_day, w.overdue_cap)
            reasons.append(
                Reason(
                    "overdue_us",
                    f"We owe {who}: {lower_first(s.description)} "
                    f"(due {fmt(s.due_date)}, {late} days overdue)",
                    pts,
                    s.source_ids,
                )
            )
            promises.append(s)
        elif (s.due_date - today).days <= w.due_soon_days:
            reasons.append(
                Reason(
                    "due_soon_us",
                    f"We promised {who}: {lower_first(s.description)} (due {fmt(s.due_date)})",
                    w.due_soon_us,
                    s.source_ids,
                )
            )
            promises.append(s)

    upcoming = sorted(
        (
            s
            for s in of("deadline")
            if s.due_date and 0 <= (s.due_date - today).days <= w.deadline_window_days
        ),
        key=lambda s: s.due_date,
    )
    if upcoming:
        d = upcoming[0]
        reasons.append(
            Reason(
                "deadline",
                f"Upcoming: {lower_first(d.description)} ({fmt(d.due_date)})",
                w.deadline,
                d.source_ids,
            )
        )

    offer = unanswered_offer(account.interactions) if prospect else None
    offer_days = (today - offer.occurred_at).days if offer else 0
    if offer and offer_days >= w.offer_min_days:
        reasons.append(
            Reason(
                "unanswered_offer",
                f"{offer_word(offer).capitalize()} sent "
                f"{fmt(offer.occurred_at)}, no reply for {offer_days} days",
                w.unanswered_offer,
                [offer.id],
            )
        )
    else:
        offer = None

    if prospect and days is not None and days >= w.quiet_days:
        bonus = min((days - w.quiet_days) // 7, w.prospect_quiet_cap)
        reasons.append(
            Reason(
                "prospect_quiet", f"No contact for {days} days", w.prospect_quiet + bonus, [last.id]
            )
        )

    resolved = of("tag", tag="resolved")
    overdue_check_in = days is None or days >= w.check_in_days
    if not prospect and overdue_check_in and not resolved:
        reasons.append(
            Reason(
                "customer_check_in",
                f"Customer not contacted for {days} days",
                w.customer_check_in,
                [last.id] if last else [],
            )
        )

    expansion, requests = of("tag", tag="expansion"), of("tag", tag="product_request")
    if expansion:
        reasons.append(
            Reason(
                "expansion",
                f"Expansion signal: {lower_first(expansion[0].description)}",
                w.expansion,
                expansion[0].source_ids,
            )
        )
    if requests:
        reasons.append(
            Reason(
                "product_request",
                f"Product request: {lower_first(requests[0].description)}",
                w.product_request,
                requests[0].source_ids,
            )
        )

    waiting = [
        s
        for s in of("open_item", side="them")
        if s.due_date and (s.due_date - today).days <= w.waiting_window_days
    ]
    if waiting:
        s = waiting[0]
        reasons.append(
            Reason(
                "waiting_on_them",
                f"Waiting on them: {lower_first(s.description)} (expected by {fmt(s.due_date)})",
                w.waiting_on_them,
                s.source_ids,
            )
        )

    holds = [s for s in of("hold") if s.due_date and today < s.due_date]
    hold = holds[0] if holds else None
    score = sum(r.points for r in reasons)

    # Next action: first match wins (PRD 2 §5).
    def act(kind: str, text: str, source_ids: list[str]) -> NextAction:
        c = contact_for(source_ids)
        return NextAction(kind, text.format(who=first(c)), c, channel_for(c), source_ids)

    if hold:
        nxt = NextAction(
            "hold",
            f"No action until {fmt(hold.due_date)}: {lower_first(hold.description)}.",
            source_ids=hold.source_ids,
        )
    elif promises:
        p = max(promises, key=lambda s: today - s.due_date)
        nxt = act(
            "promise", "Follow up with {who}: " + lower_first(p.description) + ".", p.source_ids
        )
    elif offer:
        nxt = act("offer", "Follow up with {who} on the " + offer_word(offer) + ".", [offer.id])
    elif prospect and days is not None and days >= w.quiet_days:
        hook = f" Hook: {lower_first(upcoming[0].description)}." if upcoming else ""
        nxt = act(
            "quiet",
            "Re-engage {who}." + hook,
            [last.id] + (upcoming[0].source_ids if upcoming else []),
        )
    elif expansion:
        nxt = act(
            "expansion",
            "Discuss expansion with {who}: " + lower_first(expansion[0].description) + ".",
            expansion[0].source_ids,
        )
    elif requests:
        nxt = act(
            "product_request",
            "Reply to {who} about their request: " + lower_first(requests[0].description) + ".",
            requests[0].source_ids,
        )
    elif not prospect and overdue_check_in and not resolved:
        nxt = act("check_in", "Check in with {who}.", [last.id] if last else [])
    elif waiting:
        nxt = act(
            "waiting",
            "Check in with {who}: " + lower_first(waiting[0].description) + ".",
            waiting[0].source_ids,
        )
    else:
        nxt = NextAction("none", "No action needed.")

    if hold:
        urgency = "hold"
    elif score >= w.urgent_at:
        urgency = "urgent"
    elif score >= w.soon_at:
        urgency = "soon"
    elif score > 0:
        urgency = "watch"
    else:
        urgency = "good"

    health = None
    if not prospect:
        if of("tag", tag="risk"):
            health = "at risk"
        elif resolved or not overdue_check_in:
            health = "healthy"
        else:
            health = "check-in due"

    good_reason = None
    if urgency == "good":
        if resolved:
            good_reason = resolved[0].description
        elif last:
            good_reason = f"Last contact {fmt(last.occurred_at)}: {last.notes}"
        else:
            good_reason = "No open items."

    return Attention(
        account,
        score,
        urgency,
        reasons,
        nxt,
        stage(account, days, w),
        health,
        hold,
        good_reason,
        last,
        days,
        owner_actions.suppression(account, today) if urgency != "hold" else None,
    )


@dataclass
class TodayView:
    needs_action: list[Attention]
    on_hold: list[Attention]
    all_good: list[Attention]
    handled: list[Attention]  # done / snoozed / dismissed


def build_today(session: Session, today: date, w: AttentionWeights) -> TodayView:
    view = TodayView([], [], [], [])
    for account in load_accounts(session):
        a = assess_account(account, today, w)
        if a.urgency == "hold":
            view.on_hold.append(a)
        elif a.urgency == "good":
            view.all_good.append(a)
        elif a.suppressed_by:
            view.handled.append(a)
        else:
            view.needs_action.append(a)
    view.needs_action.sort(key=lambda a: (-a.score, a.account.name))
    view.on_hold.sort(key=lambda a: a.hold.due_date)
    view.all_good.sort(key=lambda a: a.account.name)
    return view
