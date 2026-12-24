"""PRD 1: relationship tracker."""

from datetime import date

import pytest

from practice_relay.data.models import Account, Contact, Interaction
from practice_relay.data.seed import seed_all
from practice_relay.services import records
from tests.conftest import TODAY


def by_name(rows):
    return {r.account.name: r for r in rows}


def test_seed_loads_all_records(session):
    assert session.query(Account).count() == 12
    assert session.query(Contact).count() == 15
    assert session.query(Interaction).count() == 56


def test_seed_is_idempotent(session, settings):
    report = seed_all(session, settings.data_dir)
    assert report.inserted == 0
    assert session.query(Interaction).count() == 56


def test_seed_rejects_unknown_reference(session, tmp_path, settings):
    for name in ("customers.csv", "contacts.csv"):
        (tmp_path / name).write_text((settings.data_dir / name).read_text())
    (tmp_path / "interactions.csv").write_text(
        "id,customer_id,contact_id,type,occurred_at,notes\n"
        "int_900,cust_999,contact_001,email,2026-08-01,x\n"
        "int_901,cust_002,contact_001,email,2026-08-01,contact belongs to another account\n"
    )
    report = seed_all(session, tmp_path)
    assert sorted(report.rejected) == ["int_900", "int_901"]
    assert session.get(Interaction, "int_900") is None


def test_last_contact_ignores_notes(session):
    row = records.get_account_summary(session, "cust_003", TODAY)
    assert row.last_contact.occurred_at == date(2026, 7, 22)
    assert row.days_since == 41


def test_never_contacted(session):
    session.add(
        Account(id="cust_100", name="Fresh Lead", status="prospect", created_at=date(2026, 8, 30))
    )
    session.commit()
    row = records.get_account_summary(session, "cust_100", TODAY)
    assert row.last_contact is None and row.days_since is None
    assert records.list_accounts(session, TODAY)[0].account.id == "cust_100"


def test_default_sort_longest_silence_first(session):
    names = [r.account.name for r in records.list_accounts(session, TODAY)]
    assert names[0] == "Willow Creek Dental"
    assert names[-1] == "Central Avenue Dentistry"


def test_filter_prospects(session):
    rows = records.list_accounts(session, TODAY, status="prospect")
    assert len(rows) == 7


def test_search_by_contact_name(session):
    rows = records.list_accounts(session, TODAY, q="laura")
    assert [r.account.name for r in rows] == ["Evergreen Dental Partners"]


def test_sort_by_name(session):
    names = [r.account.name for r in records.list_accounts(session, TODAY, sort="name")]
    assert names == sorted(names)


def test_evergreen_contacts(session):
    detail = records.get_account_detail(session, "cust_011")
    assert {(c.name, c.role) for c in detail.contacts} == {
        ("Brian Chen", "Owner"),
        ("Laura Stone", "Operations Manager"),
    }
    dates = [i.occurred_at for i in detail.interactions]
    assert dates == sorted(dates, reverse=True)


def test_log_interaction_updates_last_contact(session):
    records.log_interaction(
        session,
        "cust_009",
        contact_id="contact_010",
        type="call",
        occurred_at=TODAY,
        notes="Confirmed onboarding plan.",
        today=TODAY,
    )
    row = records.get_account_summary(session, "cust_009", TODAY)
    assert row.days_since == 0
    detail = records.get_account_detail(session, "cust_009")
    assert detail.interactions[0].notes == "Confirmed onboarding plan."
    assert detail.interactions[0].id == "int_057"


@pytest.mark.parametrize(
    "kwargs, msg",
    [
        ({"contact_id": "contact_001"}, "contact"),
        ({"occurred_at": date(2026, 9, 2)}, "future"),
        ({"type": "fax"}, "type"),
    ],
)
def test_log_interaction_validation(session, kwargs, msg):
    args = {"contact_id": "contact_010", "type": "call", "occurred_at": TODAY, "notes": "x"}
    args.update(kwargs)
    with pytest.raises(records.ValidationError, match=msg):
        records.log_interaction(session, "cust_009", today=TODAY, **args)


def test_log_interaction_via_api(client):
    r = client.post(
        "/api/accounts/cust_009/interactions",
        json={
            "contact_id": "contact_010",
            "type": "call",
            "occurred_at": "2026-09-01",
            "notes": "Logged from the API",
        },
    )
    assert r.status_code == 201
    detail = client.get("/api/accounts/cust_009").json()
    assert detail["interactions"][0]["notes"] == "Logged from the API"
    assert detail["days_since"] == 0


def test_log_interaction_rejects_future_date(client):
    r = client.post(
        "/api/accounts/cust_009/interactions",
        json={
            "contact_id": "contact_010",
            "type": "call",
            "occurred_at": "2026-09-02",
            "notes": "x",
        },
    )
    assert r.status_code == 422


def test_api_accounts(client):
    data = client.get("/api/accounts", params={"status": "prospect"}).json()
    assert len(data) == 7
    assert {"id", "name", "status", "days_since"} <= set(data[0])
