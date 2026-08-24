"""Unit tests for FastAPI endpoints in api/index.py and app.py."""

import pytest
from fastapi.testclient import TestClient
from app import app, handler


@pytest.fixture
def client():
    return TestClient(app)


def test_app_and_handler_instances():
    assert app is not None
    assert handler is not None
    assert handler == app


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "NetSage AI"


def test_list_cases_endpoint(client):
    response = client.get("/api/cases")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 30
    assert len(data["cases"]) >= 30


def test_diagnose_endpoint(client):
    response = client.post("/api/diagnose/NET-001")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "ai_diagnosis" in data
    assert "checker_findings" in data


def test_submit_review_endpoint(client):
    payload = {
        "case_id": "NET-001",
        "decision": "ACCEPTED",
        "comment": "FastAPI integration test approval",
    }
    response = client.post("/api/review", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "RECORDED"


def test_metrics_endpoint(client):
    response = client.get("/api/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_reviewed" in data
    assert "agreement_rate" in data


def test_root_html_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "NetSage AI" in response.text
