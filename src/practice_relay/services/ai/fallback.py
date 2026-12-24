"""Rules-mode versions of every AI output, built from the PRD 2 brief."""

import re
from datetime import date, timedelta

from practice_relay.data.models import Account
from practice_relay.services.ai.schemas import CitedText, Fact
from practice_relay.services.attention import (
    Attention,
    fmt,
    lower_first,
    offer_word,
    unanswered_offer,
)
from practice_relay.services.brief import Brief

FACT_LABEL = {
    "deadline": "timeline",
    "hold": "timeline",
    "expansion": "opportunity",
    "product_request": "need",
    "risk": "sentiment",
    "resolved": "sentiment",
}


def rules_insight(account: Account, brief: Brief) -> tuple[list[CitedText], list[Fact], CitedText]:
    a = brief.attention
    first = min(account.interactions, key=lambda i: (i.occurred_at, i.id), default=None)
    narrative = []
    if first:
        health = f", health {a.health}" if a.health else ""
        narrative.append(
            CitedText(
                text=f'{account.name} is a {account.status} at stage "{a.stage}"{health}.',
                source_ids=[first.id],
            )
        )
    if brief.last_contact:
        lc = brief.last_contact
        narrative.append(
            CitedText(
                text=f"Last contact was {fmt(lc.occurred_at)} ({lc.type} "
                f"with {lc.contact.name}): {lc.notes}",
                source_ids=[lc.id],
            )
        )
    if brief.last_ask and brief.last_ask != brief.last_contact:
        narrative.append(
            CitedText(
                text=f"Their latest ask: {brief.last_ask.notes}", source_ids=[brief.last_ask.id]
            )
        )
    if brief.open_items:
        items = "; ".join(lower_first(s.description) for s in brief.open_items)
        ids = [i for s in brief.open_items for i in s.source_ids]
        narrative.append(CitedText(text=f"Outstanding: {items}.", source_ids=ids))

    facts = []
    for s in brief.deadlines + brief.tags + ([brief.hold] if brief.hold else []):
        label = FACT_LABEL.get(s.tag or s.kind, "other")
        when = f" ({fmt(s.due_date)})" if s.due_date and s.kind != "tag" else ""
        facts.append(Fact(label=label, text=s.description + when, source_ids=s.source_ids))
    for s in brief.open_items:
        if s.side == "them":
            facts.append(Fact(label="timeline", text=s.description, source_ids=s.source_ids))

    return narrative, facts, rules_rationale(a)


def rules_rationale(a: Attention) -> CitedText:
    if a.hold or a.next_action.kind in ("hold", "none"):
        text = (
            a.next_action.text
            if a.next_action.kind == "hold"
            else (a.all_good_reason or "Nothing outstanding.")
        )
        return CitedText(text=text, source_ids=a.next_action.source_ids)
    top = sorted(a.reasons, key=lambda r: -r.points)
    return CitedText(
        text="; ".join(r.text for r in top) + ".",
        source_ids=list(dict.fromkeys(i for r in top for i in r.source_ids)),
    )


def rules_draft(account: Account, a: Attention) -> tuple[str, str] | None:
    n = a.next_action
    who = n.contact.first_name if n.contact else "there"
    if n.kind in ("hold", "none"):
        return None
    offer = unanswered_offer(account.interactions)
    lines = {
        "promise": (
            "Following up",
            "Thanks for your note. I wanted to get back to you on "
            f"this: {lower_first(n.text.split(': ', 1)[-1])} Could we find 15 minutes "
            "this week to go through it?",
        ),
        "offer": (
            "Checking in",
            "I wanted to check whether you had a chance to review the "
            f"{offer_word(offer) if offer else 'details'} I sent"
            f"{' on ' + fmt(offer.occurred_at) if offer else ''}. Happy to answer any "
            "questions.",
        ),
        "quiet": (
            "Catching up",
            "It has been a little while since we last spoke, so I wanted "
            "to check in and see whether now is a better time to pick things up. "
            "Would a short call be useful?",
        ),
        "expansion": (
            "Your plans",
            "You mentioned you may be growing. Happy to talk through "
            "what that could look like whenever it is useful.",
        ),
        "product_request": (
            "Your question",
            "Thanks for your question. I am checking on it "
            "and will come back to you with what I can share.",
        ),
        "check_in": (
            "Checking in",
            "I wanted to check in and see how things are going, and "
            "whether there is anything we can help with.",
        ),
        "waiting": (
            "Checking in",
            "Just checking in ahead of your decision. Let me know if anything would help.",
        ),
    }
    subject, line = lines[n.kind]
    return subject, f"Hi {who},\n\n{line}\n\n[Your name]"


WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
TYPE_WORDS = [
    ("call", r"\b(called|call|phoned|spoke)\b"),
    ("meeting", r"\b(met|meeting|demo)\b"),
    ("email", r"\b(emailed|email|sent|wrote)\b"),
]
BOOKED = re.compile(
    r"\b(?:booked|scheduled|set up|arranged)\s+(?:an?\s+|the\s+)?(.+?)"
    r"(?:\s+(?:for|on)\s+(\w+))?\s*[.,]?$",
    re.I,
)
DONE = re.compile(r"\b(booked|scheduled|sent|replied|confirmed|done|answered|called)\b", re.I)


def next_weekday(today: date, name: str) -> date:
    delta = (WEEKDAYS.index(name) - today.weekday()) % 7 or 7
    return today + timedelta(days=delta)


def rules_parse_note(account: Account, note: str, today: date) -> dict:
    text = note.strip()
    low = text.lower()
    kind = next((t for t, rx in TYPE_WORDS if re.search(rx, low)), "note")
    contact = next(
        (c for c in account.contacts if re.search(rf"\b{re.escape(c.first_name.lower())}\b", low)),
        None,
    )
    from practice_relay.services.attention import primary_contact

    contact = contact or primary_contact(account)
    when = today - timedelta(days=1) if "yesterday" in low else today

    new_signals = []
    m = BOOKED.search(text)
    if m:
        desc = m.group(1).strip().rstrip(".")
        day = (m.group(2) or "").lower()
        due = (
            next_weekday(today, day)
            if day in WEEKDAYS
            else (today + timedelta(days=1) if day == "tomorrow" else None)
        )
        new_signals.append(
            {
                "kind": "open_item",
                "side": "us",
                "tag": None,
                "description": desc[:1].upper() + desc[1:],
                "date": due,
            }
        )

    close = []
    if DONE.search(low):
        words = {w for w in re.findall(r"[a-z]{5,}", low)}
        best, overlap = None, 0
        for s in account.signals:
            if s.active and s.kind == "open_item" and s.side == "us":
                n = len(words & set(re.findall(r"[a-z]{5,}", s.description.lower())))
                if n > overlap:
                    best, overlap = s, n
        if best:
            close.append(best.id)

    return {
        "contact_id": contact.id if contact else None,
        "type": kind,
        "occurred_at": when,
        "notes": text,
        "new_signals": new_signals,
        "close_signal_ids": close,
    }


STOP = {
    "which",
    "what",
    "who",
    "whom",
    "does",
    "have",
    "with",
    "their",
    "they",
    "that",
    "this",
    "there",
    "from",
    "about",
    "asked",
    "prospects",
    "prospect",
    "customers",
    "customer",
    "accounts",
    "account",
    "planning",
    "uses",
    "using",
    "want",
    "wants",
    "any",
    "are",
    "the",
    "and",
    "for",
}


def rules_ask(accounts: list[Account], question: str) -> list[tuple[Account, list[str]]]:
    low = question.lower()
    status = "prospect" if "prospect" in low else "customer" if "customer" in low else None
    stems = [w[:6] for w in re.findall(r"[a-z]{4,}", low) if w not in STOP]
    if not stems:
        return []
    out = []
    for a in accounts:
        if status and a.status != status:
            continue
        hits = [
            i.id
            for i in sorted(a.interactions, key=lambda i: i.id)
            if any(s in i.notes.lower() for s in stems)
        ]
        if hits:
            out.append((a, hits))
    return out
