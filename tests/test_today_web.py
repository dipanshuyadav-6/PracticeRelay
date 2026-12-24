import pytest


@pytest.mark.parametrize(
    "path", ["/", "/accounts", "/accounts/cust_003", "/followups", "/activity", "/ask"]
)
def test_spa_shell_served_on_every_client_route(client, path):
    r = client.get(path)
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "/static/js/app.js" in r.text


def test_static_assets_served(client):
    assert client.get("/static/js/app.js").status_code == 200
    assert client.get("/static/styles/tokens.css").status_code == 200


def test_today_ranking(client):
    ids = [a["id"] for a in client.get("/api/today").json()["needs_action"]]
    names = {a["id"]: a["name"] for a in client.get("/api/today").json()["needs_action"]}
    order = [names[i] for i in ids]
    assert order.index("Parkview Dental Studio") < order.index("Lakeside Dental Care")


def test_snooze_from_today(client):
    r = client.post("/api/accounts/cust_007/actions", json={"action": "snooze", "days": 7})
    assert r.status_code == 201
    data = client.get("/api/today").json()
    assert "cust_007" not in [a["id"] for a in data["needs_action"]]
    assert "cust_007" in [a["id"] for a in data["handled"]]


def test_snooze_undo(client):
    client.post("/api/accounts/cust_007/actions", json={"action": "snooze", "days": 7})
    assert client.post("/api/accounts/cust_007/actions", json={"action": "undo"}).status_code == 201
    data = client.get("/api/today").json()
    assert "cust_007" not in [a["id"] for a in data["handled"]]


def test_unknown_account_404(client):
    assert client.get("/api/accounts/nope").status_code == 404


def test_api_brief(client):
    b = client.get("/api/accounts/cust_011/brief").json()
    assert b["urgency"] == "hold" and b["next_action"]["kind"] == "hold"


def test_add_and_reject_signal(client):
    r = client.post(
        "/api/accounts/cust_008/signals",
        json={
            "kind": "open_item",
            "side": "us",
            "description": "Send Spanish FAQ",
            "due_date": "2026-09-02",
            "source_ids": ["int_035"],
        },
    )
    assert r.status_code == 201
    sid = r.json()["id"]
    assert client.get("/api/accounts/cust_008/brief").json()["urgency"] == "soon"
    r = client.post(f"/api/signals/{sid}/status", params={"status": "rejected"})
    assert r.json()["status"] == "rejected"
    assert client.get("/api/accounts/cust_008/brief").json()["urgency"] == "good"


def test_log_interaction_then_open_item(client):
    r = client.post(
        "/api/accounts/cust_008/interactions",
        json={
            "contact_id": "contact_009",
            "type": "call",
            "occurred_at": "2026-09-01",
            "notes": "Natalie wants a Spanish voicemail script.",
        },
    )
    assert r.status_code == 201
    client.post(
        "/api/accounts/cust_008/signals",
        json={
            "kind": "open_item",
            "side": "us",
            "description": "Send Spanish voicemail script",
            "due_date": "2026-09-01",
            "source_ids": [r.json()["id"]],
        },
    )
    b = client.get("/api/accounts/cust_008/brief").json()
    assert b["urgency"] == "soon"
    assert any("voicemail" in x["text"] for x in b["reasons"])


def test_followups_are_open_items_and_can_be_completed(client):
    items = client.get("/api/followups").json()
    assert items and all(i["account_name"] for i in items)
    r = client.post(
        "/api/accounts/cust_008/signals",
        json={
            "kind": "open_item",
            "side": "us",
            "description": "Call back",
            "due_date": "2026-09-05",
        },
    )  # no source_ids: defaults to the latest interaction
    assert r.status_code == 201
    sid = r.json()["id"]
    assert sid in [i["id"] for i in client.get("/api/followups").json()]
    client.post(f"/api/signals/{sid}/status", params={"status": "done"})
    done = {i["id"]: i["status"] for i in client.get("/api/followups").json()}
    assert done[sid] == "done"
    client.post(f"/api/signals/{sid}/status", params={"status": "rejected"})
    assert sid not in [i["id"] for i in client.get("/api/followups").json()]


def test_interaction_timeline_ranges(client):
    seven = client.get("/api/interactions/timeline", params={"range": "7"}).json()
    assert seven["granularity"] == "day" and len(seven["points"]) == 7
    assert seven["points"][-1]["date"] == "2026-09-01"
    assert sum(p["count"] for p in seven["points"]) == 6  # 26-31 Aug

    thirty = client.get("/api/interactions/timeline", params={"range": "30"}).json()
    assert len(thirty["points"]) == 30
    assert sum(p["count"] for p in thirty["points"]) > sum(p["count"] for p in seven["points"])

    every = client.get("/api/interactions/timeline", params={"range": "all"}).json()
    assert every["granularity"] == "month"
    assert [p["date"] for p in every["points"]][0] == "2026-03-01"
    assert sum(p["count"] for p in every["points"]) == 56  # every sample interaction

    assert client.get("/api/interactions/timeline", params={"range": "9"}).status_code == 422
