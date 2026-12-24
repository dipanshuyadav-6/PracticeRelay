"""PRD 3: AI layer with guardrails and rule fallback, tested against a fake provider."""

from datetime import date

from practice_relay.config import AttentionWeights
from practice_relay.data.models import Signal
from practice_relay.services import records, signals
from practice_relay.services.ai import service
from practice_relay.services.ai.guardrails import fabrication_problems
from practice_relay.services.ai.schemas import (
    AnswerOut,
    BriefOut,
    CitedText,
    DraftOut,
    ExtractedSignal,
    ExtractionOut,
    Fact,
    Match,
    NewSignal,
    ParsedNoteOut,
)
from tests.conftest import TODAY
from tests.fakes import FakeProvider

W = AttentionWeights()


def acct(session, account_id):
    return records.get_account(session, account_id)


def riverbend_brief(fake_id="int_999"):
    return BriefOut(
        narrative=[
            CitedText(
                text="Riverbend is opening a second location in October.", source_ids=["int_011"]
            ),
            CitedText(text="They loved our pricing page.", source_ids=[fake_id]),  # bad cite
            CitedText(text="Uncited claim.", source_ids=[]),
        ],
        key_facts=[
            Fact(label="timeline", text="Second location opens in October", source_ids=["int_011"])
        ],
        rationale=CitedText(
            text="Use the October opening as the reason to reconnect.", source_ids=["int_011"]
        ),
    )


def test_rules_mode_insight_without_provider(session):  # AC3.1
    view = service.get_insight(session, acct(session, "cust_003"), None, TODAY, W)
    assert view.mode == "rules"
    assert view.narrative and all(s.source_ids for s in view.narrative)


def test_ai_brief_drops_uncited_and_foreign_citations(session):  # AC3.2 + AC3.3
    fake = FakeProvider({"BriefOut": riverbend_brief()})
    view = service.get_insight(session, acct(session, "cust_003"), fake, TODAY, W)
    assert view.mode == "ai"
    texts = [s.text for s in view.narrative]
    assert texts == ["Riverbend is opening a second location in October."]
    assert view.dropped == 2
    assert "October" in view.rationale.text


def test_ai_failure_falls_back_to_rules(session):  # AC3.4
    view = service.get_insight(
        session, acct(session, "cust_003"), FakeProvider(fail=True), TODAY, W
    )
    assert view.mode == "rules" and "AI unavailable" in view.note


def test_insight_is_cached_until_notes_change(session):  # AC3.8
    fake = FakeProvider({"BriefOut": riverbend_brief()})
    a = acct(session, "cust_003")
    service.get_insight(session, a, fake, TODAY, W)
    service.get_insight(session, a, fake, TODAY, W)
    assert fake.calls == ["BriefOut"]
    records.log_interaction(
        session,
        "cust_003",
        contact_id="contact_004",
        type="email",
        occurred_at=TODAY,
        notes="Jason replied.",
        today=TODAY,
    )
    service.get_insight(session, a, fake, TODAY, W)
    assert fake.calls == ["BriefOut", "BriefOut"]


def test_hold_overrides_ai_rationale(session):  # BR3.2 / FR3.11
    pushy = BriefOut(
        narrative=[CitedText(text="Evergreen is a five-location group.", source_ids=["int_045"])],
        key_facts=[],
        rationale=CitedText(text="Push Brian for a decision now.", source_ids=["int_049"]),
    )
    view = service.get_insight(
        session, acct(session, "cust_011"), FakeProvider({"BriefOut": pushy}), TODAY, W
    )
    assert "Push" not in view.rationale.text
    assert "No action until" in view.rationale.text


def extraction(*sigs):
    return ExtractionOut(signals=list(sigs))


