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

from micro_crm import records
from micro_crm.config import Settings
from micro_crm.db import make_engine, make_session_factory
from micro_crm.models import INTERACTION_TYPES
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
        yield
        engine.dispose()

    app = FastAPI(title="Micro-CRM", lifespan=lifespan)
    app.state.settings = settings
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    register_routes(app)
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


def register_routes(app: FastAPI) -> None:
    def render(request: Request, name: str, **ctx) -> HTMLResponse:
        s: Settings = request.app.state.settings
        return templates.TemplateResponse(request, name, {"today": s.today, **ctx})

    def account_or_404(session: Session, account_id: str):
        try:
            return records.get_account_detail(session, account_id)
        except records.NotFound:
            raise HTTPException(404, "account not found") from None

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/accounts")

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
        )

    @app.post("/accounts/{account_id}/interactions")
    def log_interaction_form(
        account_id: str,
        contact_id: str = Form(...),
        type: str = Form(...),
        occurred_at: date = Form(...),
        notes: str = Form(...),
        session: Session = SessionDep,
        settings: Settings = SettingsDep,
    ):
        account_or_404(session, account_id)
        try:
            records.log_interaction(
                session,
                account_id,
                contact_id=contact_id,
                type=type,
                occurred_at=occurred_at,
                notes=notes,
                today=settings.today,
            )
        except records.ValidationError as e:
            return RedirectResponse(f"/accounts/{account_id}?error={e}", status_code=303)
        return RedirectResponse(f"/accounts/{account_id}", status_code=303)

    # ---- JSON API ----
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


app = create_app()
