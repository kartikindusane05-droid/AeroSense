"""
backend/tests/test_database_connection.py  --  Phase 3A: Database Connection Tests

Four tests covering the database connection layer.
All tests use mocks -- no live PostgreSQL connection is required
for the default pytest run.

Tests marked @pytest.mark.integration require a real PostgreSQL server
and are excluded by default (see pytest.ini / pyproject.toml).
"""

import os
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.config import Settings

client = TestClient(app)


# ---------------------------------------------------------------------------
# Test 1: Database configuration loads correctly from environment
# ---------------------------------------------------------------------------

def test_database_config_loads():
    """
    Unit test: Settings.database_url reads DATABASE_URL from the environment
    and returns a non-empty string when it is properly configured.
    Uses a mock env so no real .env file or PostgreSQL is required.
    """
    fake_url = "postgresql+psycopg://postgres:testpass@localhost:5432/aerosense"

    with patch.dict(os.environ, {"DATABASE_URL": fake_url}):
        s = Settings()
        assert s.is_database_configured() is True
        url = s.database_url
        assert isinstance(url, str)
        assert len(url) > 0
        assert "postgresql" in url
        # Confirm the URL is the one we set (not hardcoded)
        assert url == fake_url


def test_database_config_missing_raises():
    """
    Unit test: Settings.database_url raises ValueError when DATABASE_URL is absent.
    """
    with patch.dict(os.environ, {}, clear=False):
        # Temporarily remove DATABASE_URL if present
        env_backup = os.environ.pop("DATABASE_URL", None)
        try:
            s = Settings()
            assert s.is_database_configured() is False
            with pytest.raises(ValueError, match="DATABASE_URL is not configured"):
                _ = s.database_url
        finally:
            if env_backup is not None:
                os.environ["DATABASE_URL"] = env_backup


def test_database_config_placeholder_rejected():
    """
    Unit test: Settings.database_url raises ValueError for the placeholder value.
    """
    placeholder = "postgresql+psycopg://postgres:your_postgresql_password@localhost:5432/aerosense"
    with patch.dict(os.environ, {"DATABASE_URL": placeholder}):
        s = Settings()
        assert s.is_database_configured() is False
        with pytest.raises(ValueError, match="DATABASE_URL is not configured"):
            _ = s.database_url


# ---------------------------------------------------------------------------
# Test 2: DATABASE_URL and password must not appear in API responses
# ---------------------------------------------------------------------------

def test_database_url_not_exposed_in_root_response():
    """
    Security test: The root endpoint must not leak DATABASE_URL or any
    part of the connection string in its response body.
    """
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    assert "DATABASE_URL" not in body
    assert "postgresql" not in body
    assert "psycopg" not in body
    # Verify no password fragment from the real .env leaks through
    assert "password" not in body.lower()


def test_database_url_not_exposed_in_health_response():
    """
    Security test: The /health endpoint must not leak DATABASE_URL or credentials.
    """
    response = client.get("/health")
    assert response.status_code == 200
    body = response.text
    assert "DATABASE_URL" not in body
    assert "postgresql" not in body
    assert "psycopg" not in body
    assert "password" not in body.lower()


# ---------------------------------------------------------------------------
# Test 3: Database health endpoint returns healthy when connection succeeds
# ---------------------------------------------------------------------------

def test_database_health_success():
    """
    Unit test (mocked): GET /api/v1/database/health returns HTTP 200 and
    {"status": "healthy", "database": "aerosense"} when the database is reachable.
    Does NOT require a real PostgreSQL connection.
    """
    with patch("app.routes.database.check_database_connection", return_value=True):
        response = client.get("/api/v1/database/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "aerosense"


# ---------------------------------------------------------------------------
# Test 4: Database failure is handled safely -- no credential leakage
# ---------------------------------------------------------------------------

def test_database_health_failure_safe():
    """
    Unit test (mocked): GET /api/v1/database/health returns HTTP 503 with a
    safe error message when the database is unreachable.
    Verifies that no password, DATABASE_URL, or connection string is exposed.
    """
    with patch("app.routes.database.check_database_connection", return_value=False):
        response = client.get("/api/v1/database/health")

    assert response.status_code == 503
    data = response.json()
    body_str = response.text

    assert data["status"] == "unhealthy"
    assert "error" in data

    # Security assertions: no sensitive information in response
    assert "DATABASE_URL" not in body_str
    assert "password" not in body_str.lower()
    assert "psycopg" not in body_str
    # Stacktrace indicators must not appear
    assert "Traceback" not in body_str
    assert "Exception" not in body_str


# ---------------------------------------------------------------------------
# Integration test (requires real PostgreSQL -- excluded by default)
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_database_health_real_connection():
    """
    Integration test: Requires a live PostgreSQL server with the aerosense database.
    Run with: pytest tests -m integration

    Verifies the full round-trip:
      1. DATABASE_URL is read from backend/.env
      2. SQLAlchemy engine connects to PostgreSQL
      3. SELECT 1 executes successfully
      4. /api/v1/database/health returns {"status": "healthy", "database": "aerosense"}
    """
    response = client.get("/api/v1/database/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "aerosense"
