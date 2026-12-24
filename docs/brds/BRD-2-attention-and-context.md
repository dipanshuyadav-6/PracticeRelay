# BRD 2 — Attention & Context (Prioritisation)

| Field | Value |
|---|---|
| Product | PracticeRelay for a small business owner |
| Release | BRD 2 of 3 — Attention & Context |
| Version | 1.0 (draft) |
| Date | 19 Dec 2026 |
| Author | Dipanshu Yadav |
| Status | Draft for review |
| Builds on | [BRD 1 — Relationship Tracker](BRD-1-relationship-tracker.md) |
| Next | [BRD 3 — AI-Powered PracticeRelay](BRD-3-ai-powered-practice-relay.md) |

---

## 1. Purpose

BRD 1 gave the owner a complete record. They still have to read every timeline to work out who needs them. This release turns the record into a **daily, ranked list of who needs attention, why, and what to do**, plus a **one-glance brief** for each account.

Everything in this release is **deterministic and explainable**: the same data always gives the same ranking, and every item says exactly why it is there. This is deliberate. It gives the owner (and BRD 3's AI) a trustworthy baseline to measure against.

## 2. Problem

Reading the sample data closely shows the owner's real risks:

- **Promises go unkept.** Julia at Central Avenue asked for a follow-up "this week". Chris at Parkview asked whether onboarding can finish before 15 Sep, and nobody has replied.
- **Deals go cold quietly.** Riverbend never booked the demo, and nobody has followed up since July. Lakeside went silent after pricing.
- **Some accounts must be left alone.** Evergreen said budgeting waits for their September planning meeting, and a note says "do not push aggressively". A naive "longest silence first" list would tell the owner to chase them.
- **Happy customers drift.** Willow Creek is satisfied but has not been contacted since April.
- **Opportunities hide in notes.** Sunrise may open another office. Greenfield asked about SMS.

## 3. Business objectives

| # | Objective | Measure of success |
|---|---|---|
| BO5 | Owner knows who to contact today without reading timelines | The top of the attention list matches the expected priorities in §12 for the sample data |
| BO6 | No account is chased when it asked to be left alone | 0 "hold" accounts appear in the action list before their hold date |
| BO7 | Owner understands an account in under 30 seconds | Account brief shows stage, last ask, open items and next step without scrolling |
| BO8 | Every recommendation is explainable | 100% of list items show their reason and the interactions behind it |

## 4. Scope

### In scope (new in BRD 2)
- **Follow-up tracking**: open items ("waiting on us", "waiting on them"), due dates, and "hold until" dates.
- **Attention score and ranked "Today" list** with reasons and urgency.
- **Account brief**: a structured summary panel on the account page.
- **Rule-based next-action suggestion** for each account.
- **Relationship health** for customers (healthy / check-in due / at risk).
- **Opportunity and feedback tags** (expansion, product request).
- Marking an item done, snoozing it, or dismissing it.

### Carried forward from BRD 1
All of BRD 1 (record, list, detail, logging) is unchanged.

### Out of scope (deferred to BRD 3)
- Reading free-text notes automatically. In this release the owner (or the seeded sample data) sets follow-up fields explicitly.
- Natural-language summaries and drafted messages.
- Asking questions across all accounts.

## 5. Persona

Same owner as BRD 1. New habit this release supports: **a 5-minute morning review** of the Today list, followed by acting on the top three items.

## 6. Assumptions

| # | Assumption |
|---|---|
| A7 | All BRD 1 assumptions hold, including configurable "today" defaulting to 1 Sep 2026. |
| A8 | For the sample data, follow-up fields (open items, due dates, hold-until dates, tags) are **seeded once by hand from the notes** and documented. BRD 3 replaces this manual step with automatic extraction. |
| A9 | When the owner logs a new interaction they may optionally set: an open item, a due date, a hold-until date, or a tag. All are optional so logging stays fast. |
| A10 | A missing due date on an open item defaults to 3 business days after it was raised. |
| A11 | Prospect and customer accounts follow different rules: prospects are about winning a deal, customers about keeping and growing them. |

## 7. User stories

| ID | As the owner, I want to… | So that… |
|---|---|---|
| US2.1 | open the app to a short ranked list of who needs me today | I start with the most important thing |
| US2.2 | see why each account is on the list | I trust it and act quickly |
| US2.3 | record that I owe someone a reply, or that they owe me one | nothing falls through the cracks |
| US2.4 | put an account on hold until a date | I don't pester someone who asked for space |
| US2.5 | see a one-glance brief on each account | I can prepare for a call in seconds |
| US2.6 | get a suggested next step | I don't have to work it out each time |
| US2.7 | mark an item done or snooze it | the list reflects reality |
| US2.8 | see customers whose relationship is drifting | I prevent churn early |
| US2.9 | see expansion and product-feedback signals | I don't miss revenue or roadmap input |

## 8. Functional requirements

### 8.1 Follow-up tracking
| ID | Requirement | Priority |
|---|---|---|
| FR2.1 | An account can have open items, each with: description, owner side (**us** / **them**), raised date, due date, source interaction. | M |
| FR2.2 | An account can have a **hold-until date** with a reason and source interaction. | M |
| FR2.3 | An account can carry tags: **expansion**, **product request**, **risk**. | S |
| FR2.4 | The owner can add, complete, or remove open items, holds and tags from the account page and when logging an interaction. | M |
| FR2.5 | Logging a reply from the account automatically closes any "waiting on them" item older than that reply, after confirming with the owner. | S |

### 8.2 Attention list ("Today")
| ID | Requirement | Priority |
|---|---|---|
| FR2.6 | Show a ranked list of accounts needing action, highest score first. | M |
| FR2.7 | Each item shows: account, status, urgency (**urgent / soon / watch**), one-line reason, suggested next action, and links to the interactions behind the reason. | M |
| FR2.8 | Accounts on hold are excluded from the action list and shown in a separate **"On hold"** section with their resume date. | M |
| FR2.9 | Accounts needing no action are shown in a collapsed **"All good"** section with the reason (e.g. "issue resolved, no follow-up required"). | S |
| FR2.10 | Owner can **mark done**, **snooze** (1 day / 3 days / 1 week / custom), or **dismiss** an item. Snoozed items return on their date. | M |
| FR2.11 | Filter by status, urgency, or tag. | S |

### 8.3 Account brief
| ID | Requirement | Priority |
|---|---|---|
| FR2.12 | The account page opens with a brief showing: stage (§9.3), primary contact, last real contact, last thing the account asked for, open items, hold status, tags, health (customers), and suggested next step. | M |
| FR2.13 | Every field in the brief links to the interaction it came from. | M |
| FR2.14 | The full timeline from BRD 1 remains below the brief. | M |

### 8.4 Next-action suggestion
| ID | Requirement | Priority |
|---|---|---|
| FR2.15 | Each account gets one suggested next action chosen by the rules in §9.4. | M |
| FR2.16 | The suggestion names the contact to reach and the channel last used with them. | S |

## 9. Business rules

### 9.1 Attention score
Score is the sum of the signals that apply. Weights are configurable and documented.

| Signal | Applies when | Default weight |
|---|---|---|
| Overdue promise (us) | An open item owned by **us** is past its due date | +50, +5 per day overdue (cap +30) |
| Promise due soon (us) | An open item owned by **us** is due within 2 days | +35 |
| Time-sensitive request | Account mentioned a date that falls within the next 21 days | +20 |
| Unanswered after proposal/pricing | Last outbound was a proposal or pricing, no reply for ≥ 5 days (prospect) | +25 |
| Prospect gone quiet | Prospect, no real contact for ≥ 21 days | +15, +1 per extra week (cap +15) |
| Customer check-in due | Customer, no real contact for ≥ 90 days | +15 |
| Expansion signal | Tagged **expansion** and no action taken since | +10 |
| Product request | Tagged **product request** and not yet answered | +5 |
| On hold | Today is before the hold-until date | Excluded from the action list |

### 9.2 Urgency
| Urgency | Score |
|---|---|
| Urgent | ≥ 50 |
| Soon | 20–49 |
| Watch | 1–19 |
| All good | 0 |

### 9.3 Stage (derived, not manually set)
| Status | Stage | Rule |
|---|---|---|
| Prospect | New lead | Only inbound enquiry, no call or meeting yet |
| Prospect | Engaged | Call held, no demo |
| Prospect | Demo done | Meeting/demo held, no pricing/proposal sent |
| Prospect | Proposal out | Pricing, proposal or contract sent |
| Customer | Active | Contact in the last 90 days |
| Customer | Dormant | No contact for 90+ days |

### 9.4 Next-action rules (first match wins)
1. On hold → "No action until {date}: {reason}."
2. Overdue or due-soon promise by us → "Reply to {contact} about {item}."
3. Proposal out, no reply → "Follow up with {contact} on the proposal."
4. Prospect gone quiet → "Re-engage {contact}" (plus any known hook, e.g. a planned date).
5. Expansion tag → "Discuss expansion with {contact}."
6. Product request → "Reply to {contact} about {request}."
7. Customer check-in due → "Check in with {contact}."
8. Otherwise → "No action needed."

### 9.5 Customer health
| Health | Rule |
|---|---|
| Healthy | Contact within 90 days and no open risk tag |
| Check-in due | 90+ days since contact |
| At risk | Risk tag open, or an unresolved complaint older than 14 days |

## 10. Data requirements (additions)

| Entity | Key attributes |
|---|---|
| Open item | id, account, description, side (us/them), raised date, due date, status, source interaction |
| Hold | account, hold-until date, reason, source interaction |
| Tag | account, type, note, source interaction, status |
| Action log | account, action (done/snooze/dismiss), date, snooze-until |

All BRD 1 entities are unchanged.

## 11. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR2.1 | Determinism | Same data and same "today" always produce the same ranking and suggestions. |
| NFR2.2 | Explainability | No item appears without a stated reason and at least one linked source interaction. |
| NFR2.3 | Configurability | Score weights and thresholds live in one documented configuration, not scattered through the product. |
| NFR2.4 | Performance | Today list renders in under 1 second for the sample data and under 2 seconds for 1,000 accounts. |
| NFR2.5 | Quality | Every scoring rule and every next-action rule has an automated test. The §12 expectations run as a regression test. |
| NFR2.6 | Carried forward | All BRD 1 NFRs still apply. |

## 12. Acceptance criteria — expected Today list ("today" = 1 Sep 2026)

This table is the regression set. It is also the baseline BRD 3's AI must match or beat.

| Account | Expected section / urgency | Expected reason | Expected next action |
|---|---|---|---|
| Parkview Dental Studio | **Urgent** | High-intent prospect asked (20 Aug) if onboarding can finish before 15 Sep. No reply logged | Confirm onboarding timeline with Chris |
| Central Avenue Dentistry | **Urgent** | Julia asked (31 Aug) for a follow-up "this week" | Schedule implementation call with Julia and Kevin |
| Northstar Dental Group | **Soon** | Proposal for 3 locations sent 23 Aug. No reply | Follow up with Sarah on the proposal |
| Riverbend Orthodontics | **Soon** | Demo never booked. Silent since 22 Jul. Second location opens in October | Re-engage Jason, using the October opening |
| Lakeside Dental Care | **Soon** | No reply since pricing on 28 Jun | Gentle nudge to Michael |
| Sunrise Pediatric Dentistry | **Watch** | May open another office and need a second account | Discuss expansion with Olivia |
| Willow Creek Dental | **Watch** | Satisfied customer, no contact since 1 Apr | Check in with Amanda |
| Greenfield Pediatrics | **Watch** | Asked about SMS support on 26 Aug | Reply to Emily about SMS roadmap |
| BrightSmile Dental | **Watch** | Decision expected in September | Check in with Rachel early September |
| Evergreen Dental Partners | **On hold** | Budget waits on September planning meeting. "Do not push aggressively" | No action until after the planning meeting |
| Oak & Pine Family Dental | **All good** | Issue resolved, "no follow-up required" | None |
| Maple Grove Orthodontics | **All good** | Spanish enabled, positive feedback | None |

Additional criteria:

| # | Given / When | Then |
|---|---|---|
| AC2.1 | Owner marks Parkview done | Parkview leaves the action list and the action is recorded |
| AC2.2 | Owner snoozes Lakeside for 1 week | Lakeside disappears and returns on 8 Sep |
| AC2.3 | "Today" is moved past Evergreen's hold date | Evergreen re-enters the action list |
| AC2.4 | Owner opens any account | The brief shows stage, last ask and next step, each linked to a source interaction |

## 13. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Owner doesn't fill in follow-up fields on new interactions | Ranking drifts out of date | Keep fields optional and one-click. **BRD 3 removes the manual step with automatic extraction** |
| Weights feel wrong in real use | Owner stops trusting the list | Weights are configurable. Reasons are always shown so wrong ranks are obvious |
| Rules can't read nuance in notes ("not urgent", "don't push") | Misprioritisation | Hold and tag fields capture it explicitly for now. BRD 3 reads notes directly |

## 14. What BRD 3 builds on

BRD 2 proves **what** the owner needs to see and gives a measurable baseline. Its weakness is effort: someone must translate free-text notes into open items, holds and tags, and the brief is a set of fields rather than a readable story. BRD 3 uses AI to remove that effort and add narrative context and drafted actions, while keeping BRD 2's rules as the safety net and fallback.
