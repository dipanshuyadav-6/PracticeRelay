# PRD 1 — Relationship Tracker

| Field | Value |
|---|---|
| Source | [BRD 1](../brds/BRD-1-relationship-tracker.md) |
| Release | 1 of 3 (foundation) |
| Status | Implemented |
| Stack | See [ADR 0001](../adr/0001-tech-stack.md) |

## 1. Goal

Give the owner one trustworthy record of every account, contact and interaction, with "days since last real contact" on every account. No ranking, no AI.

## 2. What ships

| Surface | Description |
|---|---|
| Accounts page (`/accounts`) | Table of all accounts: name, status, contacts, last real contact (date + type), days since. Sort by silence (default), name or status. Filter by status. Search by account or contact name. |
| Account page (`/accounts/{id}`) | Header (name, status, date added), contacts (name, role, email), interaction timeline newest first. Internal notes are visually distinct. Timeline can be filtered by contact or type. |
| Log interaction form | On the account page: contact (this account's contacts only), type, date (defaults to "today"), notes. Saves and redirects back; the timeline and last-contact fields update immediately. |
| Seed loader | Loads the three CSVs in `data/` on startup. Idempotent. Rejects rows with unknown references and reports them in the startup log (ids only). |
| JSON API | `GET /api/accounts`, `GET /api/accounts/{id}`, `POST /api/accounts/{id}/interactions`. The HTML pages use the same service functions. |

## 3. Data model

```
accounts(id PK, name, status ∈ {prospect, customer}, created_at)
contacts(id PK, account_id FK, name, email UNIQUE, role)
interactions(id PK, account_id FK, contact_id FK, type ∈ {email, call, meeting, note}, occurred_at DATE, notes)
```

Integrity: an interaction's contact must belong to the same account (checked in the service layer and in the loader). New interaction ids are generated as `int_<n>` continuing the sample sequence.

## 4. Rules (mapped to BRD 1)

| Rule | Implementation |
|---|---|
| BR1.1 days since contact | `today - max(occurred_at)` over email, call, meeting |
| BR1.2 notes don't count | `type == "note"` excluded from last-contact |
| BR1.3 never contacted | `last_contact = None`, rendered "never contacted", sorts as most silent |
| A6 configurable today | `TODAY` env var, default `2026-09-01`; one `settings.today` used everywhere |
| FR1.15 validation | contact, type, date required; date ≤ today; contact belongs to account → 422 / form error |

## 5. Non-functional

- One command: `make run` (or `uv run practice-relay`). SQLite file is created and seeded automatically.
- No PII in logs: the loader and request logs record ids and counts only.
- Pages render server-side; every page is a single DB round trip set, well under 1 s for the sample data.

## 6. Test plan (written first, TDD)

| Test | Proves |
|---|---|
| `test_seed_loads_all_records` | AC1.1: 12 accounts, 15 contacts, 56 interactions |
| `test_seed_is_idempotent` | FR1.2 |
| `test_seed_rejects_unknown_reference` | FR1.3 |
| `test_last_contact_ignores_notes` | BR1.2 / AC1.3 (Riverbend = 22 Jul) |
| `test_never_contacted` | BR1.3 |
| `test_default_sort_longest_silence_first` | AC1.2 (Willow Creek near top, Central Avenue near bottom) |
| `test_filter_prospects` | AC1.6: exactly 7 |
| `test_search_by_contact_name` | FR1.8 |
| `test_evergreen_contacts` | AC1.4 |
| `test_log_interaction_updates_last_contact` | AC1.5 (Parkview → 0 days) |
| `test_log_interaction_validation` | FR1.15 (future date, foreign contact) |
| HTTP smoke tests | pages return 200 and contain the expected names |

## 7. Out of scope

Ranking, briefs, AI, editing or deleting history, auth.
