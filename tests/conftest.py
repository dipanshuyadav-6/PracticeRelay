from datetime import date

import pytest
from fastapi.testclient import TestClient

from practice_relay.api.app import create_app
from practice_relay.config import Settings
from practice_relay.data.db import make_engine, make_session_factory
from practice_relay.data.seed import seed_all

TODAY = date(2026, 9, 1)


@pytest.fixture
def settings() -> Settings:
    return Settings(database_url="sqlite://", today=TODAY, anthropic_api_key=None)


@pytest.fixture
def session(settings):
    engine = make_engine(settings.database_url)
    factory = make_session_factory(engine)
    with factory() as s:
        seed_all(s, settings.data_dir)
        yield s


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as c:
        yield c
