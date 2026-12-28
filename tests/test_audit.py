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
