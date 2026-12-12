from fastapi.testclient import TestClient
from webapp import app

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert "opshive" in response.text.lower()
    assert 'id="incidentForm"' in response.text
    assert 'id="replayLaunch"' in response.text


def test_assets():
    assert client.get("/assets/app.js").status_code == 200


def test_status():
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json()["token"]


def test_reject_missing_token():
    assert client.post("/api/challenges/0").status_code == 403
    assert client.get("/api/memories").status_code == 403


def test_reject_unknown_challenge():
    token = client.get("/api/status").json()["token"]
    assert client.post("/api/challenges/999", headers={"X-OpsHive-Token": token}).status_code == 404


def test_reject_external_host():
    assert client.get("/", headers={"Host": "example.org"}).status_code == 403


def test_benchmarks():
    assert client.get("/api/benchmarks").status_code == 200


def test_invalid_mode():
    assert client.post("/api/incidents", json={"incident": "test", "mode": "invalid"}).status_code == 422


def test_replay_requires_token():
    assert client.post("/api/replay/wrong_port").status_code == 403


def test_replay_rejects_unknown_scenario():
    token = client.get("/api/status").json()["token"]
    assert client.post("/api/replay/unknown", headers={"X-OpsHive-Token": token}).status_code == 422


def test_replay_without_credentials(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    token = client.get("/api/status").json()["token"]
    assert client.post("/api/replay/wrong_port", headers={"X-OpsHive-Token": token}).status_code == 503


def test_replay_calls_laboratory(monkeypatch):
    import laboratory.replay
    import webapp
    async def fake_replay(scenario):
        return {"scenario": scenario, "recovery_verified": True}
    monkeypatch.setattr(laboratory.replay, "replay_incident", fake_replay)
    monkeypatch.setattr(webapp, "status", lambda: {"live_ready": True})
    response = client.post("/api/replay/wrong_port", headers={"X-OpsHive-Token": webapp.session_token})
    assert response.status_code == 200
    assert response.json()["scenario"] == "wrong_port"


def test_cross_origin_status_denied():
    assert client.get("/api/status", headers={"Origin": "https://example.org"}).status_code == 403


def test_cross_site_status_denied():
    assert client.get("/api/status", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403


def test_same_origin_status_allowed():
    assert client.get("/api/status", headers={"Origin": "http://testserver"}).status_code == 200


def test_security_headers():
    response = client.get("/")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"
    assert "script-src 'self'" in response.headers["Content-Security-Policy"]


def test_wrong_token_denied():
    assert client.post("/api/replay/wrong_port", headers={"X-OpsHive-Token": "wrong"}).status_code == 403
