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


def test_local_console_assets():
    """The review console must work with the application's self-only CSP."""
    import re

    page = client.get("/").text
    css = client.get("/assets/style.css").text
    assets = set(re.findall(r'(?:href|src)="(/assets/[^"]+)"', page))
    assets.update("/assets/" + url for url in re.findall(r"url\((fonts/[^)]+)\)", css))
    assert {"/assets/verifier.svg", "/assets/meko.svg", "/assets/router.svg",
            "/assets/fonts/geist.woff2", "/assets/fonts/geist-mono.woff2"} <= assets
    for path in assets:
        response = client.get(path)
        assert response.status_code == 200
        assert response.content
    assert "prefers-reduced-motion" in css


def test_recorded_incidents_match_console_controls():
    from html.parser import HTMLParser

    class Controls(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids = []
            self.pages = []
            self.roles = []

        def handle_starttag(self, tag, attrs):
            values = dict(attrs)
            if "id" in values:
                self.ids.append(values["id"])
            if "data-page" in values:
                self.pages.append(values["data-page"])
            if "data-info" in values:
                self.roles.append(values["data-info"])

    controls = Controls()
    controls.feed(client.get("/").text)
    assert len(controls.ids) == len(set(controls.ids))
    assert set(controls.pages) <= set(controls.ids)
    assert controls.roles == ["0", "1", "2"]
    assert {"switch", "facts", "ranking", "reconstruct", "jumpToRecord"} <= set(controls.ids)
    records = client.get("/api/benchmarks").json()["recorded_handoffs"]
    assert [r["scenario"] for r in records["runs"]] == ["wrong_port", "service_stopped"]
    for row in records["runs"]:
        assert [c["reference"] for c in row["candidates"]] == ["REDIS-PORT-01", "REDIS-STOPPED-01"]
        assert sorted(c["decision"] for c in row["candidates"]) == ["rejected", "used"]
