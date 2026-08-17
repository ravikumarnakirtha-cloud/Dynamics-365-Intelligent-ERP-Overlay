"""Tests for Week 7 Forecast API."""
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_kpis_returns_200():
    r = client.get("/api/v1/kpis")
    assert r.status_code == 200
    data = r.json()
    assert "total_products" in data


def test_alerts_returns_200():
    r = client.get("/api/v1/inventory/alerts")
    assert r.status_code == 200
    assert "alerts" in r.json()


def test_forecast_unknown_product():
    r = client.get("/api/v1/forecast/NOT-EXIST-9999")
    # Either 404 (no forecast data) or valid response
    assert r.status_code in (200, 404)
