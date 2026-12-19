# PRD 2 — Attention & Context

| Field | Value |
|---|---|
| Source | [BRD 2](../brds/BRD-2-attention-and-context.md) |
| Release | 2 of 3 |
| Builds on | [PRD 1](PRD-1-relationship-tracker.md) |
| Status | Implemented |

## 1. Goal

Open the app to a ranked **Today** list that says who needs the owner, why, and what to do, plus a one-glance **brief** on each account. Fully deterministic and explainable.

## 2. What ships

| Surface | Description |
|---|---|
| Today page (`/`, the new home) | Sections: **Needs action** (ranked, urgency badge, one-line reasons, next action, links to source interactions), **On hold** (resume date + reason), **All good** (collapsed). Buttons per item: Done, Snooze (1d / 3d / 1w), Dismiss. Filter by status and urgency. |
| Brief panel on the account page | Stage, health (customers), primary contact, last real contact, last ask, open items, hold, tags, next action, score breakdown. Every field links to its source interaction (`#int_xxx` anchors on the timeline). |
| Signals editor on the account page | Add / complete / reject an open item, hold or tag. The log-interaction form gets optional "we owe them…", "due", "hold until" and "tag" fields. |
| API | `GET /api/today`, `GET /api/accounts/{id}/brief`, `POST /api/accounts/{id}/actions`, `POST /api/accounts/{id}/signals`, `POST /api/signals/{id}/status`. |

## 3. Design decisions

**One `signals` table instead of three.** BRD 2 lists open items, holds and tags as separate entities. They share every attribute that matters (account, source interactions, origin, status), so they are one table with a `kind` column. This keeps BRD 3's "AI proposes, owner accepts/rejects" workflow in one place.

```
signals(id, account_id, kind ∈ {open_item, hold, deadline, tag},
        side ∈ {us, them} | null,          -- open_item only
        tag ∈ {expansion, product_request, risk, resolved} | null,
        description, due_date | null,      -- due / hold-until / deadline date
        source_ids JSON,                   -- interaction ids
        origin ∈ {seed, owner, ai, rules}, status ∈ {proposed, accepted, rejected, done},
        created_at)
actions(id, account_id, action ∈ {done, snooze, dismiss}, acted_on DATE, until DATE | null)
```

A signal is **active** if its status is `proposed` or `accepted`. Rejected and done signals never score.

**Seeded signals.** Per BRD 2 assumption A8, `data/seed_signals.json` holds the signals a person would have entered by reading the sample notes. Each one cites its source interactions. PRD 3 replaces this file with AI extraction; the file stays as the rule-mode baseline.

**Pure engine.** `attention.py` takes a plain snapshot (account, contacts, interactions, signals, actions, today, weights) and returns a result. It does no I/O, which makes every rule unit-testable and keeps NFR2.1 (determinism) by construction.

## 4. Scoring (weights in `config.py: AttentionWeights`)

| Signal | When | Weight |
|---|---|---|
| Overdue promise (us) | active open item, side us, due < today | 50 + 5/day overdue (cap +30) |
| Promise due soon (us) | due within 2 days | 35 |
| Upcoming deadline | active `deadline` signal dated within the next **45** days | 20 |
| Unanswered offer | prospect; our last outbound message sent a proposal, pricing or contract; no reply since; ≥ 5 days | 25 |
| Prospect gone quiet | prospect; ≥ 21 days since real contact | 15 + 1 per extra full week (cap +15) |
| Customer check-in due | customer; ≥ 90 days since real contact; no active `resolved` tag | 15 |
| Expansion | active `expansion` tag | 10 |
| Product request | active `product_request` tag | 5 |
| Waiting on them | active open item, side them, due within 30 days or overdue | 5 |
| On hold | active hold dated after today | excluded from Needs action |

Urgency: urgent ≥ 50, soon 20–49, watch 1–19, all good 0.

**Deviations from BRD 2, and why.** The BRD's own expected Today list (§12) is the acceptance test. Running the BRD's literal weights against the sample data produced three mismatches, so I adjusted the rules rather than the expectations:

1. *Deadline window 21 → 45 days.* Riverbend's second location opens in October (30 days out). That is exactly the hook the owner should act on a month ahead. With 21 days Riverbend scored 17 (watch) instead of soon.
2. *Added "waiting on them" (+5) and a matching next-action rule.* BrightSmile's decision is due in September. Nothing in the BRD scored it, so it fell to "all good" instead of watch.
3. *Added a `resolved` tag that suppresses check-in.* Oak & Pine's last contact is exactly 91 days ago, but the note says "no additional follow-up required". Without this it showed as "check-in due" instead of all good.

**Outbound detection** is a deterministic text rule: an interaction is ours if its note starts with "Sent", "Shared", "Explained" or "Checked in". It is an offer if it is ours and mentions proposal, pricing or contract. A reply is any later email, call or meeting that is not ours.

## 5. Stage, health, next action

- Stage (prospect): Proposal out (any offer sent) → Demo done (any meeting) → Engaged (any call) → New lead. Customer: Active (≤ 90 days) / Dormant.
- Health (customer): At risk (active `risk` tag) → Healthy if `resolved` tag or ≤ 90 days → Check-in due.
- Next action (first match wins): hold → promise by us → unanswered offer → prospect quiet (adds the nearest deadline as the hook) → expansion → product request → customer check-in → waiting on them → none. The contact is the one named in the source interaction, else the primary contact (most interactions). The channel is the last type used with that contact.
- "Last ask": the latest interaction from the account whose note says "asked" or "requested".

## 6. Owner actions

| Action | Effect |
|---|---|
| Done / Dismiss | Hidden from Needs action until a new interaction is logged after the action date |
| Snooze N days | Hidden until `today + N`; reappears on that date (AC2.2: Lakeside → 8 Sep) |

## 7. Test plan

- Unit test per scoring rule, per next-action rule, stage, health.
- `test_golden_today_list`: the whole BRD 2 §12 table (section/urgency per account, top two = Parkview and Central Avenue, Evergreen on hold).
- AC2.1 done, AC2.2 snooze and return, AC2.3 move today past the hold → Evergreen returns, AC2.4 brief has stage/last ask/next step with sources.
- Determinism: two runs give identical output.
- HTTP tests for Today page and actions.

## 8. Out of scope

Reading notes automatically, narratives, drafts (PRD 3).
