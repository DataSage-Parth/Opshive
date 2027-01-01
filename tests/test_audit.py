import json
from fastapi.testclient import TestClient
from benchmarks.audit import render, SOURCE, OUTPUT
from webapp import app


def test_report_is_generated_from_recorded_decisions():
    report = json.loads(SOURCE.read_text(encoding="utf-8"))
    text = render(report)
    assert text == OUTPUT.read_text(encoding="utf-8")
    assert text.count("## ") == len(report["results"]) >= 10
    assert "0.99 | 0.5 | rejected" in text
    assert "0.6 | 0.5 | used" in text


def test_download_matches_repository_report():
    client = TestClient(app)
    response = client.get("/api/audit")
    assert "attachment" in response.headers["content-disposition"]
    assert response.text == OUTPUT.read_text(encoding="utf-8")
    assert 'id="auditCase"' in client.get("/").text


def test_download_separates_recorded_handoffs_and_fixture_counts():
    text = TestClient(app).get("/api/audit").text
    observations, fixtures = text.split("**Synthetic development set**")
    assert "| REDIS-PORT-01 | 93.50% | 0.6667 | rejected |" in observations
    assert "| REDIS-STOPPED-01 | 93.13% | 0.5000 | used |" in observations
    assert "12 decisions" in fixtures and "93.50%" not in fixtures
