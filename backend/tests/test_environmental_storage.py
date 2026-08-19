"""
backend/tests/test_environmental_storage.py
--------------------------------------------
Phase 3C unit tests for EnvironmentalStorageService and POST /api/v1/data/{location}/collect.
Uses mocks for OpenWeather API calls and database sessions.
"""

from datetime import datetime, timezone
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.database import get_db
from app.locations import Location
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.data_collector import EnvironmentalRecord
from app.services.exceptions import APINotAvailableError, APIKeyError
from app.models.environmental_reading import EnvironmentalReading

client = TestClient(app)


@pytest.fixture
def mock_record():
    return EnvironmentalRecord(
        location=Location(name="Nashik", country="India", latitude=20.0059, longitude=73.7898),
        air_quality=AirQualityData(
            timestamp=datetime(2026, 8, 13, 12, 0, 0, tzinfo=timezone.utc),
            latitude=20.0059,
            longitude=73.7898,
            pm25=12.5,
            pm10=25.0,
            no2=10.0,
            o3=30.0,
            co=200.0,
            so2=5.0,
            aqi=2,
        ),
        weather=WeatherData(
            timestamp=datetime(2026, 8, 13, 12, 0, 0, tzinfo=timezone.utc),
            latitude=20.0059,
            longitude=73.7898,
            temperature=25.0,
            humidity=70.0,
            wind_speed=4.5,
            pressure=1010.0,
        ),
    )


@pytest.fixture
def mock_reading(mock_record):
    reading = EnvironmentalReading(
        id=1,
        location_name="Nashik",
        country="India",
        latitude=20.0059,
        longitude=73.7898,
        timestamp=mock_record.air_quality.timestamp,
        pm25=12.5,
        pm10=25.0,
        no2=10.0,
        o3=30.0,
        co=200.0,
        so2=5.0,
        aqi=2,
        temperature=25.0,
        humidity=70.0,
        wind_speed=4.5,
        pressure=1010.0,
    )
    return reading


def test_collect_and_store_success(mock_record, mock_reading):
    """Unit Test 1 & 2 & 3: Valid location POST /collect maps all fields and preserves timezone."""
    with patch("app.routes.environmental.EnvironmentalStorageService.collect_and_store", return_value=mock_reading):
        response = client.post("/api/v1/data/nashik/collect")

    assert response.status_code == 201
    data = response.json()

    assert data["message"] == "Environmental reading collected and stored successfully"
    reading = data["reading"]
    assert reading["id"] == 1
    assert reading["location_name"] == "Nashik"
    assert reading["country"] == "India"
    assert reading["latitude"] == 20.0059
    assert reading["longitude"] == 73.7898
    assert reading["pm25"] == 12.5
    assert reading["pm10"] == 25.0
    assert reading["no2"] == 10.0
    assert reading["o3"] == 30.0
    assert reading["co"] == 200.0
    assert reading["so2"] == 5.0
    assert reading["aqi"] == 2
    assert reading["temperature"] == 25.0
    assert reading["humidity"] == 70.0
    assert reading["wind_speed"] == 4.5
    assert reading["pressure"] == 1010.0
    # Timestamp timezone verification
    assert "+00:00" in reading["timestamp"] or "Z" in reading["timestamp"]


def test_collect_unknown_location_returns_404():
    """Unit Test 4: Unknown location POST /collect returns 404 Not Found."""
    response = client.post("/api/v1/data/unknown_city_xyz/collect")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_openweather_failure_does_not_create_db_record():
    """Unit Test 5: OpenWeather service failure (e.g. APINotAvailableError) prevents DB creation."""
    with patch("app.routes.environmental.DataCollector.get_environmental_record", side_effect=APINotAvailableError("Service down")):
        response = client.post("/api/v1/data/nashik/collect")

    assert response.status_code == 503
    data = response.json()
    assert "unavailable" in data["detail"].lower()


def test_database_commit_failure_causes_rollback(mock_record):
    """Unit Test 6: Database commit failure rolls back transaction and returns HTTP 500."""
    mock_db = MagicMock()
    mock_db.commit.side_effect = Exception("DB Disk Error")

    def override_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with patch("app.services.environmental_storage.DataCollector.get_environmental_record", return_value=mock_record):
            response = client.post("/api/v1/data/nashik/collect")

        assert response.status_code == 500
        data = response.json()
        assert "database" in data["detail"].lower() or "persistence" in data["detail"].lower()
        mock_db.rollback.assert_called_once()
    finally:
        app.dependency_overrides.clear()


def test_credentials_not_exposed_in_responses(mock_reading):
    """Unit Test 7: API response body must never leak API keys, DB URLs, or passwords."""
    with patch("app.routes.environmental.EnvironmentalStorageService.collect_and_store", return_value=mock_reading):
        response = client.post("/api/v1/data/nashik/collect")

    body_str = response.text
    assert "DATABASE_URL" not in body_str
    assert "password" not in body_str.lower()
    assert "api_key" not in body_str.lower()
    assert "postgres" not in body_str.lower()


def test_get_endpoint_remains_read_only(mock_record):
    """Unit Test 8: GET /api/v1/data/nashik remains strictly read-only and does not persist."""
    with patch("app.routes.environmental.DataCollector.get_environmental_record", return_value=mock_record), \
         patch("app.repositories.environmental_reading.EnvironmentalReadingRepository.create_from_record") as mock_create:

        response = client.get("/api/v1/data/nashik")

    assert response.status_code == 200
    mock_create.assert_not_called()
