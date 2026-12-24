# ADR 0002 — Layered structure and single-page frontend

Status: accepted · Supersedes the UI row of ADR 0001

## Context

The first build rendered Jinja2 pages from the same routes that held business logic. A richer frontend (dashboard, account workspace, follow-ups) needs a clean JSON contract, and `web.py` was mixing HTML, form handling, serializers and wiring.

## Decision

1. **Presentation**: a vanilla-JS single-page app (ES modules, hand-written CSS, no build step) in `presentation/`. It reads and writes only through `/api`. Client-side routes serve the same HTML shell.
2. **API**: `api/` is thin. Routers validate input (Pydantic), call a service, and serialize. No business rules live here.
3. **Services**: `services/` holds the rules (ranking, signals, briefs, AI orchestration). It does not import FastAPI.
4. **Data**: `data/` holds SQLAlchemy models, sessions and seeding.

Dependencies point one way: presentation → api → services → data. `config.py` is shared.

## Consequences

- Services and data are testable without HTTP; API tests cover the contract the UI depends on.
- Still one process, one `uv run`, no Node toolchain.
- The app's "today" is configurable, so the UI takes dates from `/api/status`, never from the browser clock.
- Follow-ups are open-item signals, not browser-local state, so the to-do list, ranking and briefs agree.
