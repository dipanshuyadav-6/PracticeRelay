"""Application factory: wires the data layer, services and routers together."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from practice_relay.api.paths import PRESENTATION_DIR
from practice_relay.api.routers import accounts, ai, pages, signals, today
from practice_relay.config import AttentionWeights, Settings
from practice_relay.data.db import make_engine, make_session_factory
from practice_relay.data.seed import seed_all
from practice_relay.services.ai import service
from practice_relay.services.ai.provider import get_provider

log = logging.getLogger("practice_relay")


class RevalidatingStaticFiles(StaticFiles):
    """Static assets are revalidated on every load, so a redeploy never serves stale JS."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


def start_background_extraction(app: FastAPI) -> None:
    """In AI mode, re-read every account's notes once at startup (cached by fingerprint)."""
    import threading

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

    app = FastAPI(title="PracticeRelay", lifespan=lifespan)
    app.state.settings = settings
    app.state.weights = AttentionWeights()
    app.mount("/static", RevalidatingStaticFiles(directory=PRESENTATION_DIR), name="static")
    for r in (today, accounts, signals, ai, pages):
        app.include_router(r.router)
    return app


app = create_app()
