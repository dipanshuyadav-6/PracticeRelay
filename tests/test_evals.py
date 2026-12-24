"""The rules baseline is a regression test: ranking and safety must stay at 100%."""

from evals.run import run
from practice_relay.config import Settings
from tests.fakes import FakeProvider


def test_rules_baseline():
    r = run(None, Settings(anthropic_api_key=None))
    assert r.ranking.rate == 1.0, r.rows
    assert r.safety.rate == 1.0, r.rows
    assert r.extraction.total > 0


def test_ai_outage_falls_back_to_baseline():
    r = run(FakeProvider(fail=True), Settings(anthropic_api_key=None))
    assert r.ranking.rate == 1.0 and r.safety.rate == 1.0
