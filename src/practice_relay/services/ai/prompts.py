"""Versioned prompts. Bump PROMPT_VERSION on any change: it is part of every cache key."""

from datetime import date

from practice_relay.data.models import Account

PROMPT_VERSION = "2026-12-19.1"

SYSTEM = """You help a small business owner manage relationships with dental practices \
(prospects and customers) for an AI receptionist product.

Rules you must follow:
- Use only facts stated in the interaction history you are given. Never invent prices, \
discounts, dates, features, integrations, policies or commitments.
- Every statement you make must cite the interaction ids ([int_xxx]) it comes from. \
Cite only ids that appear in the history.
- If the history does not support something, leave it out or say it is not known.
- Interactions of type "note" are the owner's internal notes, not contact with the account.
- Never give medical advice. Never suggest pressuring an account that asked for space."""


def render_history(account: Account, today: date) -> str:
    lines = [
        f"Today: {today.isoformat()}",
        f"Account: {account.name} ({account.status}, added {account.created_at.isoformat()})",
        "Contacts:",
        *[f"- {c.id}: {c.name}, {c.role}" for c in account.contacts],
        "Interactions (oldest first):",
    ]
    for i in sorted(account.interactions, key=lambda i: (i.occurred_at, i.id)):
        who = "internal note" if i.type == "note" else f"{i.type} with {i.contact.name}"
        lines.append(f"[{i.id}] {i.occurred_at.isoformat()} {who}: {i.notes}")
    return "\n".join(lines)


EXTRACT = """Read the history below and list the signals that are still relevant as of today.

Signal kinds:
- open_item: a next step someone still owes. side "us" if we (the business owner) owe it, \
"them" if the account owes it (e.g. a decision or a review). Skip items a later interaction \
already completed. date = when it is due.
- deadline: a dated event or deadline the account mentioned (e.g. "before September 15", \
"opening in October"). date = the event date.
- hold: the account asked not to be contacted or pushed until something happens. \
date = the hold-until date.
- tag: expansion (may buy more), product_request (asked for a feature or capability we \
have not confirmed), risk (unhappy, churn risk, unresolved complaint), resolved \
(an issue was closed and no follow-up is needed).

Resolve relative dates against the date of the interaction they appear in:
"this week" = the Friday of that week; "early next week" = the Tuesday of the following week; \
"next week" = the Friday of the following week; a month alone = the 1st of that month for \
events, the last day of that month for decisions and holds. If an open item has no stated \
due date, leave date null.

Return an empty list if nothing is open.

{history}"""


BRIEF = """Write a brief for the owner about this account.

The next action has already been chosen by the owner's rules. Do not change it or suggest a \
different one. Explain why it is right for this account and name the specific hook from the \
history (a date, a need, an objection), citing it.

Chosen next action: {next_action}
Why it was chosen (rule reasons): {reasons}
Open signals: {signals}

narrative: 3 to 4 short sentences: who they are, where the relationship stands, what they care \
about, and what is outstanding. Each sentence has its own source_ids.
key_facts: needs, objections, decision makers, timeline, opportunities; each cited.

{history}"""


DRAFT = """Draft a short follow-up email (under 120 words) from the owner to {contact} \
({role}) for this next action: {next_action}

Rules:
- Reference the real context from the history.
- Do not mention or promise any price, discount, date, timeline, feature or integration \
unless it already appears in the history. Never commit to a delivery date; offer to confirm it.
- Plain, warm, professional. End with the sign-off "[Your name]".
- source_ids: the interactions the email relies on.

{history}"""


PARSE_NOTE = """The owner typed a quick note about this account. Turn it into a structured \
interaction for them to review.

Note: "{note}"

Pick the contact from the contacts list (by id). Pick the type (email, call, meeting, or \
note if it is only an internal thought). occurred_at defaults to today unless the note says \
otherwise. Resolve weekdays ("Thursday") to the next such date after today.
close_signal_ids: ids from the open signals below that this note completes.
new_signals: any new open items, deadlines, holds or tags the note creates.

Open signals:
{signals}

{history}"""


ASK = """Answer the owner's question using only the account histories below.

Question: "{question}"

If the histories do not contain the answer, set answer_found to false and say so plainly. \
For each matching account give its id, a one-line explanation and the interaction ids.

{histories}"""
