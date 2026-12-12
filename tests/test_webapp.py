from fastapi.testclient import TestClient
from webapp import app

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert "OPSHIVE" in response.text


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
