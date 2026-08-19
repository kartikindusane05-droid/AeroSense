import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "AeroSense backend is running"}


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "AeroSense Backend"
    assert "timestamp" in data
    assert "api_key_configured" in data
    assert data["monitored_locations_count"] == 5


def test_docs_endpoint():
    response = client.get("/docs")
    assert response.status_code == 200
