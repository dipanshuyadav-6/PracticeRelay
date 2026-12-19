def test_ai_off_indicator(client):  # AC3.1
    assert "AI off" in client.get("/").text


def test_insight_fragment_rules_mode(client):
    r = client.get("/accounts/cust_003/insight")
    assert r.status_code == 200 and "rules" in r.text.lower()


def test_draft_fragment(client):
    r = client.get("/accounts/cust_009/draft")
    assert r.status_code == 200 and "Hi Chris" in r.text


def test_quick_note_flow(client):
    r = client.post(
        "/accounts/cust_012/notes/parse",
        data={"note": "Called Julia, booked implementation call for Thursday"},
    )
    assert r.status_code == 200 and "Julia Morris" in r.text and "Confirm" in r.text
    r = client.post(
        "/accounts/cust_012/notes/confirm",
        data={
            "contact_id": "contact_015",
            "type": "call",
            "occurred_at": "2026-09-01",
            "notes": "Called Julia, booked implementation call for Thursday",
            "close_signal_ids": "sig_003",
            "new_kind": "open_item",
            "new_side": "us",
            "new_tag": "",
            "new_description": "Implementation call",
            "new_date": "2026-09-03",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    brief = client.get("/api/accounts/cust_012/brief").json()
    statuses = {s["id"]: s["status"] for s in brief["signals"]}
    assert statuses["sig_003"] == "done"


def test_ask_page(client):
    r = client.get("/ask", params={"q": "Which prospects asked about Dentrix?"})
    assert r.status_code == 200 and "BrightSmile Dental" in r.text
