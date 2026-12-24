def test_status_reports_ai_off(client):  # AC3.1
    s = client.get("/api/status").json()
    assert s["ai_on"] is False


def test_insight_rules_mode(client):
    r = client.get("/api/accounts/cust_003/insight")
    assert r.status_code == 200 and r.json()["mode"] == "rules"


def test_draft(client):
    r = client.post("/api/accounts/cust_009/draft")
    assert r.status_code == 200 and "Hi Chris" in r.json()["body"]


def test_quick_note_flow(client):
    note = "Called Julia, booked implementation call for Thursday"
    r = client.post("/api/accounts/cust_012/notes/parse", json={"note": note})
    assert r.status_code == 200
    parsed = r.json()
    assert parsed["contact_id"] == "contact_015" and parsed["notes"] == note

    r = client.post(
        "/api/accounts/cust_012/notes/confirm",
        json={
            "contact_id": "contact_015",
            "type": "call",
            "occurred_at": "2026-09-01",
            "notes": note,
            "close_signal_ids": ["sig_003"],
            "new_signals": [
                {
                    "kind": "open_item",
                    "side": "us",
                    "description": "Implementation call",
                    "date": "2026-09-03",
                }
            ],
        },
    )
    assert r.status_code == 201
    brief = client.get("/api/accounts/cust_012/brief").json()
    statuses = {s["id"]: s["status"] for s in brief["signals"]}
    assert statuses["sig_003"] == "done"
    assert any(s["description"] == "Implementation call" for s in brief["signals"])


def test_ask(client):
    r = client.get("/api/ask", params={"q": "Which prospects asked about Dentrix?"})
    assert r.status_code == 200
    assert "BrightSmile Dental" in [m["name"] for m in r.json()["matches"]]