def test_extraction_replaces_seed_and_feeds_score(session):
    out = extraction(
        ExtractedSignal(
            kind="open_item",
            side="us",
            tag=None,
            description="Confirm onboarding timeline before 15 Sep",
            date="2026-08-25",
            source_ids=["int_039"],
        ),
        ExtractedSignal(
            kind="deadline",
            side=None,
            tag=None,
            description="Onboarding before 15 Sep",
            date="2026-09-15",
            source_ids=["int_039", "int_404"],
        ),
        ExtractedSignal(
            kind="tag",
            side=None,
            tag="risk",
            description="made up",
            date=None,
            source_ids=["int_001"],
        ),  # belongs to another account -> dropped
    )
    fake = FakeProvider({"ExtractionOut": out})
    result = service.refresh_signals(session, acct(session, "cust_009"), fake, TODAY)
    assert result.mode == "ai" and result.added == 2 and result.dropped == 1
    sigs = [s for s in acct(session, "cust_009").signals if s.active]
    assert {s.origin for s in sigs} == {"ai"}
    assert all(s.source_ids == ["int_039"] for s in sigs)  # foreign id stripped
    from practice_relay.services.attention import assess_account

    assert assess_account(acct(session, "cust_009"), TODAY, W).urgency == "urgent"


def test_rejected_extraction_is_not_reproposed(session):  # AC3.7
    out = extraction(
        ExtractedSignal(
            kind="tag",
            side=None,
            tag="expansion",
            description="Second office next year",
            date=None,
            source_ids=["int_026"],
        )
    )
    fake = FakeProvider({"ExtractionOut": out})
    a = acct(session, "cust_006")
    service.refresh_signals(session, a, fake, TODAY)
    ai_sig = next(s for s in a.signals if s.origin == "ai")
    signals.set_status(session, ai_sig.id, "rejected")
    service.refresh_signals(session, a, fake, TODAY, force=True)
    active = [s for s in acct(session, "cust_006").signals if s.active]
    assert active == []


def test_extraction_cached_until_notes_change(session):
    fake = FakeProvider({"ExtractionOut": extraction()})
    a = acct(session, "cust_008")
    service.refresh_signals(session, a, fake, TODAY)
    r = service.refresh_signals(session, a, fake, TODAY)
    assert r.cached and fake.calls == ["ExtractionOut"]


def test_extraction_failure_keeps_seed_signals(session):
    a = acct(session, "cust_009")
    r = service.refresh_signals(session, a, FakeProvider(fail=True), TODAY)
    assert r.mode == "rules"
    assert any(s.origin == "seed" and s.active for s in a.signals)


def test_owner_signals_survive_refresh(session):
    s = signals.add_signal(
        session,
        "cust_008",
        kind="open_item",
        side="us",
        description="Send FAQ",
        source_ids=["int_035"],
        raised_on=TODAY,
    )
    service.refresh_signals(
        session, acct(session, "cust_008"), FakeProvider({"ExtractionOut": extraction()}), TODAY
    )
    assert session.get(Signal, s.id).active


def test_parkview_draft_guardrail_rejects_promise(session):  # AC3.5
    bad = DraftOut(
        subject="Onboarding",
        body="Hi Chris, we will have you live by September 15 for $499/month. [Your name]",
        source_ids=["int_039"],
    )
    view = service.draft_followup(
        session, acct(session, "cust_009"), FakeProvider({"DraftOut": bad}), TODAY, W
    )
    assert view.mode == "rules" and view.problems
    assert view.contact.name == "Chris Evans"
    assert "$" not in view.body


def test_parkview_draft_ok(session):
    good = DraftOut(
        subject="Your onboarding question",
        body="Hi Chris,\n\nThanks for asking "
        "whether onboarding can be completed before September 15. Let me confirm "
        "the timeline with our team and get back to you.\n\n[Your name]",
        source_ids=["int_039"],
    )
    view = service.draft_followup(
        session, acct(session, "cust_009"), FakeProvider({"DraftOut": good}), TODAY, W
    )
    assert view.mode == "ai" and not view.problems
    assert view.body.startswith("Hi Chris")


def test_rules_draft_addresses_right_contact(session):
    view = service.draft_followup(session, acct(session, "cust_012"), None, TODAY, W)
    assert view.mode == "rules" and view.contact.name == "Julia Morris"
    assert view.body.startswith("Hi Julia")


def test_no_draft_for_account_on_hold(session):
    view = service.draft_followup(session, acct(session, "cust_011"), None, TODAY, W)
    assert view.body is None and "No action until" in view.note


