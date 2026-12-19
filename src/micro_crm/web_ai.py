"""PRD 3 routes: AI brief, drafts, free-text logging, ask, signal refresh.

AI panels are HTML fragments fetched after the page loads, so no page waits on the model.
"""

import logging
import threading
from datetime import date

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from micro_crm import records
from micro_crm.ai import service
from micro_crm.config import Settings
from micro_crm.web import SessionDep, SettingsDep, account_or_404, render

log = logging.getLogger("micro_crm.ai")


def start_background_extraction(app: FastAPI) -> None:
    """On startup in AI mode, re-read every account's notes once (cached by fingerprint)."""

    def run():
        app.state.extraction = "running"
        try:
            with app.state.session_factory() as s:
                service.refresh_all(s, app.state.provider, app.state.settings.today)
            app.state.extraction = "done"
        except Exception:  # never take the app down; rules signals stay in place
            log.exception("background extraction failed")
            app.state.extraction = "failed"

    threading.Thread(target=run, daemon=True, name="extract-signals").start()


def register_ai_routes(app: FastAPI) -> None:
    def provider(request: Request):
        return request.app.state.provider

    def weights(request: Request):
        return request.app.state.weights

    @app.get("/accounts/{account_id}/insight", response_class=HTMLResponse)
    def insight_fragment(
        request: Request,
        account_id: str,
        refresh: bool = False,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        view = service.get_insight(
            session,
            detail.account,
            provider(request),
            settings.today,
            weights(request),
            force=refresh,
        )
        return render(request, "_insight.html", view=view, account=detail.account)

    @app.get("/accounts/{account_id}/draft", response_class=HTMLResponse)
    def draft_fragment(
        request: Request,
        account_id: str,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        view = service.draft_followup(
            session, detail.account, provider(request), settings.today, weights(request)
        )
        return render(request, "_draft.html", view=view, account=detail.account)

    @app.post("/accounts/{account_id}/signals/refresh")
    def refresh_signals(
        request: Request,
        account_id: str,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        r = service.refresh_signals(
            session, detail.account, provider(request), settings.today, force=True
        )
        msg = r.note or f"AI re-read the notes: {r.added} signals proposed"
        return RedirectResponse(f"/accounts/{account_id}?error={msg}", status_code=303)

    @app.post("/signals/refresh-all")
    def refresh_all(
        request: Request, session: Session = SessionDep, settings: Settings = SettingsDep
    ):
        if provider(request) is not None:
            service.refresh_all(session, provider(request), settings.today)
        return RedirectResponse("/", status_code=303)

    @app.post("/accounts/{account_id}/notes/parse", response_class=HTMLResponse)
    def parse_note(
        request: Request,
        account_id: str,
        note: str = Form(...),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        parsed = service.parse_note(
            session, detail.account, provider(request), note, settings.today
        )
        open_signals = {s.id: s for s in detail.account.signals if s.active}
        return render(
            request, "confirm_note.html", detail=detail, p=parsed, open_signals=open_signals
        )

    @app.post("/accounts/{account_id}/notes/confirm")
    def confirm_note(
        account_id: str,
        contact_id: str = Form(...),
        type: str = Form(...),
        occurred_at: date = Form(...),
        notes: str = Form(...),
        close_signal_ids: list[str] = Form([]),
        new_kind: list[str] = Form([]),
        new_side: list[str] = Form([]),
        new_tag: list[str] = Form([]),
        new_description: list[str] = Form([]),
        new_date: list[str] = Form([]),
        mode: str = Form("rules"),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        new = [
            {
                "kind": k,
                "side": sd or None,
                "tag": t or None,
                "description": d,
                "date": date.fromisoformat(dt) if dt else None,
            }
            for k, sd, t, d, dt in zip(
                new_kind, new_side, new_tag, new_description, new_date, strict=False
            )
            if d.strip()
        ]
        parsed = service.ParsedNote(
            mode, contact_id, type, occurred_at, notes, new, [c for c in close_signal_ids if c]
        )
        try:
            service.confirm_note(session, account_id, parsed, settings.today)
        except records.ValidationError as e:
            return RedirectResponse(f"/accounts/{account_id}?error={e}", status_code=303)
        return RedirectResponse(f"/accounts/{account_id}", status_code=303)

    @app.get("/ask", response_class=HTMLResponse)
    def ask_page(
        request: Request,
        q: str = "",
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        answer = service.ask(session, provider(request), q, settings.today) if q.strip() else None
        return render(request, "ask.html", q=q, answer=answer)

    # ---- JSON API ----
    @app.get("/api/accounts/{account_id}/insight")
    def api_insight(
        request: Request,
        account_id: str,
        refresh: bool = False,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        v = service.get_insight(
            session,
            detail.account,
            provider(request),
            settings.today,
            weights(request),
            force=refresh,
        )
        return {
            "mode": v.mode,
            "note": v.note,
            "generated_at": v.generated_at,
            "dropped": v.dropped,
            "narrative": [x.model_dump() for x in v.narrative],
            "key_facts": [x.model_dump() for x in v.facts],
            "rationale": v.rationale.model_dump(),
        }

    @app.post("/api/accounts/{account_id}/draft")
    def api_draft(
        request: Request,
        account_id: str,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        v = service.draft_followup(
            session, detail.account, provider(request), settings.today, weights(request)
        )
        return {
            "mode": v.mode,
            "to": v.contact.email if v.contact else None,
            "subject": v.subject,
            "body": v.body,
            "source_ids": v.source_ids,
            "problems": v.problems,
            "note": v.note,
        }

    @app.get("/api/ask")
    def api_ask(
        request: Request, q: str, session: Session = SessionDep, settings: Settings = SettingsDep
    ):
        a = service.ask(session, provider(request), q, settings.today)
        return {
            "mode": a.mode,
            "answer_found": a.answer_found,
            "answer": a.answer,
            "matches": [
                {"account_id": acc.id, "name": acc.name, **m.model_dump()} for acc, m in a.matches
            ],
        }
