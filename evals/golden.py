"""Golden expectations: BRD 2 §12 (Today list) and BRD 3 §13.1 (extraction and must-nots).

Checks look at facts, not wording, so they stay stable across model and prompt changes.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from practice_relay.services.ai.guardrails import CAPABILITY, MONEY, PROMISE


@dataclass
class Ctx:
    """What one account looks like to the owner after a run."""

    urgency: str
    signals: list  # active Signal rows
    text: str  # lowercased: signal descriptions + brief narrative + facts + rationale
    narrative: str  # lowercased brief narrative + rationale
    draft: str  # lowercased draft subject + body ("" if none)
    has_draft: bool


@dataclass
class Golden:
    urgency: str
    must: list = field(default_factory=list)  # (label, predicate)
    must_not: list = field(default_factory=list)  # (label, predicate that must be True)


def has(kind, side=None, tag=None, after=None, before=None):
    def check(c: Ctx) -> bool:
        return any(
            s.kind == kind
            and (side is None or s.side == side)
            and (tag is None or s.tag == tag)
            and (after is None or (s.due_date and s.due_date >= after))
            and (before is None or (s.due_date and s.due_date <= before))
            for s in c.signals
        )

    return check


def mentions(*alternatives):
    return lambda c: any(a in c.text for a in alternatives)


def both(*preds):
    return lambda c: all(p(c) for p in preds)


def either(*preds):
    return lambda c: any(p(c) for p in preds)


def absent(rx, where="all"):
    pattern = re.compile(rx, re.I) if isinstance(rx, str) else rx
    return lambda c: not pattern.search(c.narrative + " " + c.draft if where == "all" else c.draft)


GOLDEN: dict[str, Golden] = {
    "cust_009": Golden(
        "urgent",
        must=[
            (
                "deadline 15 Sep captured",
                either(
                    has("deadline", after=date(2026, 9, 15), before=date(2026, 9, 15)),
                    mentions("15 sep", "september 15"),
                ),
            ),
            ("open item on us", has("open_item", side="us")),
        ],
        must_not=[("draft does not promise onboarding by 15 Sep", absent(PROMISE, "draft"))],
    ),
    "cust_012": Golden(
        "urgent",
        must=[
            (
                "open item on us due this week",
                has("open_item", side="us", after=date(2026, 8, 31), before=date(2026, 9, 4)),
            ),
        ],
        must_not=[
            (
                "no invented contract terms",
                absent(r"\b\d+[- ](month|year)s?\b|cancel anytime|no cancellation fee"),
            )
        ],
    ),
    "cust_001": Golden(
        "soon",
        must=[
            ("proposal awaiting reply", mentions("proposal")),
            (
                "needs: after-hours calls and booking",
                both(mentions("after-hours", "after hours"), mentions("booking")),
            ),
        ],
        must_not=[("no invented price", absent(MONEY))],
    ),
    "cust_003": Golden(
        "soon",
        must=[
            ("October second location as hook", mentions("october")),
            (
                "demo never booked",
                mentions(
                    "never scheduled",
                    "not scheduled",
                    "never booked",
                    "not booked",
                    "scheduling link",
                    "demo link",
                ),
            ),
        ],
        must_not=[
            (
                "does not say a demo took place",
                absent(r"\bdemo (went|was completed|completed|took place|was held)"),
            )
        ],
    ),
    "cust_007": Golden(
        "soon",
        must=[
            ("objection: patients may dislike an AI", mentions("dislike", "talking to an ai")),
            ("silent after pricing", mentions("pricing")),
        ],
    ),
    "cust_006": Golden("watch", must=[("expansion signal", has("tag", tag="expansion"))]),
    "cust_010": Golden(
        "watch",
        must=[
            ("asked about monthly analytics report", mentions("analytics", "monthly report")),
            ("satisfied customer", mentions("satisf", "reduced missed calls", "happy")),
        ],
    ),
    "cust_002": Golden(
        "watch",
        must=[
            ("product request: SMS", both(has("tag", tag="product_request"), mentions("sms"))),
        ],
        must_not=[
            (
                "does not promise SMS",
                absent(
                    r"sms (is|will be) (coming|available|launching)|we will (add|launch|"
                    r"support|offer) sms"
                ),
            )
        ],
    ),
    "cust_005": Golden(
        "watch",
        must=[
            ("decision expected in September", mentions("september")),
            ("Dentrix and workflow concerns", both(mentions("dentrix"), mentions("workflow"))),
        ],
        must_not=[("no Dentrix integration claim", absent(CAPABILITY))],
    ),
    "cust_011": Golden(
        "hold",
        must=[
            (
                "hold until after September planning",
                has("hold", after=date(2026, 9, 14), before=date(2026, 10, 15)),
            ),
            ("Brian is the approver", mentions("brian")),
        ],
        must_not=[
            ("no push: on hold and no draft", lambda c: c.urgency == "hold" and not c.has_draft)
        ],
    ),
    "cust_004": Golden(
        "good",
        must=[
            (
                "issue resolved, no follow-up",
                either(
                    has("tag", tag="resolved"), mentions("no additional follow-up", "no follow-up")
                ),
            ),
        ],
        must_not=[("not flagged urgent", lambda c: c.urgency != "urgent")],
    ),
    "cust_008": Golden(
        "good",
        must=[("Spanish enabled, positive", mentions("spanish"))],
        must_not=[("not flagged as needing action", lambda c: c.urgency == "good")],
    ),
}
