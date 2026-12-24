# PracticeRelay

An AI-assisted micro-CRM for a small business owner who sells an AI receptionist to dental practices.

Run it: `uv sync && uv run practice-relay`, then open http://127.0.0.1:8000. It works with no API key (rules mode); set `ANTHROPIC_API_KEY` to turn AI on.

## What I chose to build and why

The brief lists four jobs: keep track of relationships, see who needs attention, understand an account quickly, and decide what to do next. I treated *who needs attention* as the core problem, because the sample notes hide the real risk in free text: Parkview asked whether onboarding can finish before 15 Sep and nobody replied, Julia asked for a call "this week", Riverbend never booked its demo, and Evergreen asked not to be pushed. A list sorted by "longest silence" gets all four wrong.

What the app does:

- **Overview**: accounts needing attention, ranked, each with the reasons and the next action. Also account counts, an interactions-over-time chart (7 days, 30 days, all) and a prospect/customer split.
- **Accounts**: all 12 accounts, searchable and filterable, with days since last contact.
- **Account detail**: an AI brief (narrative and key facts), why this action is suggested, signals (open items, holds, deadlines), contacts and timeline. You can mark it done, snooze a week, draft a follow-up, or log an interaction.
- **Follow-ups**: the open items the owner owes, grouped Overdue / Today / Upcoming / Completed.
- **Activity**: all interactions, filterable by type.

AI is used where it saves effort or adds judgement: reading notes into signals, writing the brief, drafting messages. Ranking is not AI.

## Key product and technical decisions

- **AI reads, rules rank.** The order of the list comes from a transparent weighted rule engine (`services/attention.py`, weights in `config.py`), so it is stable, testable and explainable. The model extracts open items, deadlines, holds and tags from notes, and writes the brief and drafts.
- **Citations are checked.** Every AI statement carries interaction ids. Ids that are not on that account are stripped, and a statement left with no valid citation is dropped.
- **Constraints beat suggestions.** A hold (for example Evergreen's "do not push") wins over any suggestion. An account on hold gets no draft.
- **Drafts are checked, not trusted.** Prices, percentages and dates in a draft must already appear in the history, and promise or capability language is rejected and replaced by a template. Drafts are never sent.
- **Works with AI off.** Seeded signals plus template briefs and drafts give the same screens in rules mode. Any AI failure falls back per panel with a note. AI output is cached by a fingerprint of the account's notes, so reopening an account makes no call.
- **Measured.** `make eval` scores the 12 accounts against an answer key written from the BRDs: ranking, extracted facts, and things the app must never do. Rules mode scores 12/12 on ranking, 15/19 on extraction and 9/9 on safety. With the live model, extraction is 19/19 and safety 9/9, but ranking is 9/12, so it does not yet meet the rules baseline on ranking (see next steps).
- **Stack.** Python 3.12, FastAPI, SQLAlchemy on SQLite, a vanilla-JS frontend with no build step, and the Anthropic SDK behind a small provider interface. I rejected a React toolchain (a build step for a few screens), LangChain (each AI feature is one structured call and the guardrails need the raw output) and Postgres by default (`DATABASE_URL` switches to it).
- **Layers.** `presentation/` (the UI) calls `api/` (thin FastAPI routes), which calls `services/` (business rules, no HTTP), which uses `data/` (models, seeding). The UI talks to the backend only through `/api`.
- **Process.** Requirements are in `docs/` (BRDs, then PRDs, then ADRs), and the build followed them in three steps: a record, then rules, then AI.

## Assumptions and simplifications

- **"Today" is 1 Sep 2026** (configurable with `TODAY`), the day after the last sample interaction. Against the real date every account looks months stale.
- Internal notes are shown but never count as contact.
- One user, no login, no multi-tenancy. Contact details and note text are not logged.
- "Outbound" is detected by a simple text rule (notes starting with "Sent", "Shared", and so on). Real integrations would record direction as data.
- I changed three BRD scoring defaults so the rules reproduce the BRD's own expected list: a 45-day deadline window, a small "waiting on them" weight, and a `resolved` tag that suppresses check-ins.
- No email, calendar or phone integration. Drafts are for copying only.
- The SQLite database is created and seeded from `data/` on first start. There are no migrations.

## What I would improve or build next

1. **Pass the AI ranking eval.** Tune the extraction prompt so the model's signals put all 12 accounts in the expected bucket, then run `make eval` in CI on every prompt or model change.
2. **Finish the UI for features the API already has**: ask questions across accounts ("Which prospects asked about Dentrix?"), paste a free-text note and confirm the fields it fills in, accept or reject AI-proposed signals, show the on-hold and all-good lists, and show citations as links. Add frontend tests.
3. Log interactions automatically from email and calendar, so the record keeps itself current.
4. Learn the score weights from what the owner acts on, snoozes or dismisses.
5. A daily digest of the top three items.
6. Auth, Postgres and multi-user support, and a deployed instance.
