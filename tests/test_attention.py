"""PRD 2: attention engine, stage, health, next action, owner actions."""

from datetime import date, timedelta

import pytest

from practice_relay.config import AttentionWeights
from practice_relay.services import actions, records, signals
from practice_relay.services.attention import assess_account, build_today
from tests.conftest import TODAY

W = AttentionWeights()

# BRD 2 §12, the golden regression set.
GOLDEN = {
    "Parkview Dental Studio": "urgent",
    "Central Avenue Dentistry": "urgent",
    "Northstar Dental Group": "soon",
    "Riverbend Orthodontics": "soon",
    "Lakeside Dental Care": "soon",
    "Sunrise Pediatric Dentistry": "watch",
    "Willow Creek Dental": "watch",
    "Greenfield Pediatrics": "watch",
    "BrightSmile Dental": "watch",
    "Evergreen Dental Partners": "hold",
    "Oak & Pine Family Dental": "good",
    "Maple Grove Orthodontics": "good",
}


def assess(session, account_id, today=TODAY):
    return assess_account(records.get_account(session, account_id), today, W)


def codes(result):
    return {r.code for r in result.reasons}


def test_golden_today_list(session):
    view = build_today(session, TODAY, W)
    got = {a.account.name: a.urgency for a in view.needs_action}
    got |= {a.account.name: "hold" for a in view.on_hold}
    got |= {a.account.name: "good" for a in view.all_good}
    assert got == GOLDEN
    assert [a.account.name for a in view.needs_action[:2]] == [
        "Parkview Dental Studio",
        "Central Avenue Dentistry",
    ]


def test_every_reason_cites_a_source(session):
    for a in build_today(session, TODAY, W).needs_action:
        assert a.reasons
        assert all(r.source_ids for r in a.reasons), a.account.name


def test_deterministic(session):
    first = [(a.account.id, a.score) for a in build_today(session, TODAY, W).needs_action]
    second = [(a.account.id, a.score) for a in build_today(session, TODAY, W).needs_action]
    assert first == second


def test_overdue_promise_us(session):
    r = assess(session, "cust_009")
    assert "overdue_us" in codes(r) and "deadline" in codes(r)
    # due 25 Aug, 7 days overdue: 50 + min(35, 30) + 20 deadline
    assert r.score == 100
    assert r.next_action.kind == "promise"
    assert r.next_action.contact.name == "Chris Evans"
    assert r.next_action.channel == "email"


def test_due_soon_promise_us(session):
    r = assess(session, "cust_012")
    assert codes(r) == {"due_soon_us", "deadline"}
    assert r.score == 55
    assert r.next_action.contact.name == "Julia Morris"


def test_unanswered_offer_and_waiting_on_them(session):
    r = assess(session, "cust_001")
    assert codes(r) == {"unanswered_offer", "waiting_on_them"}
    assert r.score == 30
    assert r.next_action.kind == "offer"
    assert "proposal" in r.next_action.text and "Sarah" in r.next_action.text


def test_prospect_quiet_uses_deadline_as_hook(session):
    r = assess(session, "cust_003")
    assert codes(r) == {"prospect_quiet", "deadline"}
    assert r.score == 15 + 2 + 20
    assert r.next_action.kind == "quiet"
    assert "October" in r.next_action.text and "Jason" in r.next_action.text


def test_quiet_bonus_is_capped(session):
    r = assess(session, "cust_007", today=TODAY + timedelta(days=365))
    quiet = next(x for x in r.reasons if x.code == "prospect_quiet")
    assert quiet.points == W.prospect_quiet + W.prospect_quiet_cap


def test_customer_check_in(session):
    r = assess(session, "cust_010")
    assert codes(r) == {"customer_check_in"} and r.health == "check-in due"
    assert r.next_action.text == "Check in with Amanda."


def test_resolved_tag_suppresses_check_in(session):
    r = assess(session, "cust_004")
    assert r.score == 0 and r.urgency == "good" and r.health == "healthy"
    assert "no follow-up required" in r.all_good_reason


def test_expansion_and_product_request(session):
    assert assess(session, "cust_006").next_action.kind == "expansion"
    g = assess(session, "cust_002")
    assert g.next_action.kind == "product_request" and "Emily" in g.next_action.text


def test_waiting_on_them_next_action(session):
    r = assess(session, "cust_005")
    assert r.score == 5 and r.next_action.kind == "waiting"
    assert "Rachel" in r.next_action.text


def test_hold_excludes_and_wins(session):
    r = assess(session, "cust_011")
    assert r.urgency == "hold"
    assert r.next_action.kind == "hold" and "30 Sep" in r.next_action.text


def test_hold_expires(session):
    r = assess(session, "cust_011", today=date(2026, 10, 1))
    assert r.urgency != "hold" and r.score > 0  # AC2.3


def test_risk_tag_makes_customer_at_risk(session):
    signals.add_signal(
        session,
        "cust_008",
        kind="tag",
        tag="risk",
        description="Complained about missed calls",
        source_ids=["int_035"],
    )
    assert assess(session, "cust_008").health == "at risk"


@pytest.mark.parametrize(
    "account_id, stage",
    [
        ("cust_009", "Proposal out"),
        ("cust_003", "Engaged"),
        ("cust_005", "Demo done"),
        ("cust_010", "Dormant"),
        ("cust_006", "Active"),
    ],
)
def test_stage(session, account_id, stage):
    assert assess(session, account_id).stage == stage


def test_mark_done(session):  # AC2.1
    actions.record(session, "cust_009", "done", TODAY)
    view = build_today(session, TODAY, W)
    assert "cust_009" not in {a.account.id for a in view.needs_action}
    assert "cust_009" in {a.account.id for a in view.handled}


def test_done_item_returns_after_new_interaction(session):
    actions.record(session, "cust_009", "done", TODAY)
    records.log_interaction(
        session,
        "cust_009",
        contact_id="contact_010",
        type="email",
        occurred_at=TODAY,
        notes="Chris asked another question.",
        today=TODAY,
    )
    assert "cust_009" in {a.account.id for a in build_today(session, TODAY, W).needs_action}


def test_snooze_returns_on_date(session):  # AC2.2
    actions.record(session, "cust_007", "snooze", TODAY, days=7)
    assert "cust_007" not in {a.account.id for a in build_today(session, TODAY, W).needs_action}
    later = build_today(session, date(2026, 9, 8), W)
    assert "cust_007" in {a.account.id for a in later.needs_action}


def test_rejected_signal_stops_scoring(session):
    signals.set_status(session, "sig_009", "rejected")
    assert assess(session, "cust_006").score == 0


def test_open_item_default_due_is_three_business_days(session):
    s = signals.add_signal(
        session,
        "cust_008",
        kind="open_item",
        side="us",
        description="Send Spanish FAQ",
        source_ids=["int_035"],
        raised_on=date(2026, 8, 28),
    )  # Friday
    assert s.due_date == date(2026, 9, 2)


def test_signal_sources_must_belong_to_account(session):
    with pytest.raises(records.ValidationError):
        signals.add_signal(
            session, "cust_008", kind="tag", tag="risk", description="x", source_ids=["int_001"]
        )


def test_brief_fields_link_to_sources(session):  # AC2.4
    from practice_relay.services.brief import build_brief

    b = build_brief(records.get_account(session, "cust_001"), TODAY, W)
    assert b.stage == "Proposal out"
    assert b.last_ask.id == "int_003"
    assert b.primary_contact.name == "Sarah Mitchell"
    assert b.attention.next_action.source_ids
