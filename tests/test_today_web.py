def test_today_is_home(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Needs action" in r.text and "Parkview Dental Studio" in r.text
    assert r.text.index("Parkview Dental Studio") < r.text.index("Lakeside Dental Care")


def test_snooze_from_today_page(client):
    r = client.post(
        "/accounts/cust_007/actions", data={"action": "snooze", "days": "7"}, follow_redirects=True
    )
    assert r.status_code == 200
    data = client.get("/api/today").json()
    assert "cust_007" not in [a["id"] for a in data["needs_action"]]
    assert "cust_007" in [a["id"] for a in data["handled"]]


def test_account_page_shows_brief(client):
    r = client.get("/accounts/cust_003")
    assert "Next action" in r.text and "Engaged" in r.text


def test_api_brief(client):
    b = client.get("/api/accounts/cust_011/brief").json()
    assert b["urgency"] == "hold" and b["next_action"]["kind"] == "hold"


def test_add_and_reject_signal(client):
    r = client.post(
        "/accounts/cust_008/signals",
        data={
            "kind": "open_item",
            "side": "us",
            "description": "Send Spanish FAQ",
            "due_date": "2026-09-02",
            "source_ids": "int_035",
        },
        follow_redirects=True,
    )
    assert "Send Spanish FAQ" in r.text
    assert client.get("/api/accounts/cust_008/brief").json()["urgency"] == "soon"


def test_log_interaction_with_open_item(client):
    client.post(
        "/accounts/cust_008/interactions",
        data={
            "contact_id": "contact_009",
            "type": "call",
            "occurred_at": "2026-09-01",
            "notes": "Natalie wants a Spanish voicemail script.",
            "open_item": "Send Spanish voicemail script",
            "open_item_due": "2026-09-01",
        },
    )
    b = client.get("/api/accounts/cust_008/brief").json()
    assert b["urgency"] == "soon"
    assert any("voicemail" in r["text"] for r in b["reasons"])