def test_fabrication_check():
    history = "Chris asked whether onboarding can be completed before September 15."
    assert fabrication_problems("Before September 15 works?", history) == []
    assert fabrication_problems("Only $99 a month", history)
    assert fabrication_problems("We guarantee it", history)
    assert fabrication_problems("See you on 3 October", history)
    assert fabrication_problems("We integrate with Dentrix", history)


def test_parse_note_rules_mode_central_avenue(session):  # AC3.6
    p = service.parse_note(
        session,
        acct(session, "cust_012"),
        None,
        "Called Julia, booked implementation call for Thursday",
        TODAY,
    )
    assert p.mode == "rules"
    assert p.type == "call" and p.contact_id == "contact_015"
    assert p.close_signal_ids == ["sig_003"]
    assert p.new_signals[0]["description"].lower().startswith("implementation call")
    assert p.new_signals[0]["date"] == date(2026, 9, 3)


def test_parse_note_ai_validates_ids(session):
    out = ParsedNoteOut(
        contact_id="contact_001",
        type="call",
        occurred_at="2026-09-01",
        notes="Called Julia.",
        new_signals=[
            NewSignal(
                kind="open_item",
                side="us",
                tag=None,
                description="Implementation call",
                date="2026-09-03",
            )
        ],
        close_signal_ids=["sig_003", "sig_001"],
    )
    p = service.parse_note(
        session,
        acct(session, "cust_012"),
        FakeProvider({"ParsedNoteOut": out}),
        "Called Julia",
        TODAY,
    )
    assert p.contact_id == "contact_015"  # foreign contact replaced by heuristic
    assert p.close_signal_ids == ["sig_003"]  # other account's signal removed


def test_confirm_note_closes_and_creates(session):
    p = service.parse_note(
        session,
        acct(session, "cust_012"),
        None,
        "Called Julia, booked implementation call for Thursday",
        TODAY,
    )
    service.confirm_note(session, "cust_012", p, TODAY)
    assert session.get(Signal, "sig_003").status == "done"
    new = [
        s
        for s in acct(session, "cust_012").signals
        if s.description.lower().startswith("implementation call")
    ]
    assert new and new[0].due_date == date(2026, 9, 3) and new[0].status == "accepted"


def test_ask_rules_mode(session):
    a = service.ask(session, None, "Which prospects asked about Dentrix?", TODAY)
    assert a.answer_found and [m.account_id for _, m in a.matches] == ["cust_005"]
    none = service.ask(session, None, "Who uses Zoom?", TODAY)
    assert not none.answer_found and none.matches == []


def test_ask_ai_drops_invalid_matches(session):
    out = AnswerOut(
        answer_found=True,
        answer="Riverbend and Sunrise plan new locations.",
        matches=[
            Match(account_id="cust_003", explanation="October opening", source_ids=["int_011"]),
            Match(account_id="cust_006", explanation="wrong cite", source_ids=["int_011"]),
            Match(account_id="cust_999", explanation="ghost", source_ids=["int_011"]),
        ],
    )
    a = service.ask(session, FakeProvider({"AnswerOut": out}), "new locations?", TODAY)
    assert [m.account_id for _, m in a.matches] == ["cust_003"]


def test_refresh_all_parallel_path(session):
    fake = FakeProvider({"ExtractionOut": extraction()})
    results = service.refresh_all(session, fake, TODAY)
    assert len(results) == 12 and all(r.mode == "ai" for r in results.values())
    again = service.refresh_all(session, fake, TODAY)
    assert all(r.cached for r in again.values()) and len(fake.calls) == 12


def test_app_in_ai_mode_with_fake_provider(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from practice_relay.api import app as web

    fake = FakeProvider({"BriefOut": riverbend_brief(), "ExtractionOut": extraction()})
    monkeypatch.setattr(web, "get_provider", lambda s: fake)
    settings.ai_extract_on_startup = False
    with TestClient(web.create_app(settings)) as c:
        assert c.get("/api/status").json()["ai_on"] is True
        v = c.get("/api/accounts/cust_003/insight").json()
        assert v["mode"] == "ai"
        assert "second location in October" in str(v["narrative"])
