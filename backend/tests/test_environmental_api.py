from datetime import datetime, timezone
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.exceptions import APINotAvailableError, APITimeoutError, APIKeyError, InvalidAPIResponseError

client = TestClient(app)


@pytest.fixture
def mock_aq_data():
    return AirQualityData(
        timestamp=datetime(2026, 8, 12, 12, 0, 0, tzinfo=timezone.utc),
        latitude=20.0059,
        longitude=73.7898,
        pm25=12.5,
        pm10=25.0,
        no2=10.0,
        o3=30.0,
        co=200.0,
        so2=5.0,
        aqi=2,
    )


@pytest.fixture
def mock_weather_data():
    return WeatherData(
        timestamp=datetime(2026, 8, 12, 12, 0, 0, tzinfo=timezone.utc),
        latitude=20.0059,
        longitude=73.7898,
        temperature=25.0,
        humidity=70.0,
        wind_speed=4.5,
        pressure=1010.0,
    )


def test_get_locations():
    response = client.get("/api/v1/locations")
    assert response.status_code == 200
    locations = response.json()
    assert isinstance(locations, list)
    assert len(locations) == 5

    names = [loc["name"] for loc in locations]
    assert "Nashik" in names
    assert "Mumbai" in names
    assert "Pune" in names
    assert "Delhi" in names
    assert "Bengaluru" in names


def test_get_environmental_data_nashik(mock_aq_data, mock_weather_data):
    with patch("app.services.data_collector.AirQualityService.get_air_quality", return_value=mock_aq_data), \
         patch("app.services.data_collector.WeatherService.get_weather", return_value=mock_weather_data):
        
        response = client.get("/api/v1/data/nashik")
        assert response.status_code == 200
        data = response.json()

        assert "location" in data
        assert data["location"]["name"] == "Nashik"
        assert data["location"]["country"] == "India"
        assert data["location"]["latitude"] == 20.0059
        assert data["location"]["longitude"] == 73.7898

        assert "air_quality" in data
        assert data["air_quality"]["pm25"] == 12.5
        assert data["air_quality"]["pm10"] == 25.0
        assert data["air_quality"]["aqi"] == 2

        assert "weather" in data
        assert data["weather"]["temperature"] == 25.0
        assert data["weather"]["humidity"] == 70.0
        assert data["weather"]["wind_speed"] == 4.5
        assert data["weather"]["pressure"] == 1010.0


def test_get_environmental_data_mumbai(mock_aq_data, mock_weather_data):
    mumbai_aq = mock_aq_data.model_copy(update={"latitude": 19.0760, "longitude": 72.8777})
    mumbai_w = mock_weather_data.model_copy(update={"latitude": 19.0760, "longitude": 72.8777})

    with patch("app.services.data_collector.AirQualityService.get_air_quality", return_value=mumbai_aq), \
         patch("app.services.data_collector.WeatherService.get_weather", return_value=mumbai_w):

        response = client.get("/api/v1/data/mumbai")
        assert response.status_code == 200
        data = response.json()
        assert data["location"]["name"] == "Mumbai"
        assert data["location"]["latitude"] == 19.0760


def test_get_environmental_data_unknown_location():
    response = client.get("/api/v1/data/unknown_city_xyz")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_air_quality_service_failure(mock_weather_data):
    with patch("app.services.data_collector.AirQualityService.get_air_quality", side_effect=APINotAvailableError("Service down")), \
         patch("app.services.data_collector.WeatherService.get_weather", return_value=mock_weather_data):

        response = client.get("/api/v1/data/nashik")
        assert response.status_code == 503
        data = response.json()
        assert "unavailable" in data["detail"].lower()


def test_weather_service_failure(mock_aq_data):
    with patch("app.services.data_collector.AirQualityService.get_air_quality", return_value=mock_aq_data), \
         patch("app.services.data_collector.WeatherService.get_weather", side_effect=APITimeoutError("Request timeout")):

        response = client.get("/api/v1/data/nashik")
        assert response.status_code == 504
        data = response.json()
        assert "timeout" in data["detail"].lower()
