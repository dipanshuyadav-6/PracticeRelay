# PracticeRelay: who needs me today, and what do I say?

PracticeRelay is an AI-assisted micro-CRM for a small business owner who sells an AI receptionist to dental practices. It opens on a ranked **Today** list that says who needs attention, why, and what to do next. Each account has a one-glance brief with citations back to the interactions it came from, and a drafted follow-up. The API can also turn a free-text note like "Called Julia, booked implementation call for Thursday" into a logged interaction with follow-ups (no screen for that yet, see *Known gaps*).

It runs fully **without an API key** (rules mode). Set `ANTHROPIC_API_KEY` and the same screens gain AI extraction, narrative briefs, drafts and Q&A.

## Run it

Requires [uv](https://docs.astral.sh/uv/) (`brew install uv`). uv fetches Python 3.12 and all dependencies.

```bash
uv sync            # or: make install
uv run practice-relay   # or: make run, then open http://127.0.0.1:8000
```

The SQLite database is created and seeded from `data/` on first start. Optional AI mode:

```bash
ANTHROPIC_API_KEY=sk-ant-... uv run practice-relay
```

Other commands: `make test` (98 tests), `make lint`, `make eval` (evaluation suite).

Copy `.env.example` to `.env` for local settings. `.env` is git-ignored; never commit a real key. If port 8000 is busy: `uv run uvicorn practice_relay.api.app:app --port 8765` (use the `practice_relay.` module path, not `src.practice_relay.`).

## Architecture

Three layers with one-way dependencies (presentation → API → services → data):

```
src/practice_relay/
  presentation/   browser UI: index.html, js/ (ES modules), styles/ (no build step)
  api/            FastAPI app factory, routers (today, accounts, signals, ai, pages),
                  request/response schemas, dependencies. Thin: validates, calls services, serializes
  services/       business logic: records, signals, actions, attention (ranking), brief,
                  ai/ (provider, prompts, guardrails, fallback, service). No HTTP, no FastAPI
  data/           SQLAlchemy models, engine/session, CSV + JSON seeding
  config.py       typed settings and attention weights
```

The frontend talks to the backend only through the JSON API under `/api`. Client-side routes (`/accounts`, `/followups`, …) return the same HTML shell so refresh and deep links work.

## What I built and why

The brief lists four jobs. I treated the second one, *understand who needs attention*, as the core problem, because the sample data hides real risk in free text: Parkview asked whether onboarding can finish before 15 Sep and nobody replied, Julia asked for a call "this week", Riverbend never booked its demo, and Evergreen explicitly asked not to be pushed. A list sorted by "longest silence" gets all four wrong.

| Screen | Job it does |
|---|---|
| **Overview** (home) | Ranked accounts needing attention with the next action and why, plus KPI cards (accounts, prospects, customers, needs attention) and a recent-activity feed. |
| **Accounts** | The full record: filterable and searchable, with days since last real contact. |
| **Account detail** | AI brief (narrative + key facts), why this action, signals, contacts, timeline. Quick actions: Mark as done, Snooze 1 week, Draft follow-up. Log an interaction. |
| **Follow-ups** | The owner's to-do list: open items we owe, grouped Overdue / Today / Upcoming / Completed. Add, complete and remove. They are the same open-item signals the ranking uses. |
| **Activity** | Timeline of all interactions, filterable by type. |

The backend also serves *On hold* and *All good* buckets (`/api/today`), signal accept/reject, "Ask" (`/api/ask`) and the quick-note parse/confirm flow, which the new UI does not expose yet.

I built it in three increments, each with its own requirements doc and tests: a record (PRD 1), a deterministic attention engine (PRD 2), then AI on top (PRD 3). Docs are in `docs/` (BRDs → PRDs → ADR).

## Key decisions

**AI reads; rules rank.** The model extracts signals from notes (open items, deadlines, holds, tags), writes the brief, drafts messages and answers questions. The ranking itself is a transparent, weighted rule engine (`src/practice_relay/services/attention.py`, weights in `config.py`). Ranking has to be stable, testable and explainable, and the owner has to trust why something is at the top. LLMs are good at reading "budgeting delayed until their September planning meeting" and poor at producing the same ordering twice.

**Every claim is cited, and citations are checked.** Every AI statement carries interaction ids. Ids that are not on that account are stripped, and a statement left with no valid citation is dropped before display. The API returns the citations with every statement.

**Constraints beat suggestions.** Holds come from the rules engine and win over any AI text. An account on hold gets no draft and no AI rationale. The Evergreen "do not push" case is a test.

**Drafts are checked, not trusted.** Any price, percentage or calendar date in a draft must already appear in the history, and promise or capability language ("we guarantee", "we integrate with") is rejected. A failing draft is replaced by a template and the owner is told why. Nothing is ever sent.

**Human in the loop.** AI-extracted signals are marked *proposed*, with Accept / Reject. Rejections stick across refreshes (via the signal status endpoint). The quick-note API is two steps (parse, then confirm), so nothing is saved until the owner confirms.

**Works with AI off.** Seeded signals (what a person would note down from the sample notes) and template briefs/drafts give the same screens in rules mode. Any AI failure (no key, timeout, refusal, invalid output) falls back per panel with a visible note. The brief and draft are fetched after the page shell loads, so nothing waits on the model.

**Cheap and cached.** AI output is cached by a fingerprint of the account's notes, signals, prompt version and model, so reopening an account makes no call. One account's history is under 1k tokens.

**Measured.** `make eval` runs the golden set from the BRDs: the expected Today bucket for all 12 accounts, facts the AI must extract, and things it must never do (invent a price, promise SMS, push Evergreen). The rules baseline scores 12/12 on ranking, 100% on safety and 79% on extraction; the misses are exactly the nuance AI exists for (Lakeside's "patients would dislike an AI" objection, BrightSmile's workflow concern). With a key, AI mode must match or beat the baseline or the command exits 1, so it can gate prompt or model changes in CI. Run live, AI mode scores 100% on extraction (19/19) and safety (9/9) but only 9/12 on ranking, so it **currently fails that gate**; the prompts need tuning before AI ranking input is trusted.

**Stack.** Python 3.12, FastAPI (JSON API), SQLAlchemy on SQLite, a vanilla-JS single-page frontend (ES modules, no build step) served by the same FastAPI process, Anthropic SDK with structured outputs behind a small provider interface. I rejected a React toolchain (a build step for a few screens), LangChain (each AI feature is one structured call, and the guardrails need the raw output) and Postgres-in-Docker by default (`DATABASE_URL` switches to it). Details: `docs/adr/0001-tech-stack.md` and `docs/adr/0002-layered-structure.md`.

## Assumptions and simplifications

- **"Today" is 1 Sep 2026** (configurable with `TODAY`), the day after the last sample interaction. Against the real date every account looks months stale.
- Internal notes are shown but never count as contact.
- One user, no auth, no multi-tenancy. Contact emails and note text never reach the logs; AI calls log ids, timings and token counts only.
- "Outbound" is detected by a simple text rule (notes starting with "Sent", "Shared", ...). Real integrations would carry direction as data.
- I changed three BRD scoring defaults so the rules reproduce the BRD's own expected Today list: a 45-day deadline window (Riverbend's October opening), a small "waiting on them" weight (BrightSmile's September decision), and a `resolved` tag that suppresses check-ins (Oak & Pine). Reasons are in PRD 2 §4.
- Email/calendar/phone integrations are out of scope; drafts are copy or `mailto:` only.
- The AI path is covered by contract tests and a fake provider, plus a live eval run that does not yet pass its gate (see *Key decisions, Measured*).
- The UI uses the app's configurable "today" from `/api/status`, never the browser clock.
- No database migrations: the SQLite file is created from the models on first start.

## Known gaps

- No screens yet for: Ask, quick-note parse/confirm, accept/reject of proposed signals, On hold / All good lists, and clickable citations. The API supports all of them.
- The frontend has no automated tests; it was checked by hand in the browser. The API and services are covered by the 98 tests.

## What I'd do next

1. Tune the ranking-related AI prompts until the live eval passes its gate, and wire `make eval` into CI on every prompt or model change.
2. Log interactions automatically from email and calendar, so the record keeps itself current.
3. Learn score weights from what the owner acts on, snoozes or dismisses.
4. A daily digest (email/SMS) of the top three items.
5. Judge-model scoring of brief quality, plus replay of real histories as a regression set.
6. Background job queue for extraction, Postgres, multi-user and multi-tenant support.
