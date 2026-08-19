"""
backend/tests/test_history_endpoints.py
----------------------------------------
Phase 3D unit tests for GET /api/v1/history/{location} and GET /api/v1/history/{location}/latest.
Uses mocks for repository and database sessions.
"""

from datetime import datetime, timezone, timedelta
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_reading import EnvironmentalReading

client = TestClient(app)


@pytest.fixture
def mock_readings():
    t1 = datetime(2026, 8, 10, 10, 0, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 8, 12, 12, 0, 0, tzinfo=timezone.utc)
    t3 = datetime(2026, 8, 13, 15, 0, 0, tzinfo=timezone.utc)

    r1 = EnvironmentalReading(
        id=1, location_name="Nashik", country="India", latitude=20.0059, longitude=73.7898,
        timestamp=t1, pm25=15.0, pm10=30.0, no2=12.0, o3=25.0, co=220.0, so2=6.0, aqi=2,
        temperature=26.0, humidity=68.0, wind_speed=3.5, pressure=1011.0,
    )
    r2 = EnvironmentalReading(
        id=2, location_name="Nashik", country="India", latitude=20.0059, longitude=73.7898,
        timestamp=t2, pm25=11.0, pm10=22.0, no2=9.0, o3=20.0, co=190.0, so2=5.0, aqi=1,
        temperature=24.0, humidity=75.0, wind_speed=4.0, pressure=1009.0,
    )
    r3 = EnvironmentalReading(
        id=3, location_name="Nashik", country="India", latitude=20.0059, longitude=73.7898,
        timestamp=t3, pm25=9.0, pm10=18.0, no2=8.0, o3=18.0, co=180.0, so2=4.0, aqi=1,
        temperature=23.0, humidity=80.0, wind_speed=5.0, pressure=1008.0,
    )
    return [r3, r2, r1]  # Newest first (r3, r2, r1)


def test_get_history_valid_location_recent(mock_readings):
    """Unit Test 1: Valid location returns recent stored readings ordered newest first."""
    with patch("app.routes.history.EnvironmentalReadingRepository.get_recent_readings", return_value=mock_readings) as mock_recent, \
         patch("app.services.data_collector.DataCollector.get_environmental_record") as mock_collector:

        response = client.get("/api/v1/history/nashik?limit=20")

    assert response.status_code == 200
    data = response.json()

    assert data["location"] == "Nashik"
    assert data["count"] == 3
    readings = data["readings"]
    assert len(readings) == 3
    assert readings[0]["id"] == 3  # Newest
    assert readings[2]["id"] == 1  # Oldest

    mock_recent.assert_called_once_with(location_name="Nashik", limit=20)
    # Confirm OpenWeather was NOT called
    mock_collector.assert_not_called()


def test_get_history_unknown_location_404():
    """Unit Test 2: Unknown location returns 404 Not Found."""
    response = client.get("/api/v1/history/unknown_city_xyz")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_history_empty_records():
    """Unit Test 3: Valid location with no stored records returns count=0 and empty readings list."""
    with patch("app.routes.history.EnvironmentalReadingRepository.get_recent_readings", return_value=[]):
        response = client.get("/api/v1/history/pune")

    assert response.status_code == 200
    data = response.json()
    assert data["location"] == "Pune"
    assert data["count"] == 0
    assert data["readings"] == []


def test_get_history_limit_parameter_validation(mock_readings):
    """Unit Test 4, 5, 6: Limit parameter validation (ge=1, le=100, default 20)."""
    # Test valid custom limit
    with patch("app.routes.history.EnvironmentalReadingRepository.get_recent_readings", return_value=mock_readings) as mock_recent:
        res = client.get("/api/v1/history/nashik?limit=10")
        assert res.status_code == 200
        mock_recent.assert_called_with(location_name="Nashik", limit=10)

    # Test limit < 1 (FastAPI validation error 422)
    res_min = client.get("/api/v1/history/nashik?limit=0")
    assert res_min.status_code == 422

    # Test limit > 100 (FastAPI validation error 422)
    res_max = client.get("/api/v1/history/nashik?limit=101")
    assert res_max.status_code == 422


def test_get_latest_reading_success(mock_readings):
    """Unit Test 7: GET /history/{location}/latest returns newest record."""
    latest_record = mock_readings[0]  # r3
    with patch("app.routes.history.EnvironmentalReadingRepository.get_latest_reading", return_value=latest_record):
        response = client.get("/api/v1/history/nashik/latest")

    assert response.status_code == 200
    data = response.json()
    assert data["location"] == "Nashik"
    assert data["reading"]["id"] == 3
    assert data["reading"]["pm25"] == 9.0


def test_get_latest_reading_not_found():
    """Unit Test 8: GET /history/{location}/latest returns 404 when no record exists."""
    with patch("app.routes.history.EnvironmentalReadingRepository.get_latest_reading", return_value=None):
        response = client.get("/api/v1/history/pune/latest")

    assert response.status_code == 404
    assert "no stored historical" in response.json()["detail"].lower()


def test_get_history_time_range_query(mock_readings):
    """Unit Test 9 & 10 & 11: Time range query returns records ordered timestamp ASC."""
    asc_readings = list(reversed(mock_readings))  # r1, r2, r3 (ASC)
    start_iso = "2026-08-01T00:00:00Z"
    end_iso = "2026-08-13T23:59:59Z"

    with patch("app.routes.history.EnvironmentalReadingRepository.get_readings_in_range", return_value=asc_readings) as mock_range:
        response = client.get(f"/api/v1/history/nashik?start={start_iso}&end={end_iso}")

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 3
    assert data["readings"][0]["id"] == 1  # Oldest first for range queries
    assert data["readings"][2]["id"] == 3  # Newest last

    assert mock_range.called


def test_get_history_naive_datetime_rejected():
    """Unit Test 12: Naive datetimes (without timezone info) are rejected with HTTP 400."""
    response = client.get("/api/v1/history/nashik?start=2026-08-01T00:00:00")
    assert response.status_code == 400
    assert "timezone" in response.json()["detail"].lower()


def test_get_history_start_after_end_rejected():
    """Unit Test 13: start > end returns HTTP 400 Bad Request."""
    start_iso = "2026-08-15T00:00:00Z"
    end_iso = "2026-08-10T00:00:00Z"
    response = client.get(f"/api/v1/history/nashik?start={start_iso}&end={end_iso}")
    assert response.status_code == 400
    assert "cannot be later than" in response.json()["detail"].lower()


def test_credentials_never_exposed_in_history():
    """Unit Test 15: Response bodies must never contain passwords, database URLs, or API keys."""
    with patch("app.routes.history.EnvironmentalReadingRepository.get_recent_readings", return_value=[]):
        response = client.get("/api/v1/history/nashik")

    body_str = response.text
    assert "DATABASE_URL" not in body_str
    assert "password" not in body_str.lower()
    assert "api_key" not in body_str.lower()
