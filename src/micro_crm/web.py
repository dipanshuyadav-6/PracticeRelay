"""FastAPI app: HTML pages and a JSON API over the same service functions."""

import logging
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

from micro_crm import actions, records, signals
from micro_crm.ai.provider import get_provider
from micro_crm.attention import Attention, build_today
from micro_crm.brief import build_brief
from micro_crm.config import AttentionWeights, Settings
from micro_crm.db import make_engine, make_session_factory
from micro_crm.models import INTERACTION_TYPES, TAGS
from micro_crm.seed import seed_all

HERE = Path(__file__).parent
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.filters["d"] = lambda v: f"{v.day} {v:%b}" if v else "—"
templates.env.filters["dy"] = lambda v: f"{v.day} {v:%b %Y}" if v else "—"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(
        level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = make_engine(settings.database_url)
        app.state.session_factory = make_session_factory(engine)
        with app.state.session_factory() as s:
            seed_all(s, settings.data_dir)
        app.state.provider = get_provider(settings)
        app.state.extraction = "idle"
        if app.state.provider and settings.ai_extract_on_startup:
            start_background_extraction(app)
        yield
        engine.dispose()

    app = FastAPI(title="Micro-CRM", lifespan=lifespan)
    app.state.settings = settings
    app.state.weights = AttentionWeights()
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    register_routes(app)
    register_ai_routes(app)
    return app


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as s:
        yield s


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


SessionDep = Depends(get_session)
SettingsDep = Depends(get_settings)


class InteractionIn(BaseModel):
    contact_id: str
    type: str
    occurred_at: date
    notes: str


class SignalIn(BaseModel):
    kind: str
    description: str
    source_ids: list[str]
    side: str | None = None
    tag: str | None = None
    due_date: date | None = None


class ActionIn(BaseModel):
    action: str
    days: int | None = None


def signal_json(s) -> dict:
    return {
        "id": s.id,
        "kind": s.kind,
        "side": s.side,
        "tag": s.tag,
        "description": s.description,
        "due_date": s.due_date,
        "source_ids": s.source_ids,
        "origin": s.origin,
        "status": s.status,
    }


def attention_json(a: Attention) -> dict:
    n = a.next_action
    return {
        "id": a.account.id,
        "name": a.account.name,
        "status": a.account.status,
        "score": a.score,
        "urgency": a.urgency,
        "stage": a.stage,
        "health": a.health,
        "days_since": a.days_since,
        "reasons": [
            {"code": r.code, "text": r.text, "points": r.points, "source_ids": r.source_ids}
            for r in a.reasons
        ],
        "next_action": {
            "kind": n.kind,
            "text": n.text,
            "contact": n.contact.name if n.contact else None,
            "channel": n.channel,
            "source_ids": n.source_ids,
        },
        "hold_until": a.hold.due_date if a.hold else None,
        "all_good_reason": a.all_good_reason,
        "suppressed": a.suppressed_by.action if a.suppressed_by else None,
    }


def summary_json(r: records.AccountSummary) -> dict:
    return {
        "id": r.account.id,
        "name": r.account.name,
        "status": r.account.status,
        "contacts": r.contact_count,
        "last_contact": r.last_contact.occurred_at if r.last_contact else None,
        "last_contact_type": r.last_contact.type if r.last_contact else None,
        "days_since": r.days_since,
    }


def render(request: Request, name: str, **ctx) -> HTMLResponse:
    s: Settings = request.app.state.settings
    base = {
        "today": s.today,
        "ai_on": getattr(request.app.state, "provider", None) is not None,
        "ai_model": s.ai_model,
        "extraction": getattr(request.app.state, "extraction", ""),
    }
    return templates.TemplateResponse(request, name, {**base, **ctx})


def account_or_404(session: Session, account_id: str) -> records.AccountDetail:
    try:
        return records.get_account_detail(session, account_id)
    except records.NotFound:
        raise HTTPException(404, "account not found") from None


def register_routes(app: FastAPI) -> None:

    def back(next_url: str | None, account_id: str) -> RedirectResponse:
        target = next_url if next_url and next_url.startswith("/") else f"/accounts/{account_id}"
        return RedirectResponse(target, status_code=303)

    @app.get("/", response_class=HTMLResponse)
    def today_page(
        request: Request,
        status: str | None = None,
        urgency: str | None = None,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        view = build_today(session, settings.today, request.app.state.weights)
        items = [
            a
            for a in view.needs_action
            if (not status or a.account.status == status) and (not urgency or a.urgency == urgency)
        ]
        return render(request, "today.html", view=view, items=items, status=status, urgency=urgency)

    @app.post("/accounts/{account_id}/actions")
    def action_form(
        account_id: str,
        action: str = Form(...),
        days: int | None = Form(None),
        next: str | None = Form(None),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        if action == "undo":
            actions.undo(session, account_id)
        else:
            try:
                actions.record(session, account_id, action, settings.today, days)
            except records.ValidationError as e:
                raise HTTPException(422, str(e)) from None
        return back(next or "/", account_id)

    @app.post("/accounts/{account_id}/signals")
    def signal_form(
        account_id: str,
        kind: str = Form(...),
        description: str = Form(...),
        source_ids: str = Form(""),
        side: str | None = Form(None),
        tag: str | None = Form(None),
        due_date: str | None = Form(None),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        ids = [x.strip() for x in source_ids.split(",") if x.strip()]
        if not ids and detail.interactions:
            ids = [detail.interactions[0].id]  # default: cite the latest interaction
        try:
            signals.add_signal(
                session,
                account_id,
                kind=kind,
                description=description,
                source_ids=ids,
                side=side or None,
                tag=tag or None,
                due_date=date.fromisoformat(due_date) if due_date else None,
                raised_on=settings.today,
            )
        except records.ValidationError as e:
            return RedirectResponse(f"/accounts/{account_id}?error={e}", status_code=303)
        return back(None, account_id)

    @app.post("/signals/{signal_id}/status")
    def signal_status_form(
        signal_id: str,
        status: str = Form(...),
        next: str | None = Form(None),
        session: Session = SessionDep,
    ):
        try:
            s = signals.set_status(session, signal_id, status)
        except records.ValidationError as e:
            raise HTTPException(404, str(e)) from None
        return back(next, s.account_id)

    @app.get("/accounts", response_class=HTMLResponse)
    def accounts_page(
        request: Request,
        status: str | None = None,
        q: str | None = None,
        sort: str = "silence",
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        rows = records.list_accounts(session, settings.today, status or None, q, sort)
        return render(request, "accounts.html", rows=rows, status=status, q=q or "", sort=sort)

    @app.get("/accounts/{account_id}", response_class=HTMLResponse)
    def account_page(
        request: Request,
        account_id: str,
        contact: str | None = None,
        type: str | None = None,
        error: str | None = None,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        timeline = [
            i
            for i in detail.interactions
            if (not contact or i.contact_id == contact) and (not type or i.type == type)
        ]
        summary = records.summarize(detail.account, settings.today)
        return render(
            request,
            "account.html",
            detail=detail,
            summary=summary,
            timeline=timeline,
            f_contact=contact,
            f_type=type,
            error=error,
            types=INTERACTION_TYPES,
            tags=TAGS,
            brief=build_brief(detail.account, settings.today, request.app.state.weights),
            other_signals=[x for x in detail.account.signals if not x.active],
        )

    @app.post("/accounts/{account_id}/interactions")
    def log_interaction_form(
        account_id: str,
        contact_id: str = Form(...),
        type: str = Form(...),
        occurred_at: date = Form(...),
        notes: str = Form(...),
        open_item: str = Form(""),
        open_item_due: str = Form(""),
        hold_until: str = Form(""),
        hold_reason: str = Form(""),
        tag: str = Form(""),
        tag_note: str = Form(""),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        try:
            i = records.log_interaction(
                session,
                account_id,
                contact_id=contact_id,
                type=type,
                occurred_at=occurred_at,
                notes=notes,
                today=settings.today,
            )
            # Optional follow-up fields (BRD 2 A9) cite the interaction just logged.
            src = [i.id]
            if open_item.strip():
                due = date.fromisoformat(open_item_due) if open_item_due else None
                signals.add_signal(
                    session,
                    account_id,
                    kind="open_item",
                    side="us",
                    description=open_item,
                    source_ids=src,
                    due_date=due,
                    raised_on=occurred_at,
                )
            if hold_until:
                signals.add_signal(
                    session,
                    account_id,
                    kind="hold",
                    description=hold_reason or "Asked for space",
                    due_date=date.fromisoformat(hold_until),
                    source_ids=src,
                )
            if tag:
                signals.add_signal(
                    session,
                    account_id,
                    kind="tag",
                    tag=tag,
                    description=tag_note or notes,
                    source_ids=src,
                )
        except records.ValidationError as e:
            return RedirectResponse(f"/accounts/{account_id}?error={e}", status_code=303)
        return RedirectResponse(f"/accounts/{account_id}", status_code=303)

    # ---- JSON API ----
    @app.get("/api/today")
    def api_today(
        request: Request, session: Session = SessionDep, settings: Settings = SettingsDep
    ):
        v = build_today(session, settings.today, request.app.state.weights)
        return {
            "today": settings.today,
            **{
                k: [attention_json(a) for a in getattr(v, k)]
                for k in ("needs_action", "on_hold", "all_good", "handled")
            },
        }

    @app.get("/api/accounts/{account_id}/brief")
    def api_brief(
        request: Request,
        account_id: str,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        detail = account_or_404(session, account_id)
        b = build_brief(detail.account, settings.today, request.app.state.weights)
        return {
            **attention_json(b.attention),
            "primary_contact": b.primary_contact.name if b.primary_contact else None,
            "last_contact": b.last_contact.id if b.last_contact else None,
            "last_ask": b.last_ask.id if b.last_ask else None,
            "signals": [signal_json(x) for x in detail.account.signals],
        }

    @app.post("/api/accounts/{account_id}/actions", status_code=201)
    def api_action(
        account_id: str,
        body: ActionIn,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        try:
            a = actions.record(session, account_id, body.action, settings.today, body.days)
        except records.ValidationError as e:
            raise HTTPException(422, str(e)) from None
        return {"id": a.id, "until": a.until}

    @app.post("/api/accounts/{account_id}/signals", status_code=201)
    def api_add_signal(
        account_id: str,
        body: SignalIn,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        try:
            s = signals.add_signal(
                session, account_id, raised_on=settings.today, **body.model_dump()
            )
        except records.ValidationError as e:
            raise HTTPException(422, str(e)) from None
        return signal_json(s)

    @app.post("/api/signals/{signal_id}/status")
    def api_signal_status(signal_id: str, status: str, session: Session = SessionDep):
        try:
            return signal_json(signals.set_status(session, signal_id, status))
        except records.ValidationError as e:
            raise HTTPException(404, str(e)) from None

    @app.get("/api/accounts")
    def api_accounts(
        status: str | None = None,
        q: str | None = None,
        sort: str = "silence",
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        return [
            summary_json(r) for r in records.list_accounts(session, settings.today, status, q, sort)
        ]

    @app.get("/api/accounts/{account_id}")
    def api_account(
        account_id: str, session: Session = SessionDep, settings: Settings = SettingsDep
    ):
        detail = account_or_404(session, account_id)
        return {
            **summary_json(records.summarize(detail.account, settings.today)),
            "created_at": detail.account.created_at,
            "contact_list": [
                {"id": c.id, "name": c.name, "role": c.role, "email": c.email}
                for c in detail.contacts
            ],
            "interactions": [
                {
                    "id": i.id,
                    "contact_id": i.contact_id,
                    "type": i.type,
                    "occurred_at": i.occurred_at,
                    "notes": i.notes,
                }
                for i in detail.interactions
            ],
        }

    @app.post("/api/accounts/{account_id}/interactions", status_code=201)
    def api_log_interaction(
        account_id: str,
        body: InteractionIn,
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        try:
            i = records.log_interaction(
                session, account_id, today=settings.today, **body.model_dump()
            )
        except records.ValidationError as e:
            raise HTTPException(422, str(e)) from None
        return {"id": i.id}


from micro_crm.web_ai import register_ai_routes, start_background_extraction  # noqa: E402

app = create_app()
