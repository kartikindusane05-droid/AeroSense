import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from datetime import datetime, timezone

from app.main import app
from app.services.geocoding import GeocodingData
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.data_collector import EnvironmentalRecord
from app.locations import Location

client = TestClient(app)


@pytest.fixture
def mock_dependencies():
    with patch("app.routes.live_dashboard.GeocodingService") as mock_geo_cls, \
         patch("app.routes.live_dashboard.DataCollector") as mock_col_cls:

        mock_geo = MagicMock()
        mock_geo_cls.return_value = mock_geo

        mock_col = MagicMock()
        mock_col_cls.return_value = mock_col

        yield mock_geo, mock_col


def test_live_dashboard_success(mock_dependencies):
    mock_geo, mock_col = mock_dependencies

    # Setup Geocoding mock
    mock_geo.get_coordinates.return_value = GeocodingData(
        name="MockCity",
        country="MC",
        latitude=10.0,
        longitude=20.0
    )

    # Setup DataCollector mock
    ts = datetime(2026, 8, 14, 12, 0, tzinfo=timezone.utc)
    mock_col.get_environmental_record.return_value = EnvironmentalRecord(
        location=Location(name="MockCity", country="MC", latitude=10.0, longitude=20.0),
        air_quality=AirQualityData(
            timestamp=ts, latitude=10.0, longitude=20.0,
            pm25=12.5, pm10=25.0, no2=1.0, o3=2.0, co=3.0, so2=4.0, aqi=1
        ),
        weather=WeatherData(
            timestamp=ts, latitude=10.0, longitude=20.0,
            temperature=22.5, humidity=45.0, wind_speed=3.5, pressure=1013.0
        )
    )

    response = client.get("/api/v1/dashboard/live?q=MockCity")
    assert response.status_code == 200

    data = response.json()
    assert data["location"] == "MockCity"
    assert data["has_data"] is True
    assert data["historical_stats"] is None

    # Verify latest_reading maps correctly
    lr = data["latest_reading"]
    assert lr["pm25"] == 12.5
    assert lr["temperature"] == 22.5
    assert lr["aqi"] == 1

    # Verify AQI insight mapped correctly
    assert data["aqi_insight"]["category"] == "Good"


def test_live_dashboard_city_not_found(mock_dependencies):
    mock_geo, mock_col = mock_dependencies
    mock_geo.get_coordinates.return_value = None

    response = client.get("/api/v1/dashboard/live?q=UnknownCity123")
    assert response.status_code == 404
    assert "not be found" in response.json()["detail"].lower()


def test_live_dashboard_geocoding_failure_returns_502(mock_dependencies):
    mock_geo, mock_col = mock_dependencies
    mock_geo.get_coordinates.side_effect = Exception("API Timeout")

    response = client.get("/api/v1/dashboard/live?q=TimeoutCity")
    assert response.status_code == 502
    assert "failed to geocode" in response.json()["detail"].lower()


def test_live_dashboard_data_collection_failure_returns_502(mock_dependencies):
    mock_geo, mock_col = mock_dependencies

    mock_geo.get_coordinates.return_value = GeocodingData(
        name="MockCity", country="MC", latitude=10.0, longitude=20.0
    )
    mock_col.get_environmental_record.side_effect = Exception("Weather Service Down")

    response = client.get("/api/v1/dashboard/live?q=MockCity")
    assert response.status_code == 502
    assert "failed to fetch live" in response.json()["detail"].lower()
