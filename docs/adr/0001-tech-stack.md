# ADR 0001 — Tech stack

Status: accepted (UI row superseded by ADR 0002) · Date: 19 Dec 2026

## Decision

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12 | The role's primary language; owner asked for a Python backend |
| Packaging | uv | One tool for the interpreter, venv, lockfile and running commands; reviewers run `uv run …` with no manual venv |
| Web framework | FastAPI | Typed request models, JSON API and HTML from one app, the stack named in the JD |
| UI | Server-rendered Jinja2 templates + a little vanilla JS, hand-written CSS | No Node toolchain, no build step, one process. The product is a few screens of lists and forms; a SPA would add a second codebase without improving the core experience |
| Database | SQLite through SQLAlchemy 2.0 | Zero setup for the reviewer. Schema and queries are portable; `DATABASE_URL` switches to PostgreSQL |
| AI | Anthropic Python SDK behind a small `LLMProvider` protocol, structured outputs via Pydantic | Direct SDK keeps the call surface visible and testable; the protocol makes the vendor a config choice |
| Config | pydantic-settings (`.env` supported) | One typed settings object; `TODAY`, `ANTHROPIC_API_KEY`, weights |
| Tests / lint | pytest, FastAPI TestClient, ruff | Standard, fast |

## Rejected options

- **React/Next.js front end.** Better for rich interaction, but needs Node, a build and an API contract to keep in sync. Not worth it inside a 4–6 hour box for a backend-focused role.
- **Django.** Admin is tempting, but its ORM/admin conventions add weight and FastAPI matches the JD's async/API emphasis.
- **PostgreSQL + Docker by default.** Realistic for production, but makes "clone and run" depend on Docker. Kept as an option through `DATABASE_URL`.
- **LangChain / LlamaIndex.** Each AI feature here is one structured call with no retrieval chain or agent loop. A framework would hide the prompt and the validation logic that the guardrails depend on.
- **LLM-ranked Today list.** Rejected: ranking must be stable, testable and explainable (BRD 3 BR3.5). The LLM supplies signals; rules rank.
- **Redis cache / background queue.** Caching AI output by input fingerprint in the database covers the need at this scale.
