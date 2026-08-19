"""
tests/test_analytics.py
------------------------
Unit tests for Phase 3F-1 — Analytics Service and Endpoint.
Tests verify:
- valid location with historical data calculates correct averages/min/max/count
- location with no readings returns clean response with has_data=False and count=0
- unknown location returns HTTP 404
- zero OpenWeather API calls are made during analytics queries
- existing endpoints remain unaffected
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.analytics import LocationAnalyticsResponse
from app.services.analytics import AnalyticsService


# ---------------------------------------------------------------------------
# Fixtures & Helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    return TestClient(app)


def _make_mock_aggregate_row(
    count=2,
    avg_pm25=15.0,
    avg_pm10=30.0,
    avg_no2=10.0,
    avg_o3=20.0,
    avg_co=200.0,
    avg_so2=5.0,
    avg_temp=25.0,
    avg_humidity=60.0,
    avg_wind=3.0,
    avg_pressure=1012.0,
    min_pm25=10.0,
    max_pm25=20.0,
):
    """Return a mock SQLAlchemy result row for aggregate query."""
    row = MagicMock()
    row.reading_count = count
    row.avg_pm25 = avg_pm25
    row.avg_pm10 = avg_pm10
    row.avg_no2 = avg_no2
    row.avg_o3 = avg_o3
    row.avg_co = avg_co
    row.avg_so2 = avg_so2
    row.avg_temperature = avg_temp
    row.avg_humidity = avg_humidity
    row.avg_wind_speed = avg_wind
    row.avg_pressure = avg_pressure
    row.min_pm25 = min_pm25
    row.max_pm25 = max_pm25
    return row


# ===========================================================================
# 1. Analytics Service Unit Tests
# ===========================================================================

class TestAnalyticsService:

    def test_analytics_service_calculates_correct_metrics(self):
        """AnalyticsService computes correct averages, min/max PM2.5, and count."""
        mock_db = MagicMock()
        mock_row = _make_mock_aggregate_row(
            count=5,
            avg_pm25=12.345,
            avg_pm10=22.1,
            avg_no2=8.45,
            avg_o3=15.2,
            avg_co=210.5,
            avg_so2=6.3,
            avg_temp=24.1,
            avg_humidity=85.0,
            avg_wind=4.2,
            avg_pressure=1008.5,
            min_pm25=10.0,
            max_pm25=15.0,
        )
        mock_db.execute.return_value.one.return_value = mock_row

        service = AnalyticsService(mock_db)
        result = service.get_location_analytics("Nashik")

        assert isinstance(result, LocationAnalyticsResponse)
        assert result.location == "Nashik"
        assert result.has_data is True
        assert result.reading_count == 5
        assert result.avg_pm25 == 12.35
        assert result.avg_pm10 == 22.1
        assert result.avg_no2 == 8.45
        assert result.avg_o3 == 15.2
        assert result.avg_co == 210.5
        assert result.avg_so2 == 6.3
        assert result.avg_temperature == 24.1
        assert result.avg_humidity == 85.0
        assert result.avg_wind_speed == 4.2
        assert result.avg_pressure == 1008.5
        assert result.min_pm25 == 10.0
        assert result.max_pm25 == 15.0
        assert result.message is None

    def test_analytics_service_handles_zero_readings(self):
        """AnalyticsService returns has_data=False and count=0 when no readings exist."""
        mock_db = MagicMock()
        mock_row = _make_mock_aggregate_row(count=0, avg_pm25=None)
        mock_db.execute.return_value.one.return_value = mock_row

        service = AnalyticsService(mock_db)
        result = service.get_location_analytics("Pune")

        assert isinstance(result, LocationAnalyticsResponse)
        assert result.location == "Pune"
        assert result.has_data is False
        assert result.reading_count == 0
        assert result.avg_pm25 is None
        assert result.min_pm25 is None
        assert result.max_pm25 is None
        assert "No historical environmental data available" in result.message


# ===========================================================================
# 2. Analytics Endpoint Unit Tests
# ===========================================================================

class TestAnalyticsEndpoint:

    @patch("app.routes.analytics.AnalyticsService")
    def test_analytics_endpoint_valid_location(self, mock_service_cls, client):
        """GET /api/v1/analytics/{location} returns 200 with analytics schema."""
        mock_service = MagicMock()
        mock_service.get_location_analytics.return_value = LocationAnalyticsResponse(
            location="Nashik",
            has_data=True,
            reading_count=3,
            avg_pm25=14.2,
            avg_pm10=25.0,
            avg_no2=9.0,
            avg_o3=16.0,
            avg_co=200.0,
            avg_so2=5.5,
            avg_temperature=23.5,
            avg_humidity=80.0,
            avg_wind_speed=3.5,
            avg_pressure=1010.0,
            min_pm25=10.0,
            max_pm25=18.4,
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/analytics/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["reading_count"] == 3
        assert data["avg_pm25"] == 14.2
        assert data["min_pm25"] == 10.0
        assert data["max_pm25"] == 18.4

    @patch("app.routes.analytics.AnalyticsService")
    def test_analytics_endpoint_location_no_data(self, mock_service_cls, client):
        """GET /api/v1/analytics/{location} returns 200 with has_data=False when location has no rows."""
        mock_service = MagicMock()
        mock_service.get_location_analytics.return_value = LocationAnalyticsResponse(
            location="Pune",
            has_data=False,
            reading_count=0,
            message="No historical environmental data available for location 'Pune'.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/analytics/pune")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Pune"
        assert data["has_data"] is False
        assert data["reading_count"] == 0
        assert "No historical environmental data" in data["message"]

    def test_analytics_endpoint_unknown_location(self, client):
        """GET /api/v1/analytics/{unknown} returns HTTP 404."""
        response = client.get("/api/v1/analytics/unknown_city_xyz")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_analytics_endpoint_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        """GET /api/v1/analytics/{location} must not trigger external HTTP requests."""
        with patch("app.routes.analytics.AnalyticsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_location_analytics.return_value = LocationAnalyticsResponse(
                location="Delhi", has_data=False, reading_count=0
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/analytics/delhi")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()


# ===========================================================================
# 3. Existing Endpoints Unaffected Regression Tests
# ===========================================================================

class TestExistingEndpointsUnaffected:

    def test_root_endpoint_unaffected(self, client):
        assert client.get("/").status_code == 200

    def test_health_endpoint_unaffected(self, client):
        assert client.get("/health").status_code == 200

    def test_locations_endpoint_unaffected(self, client):
        assert client.get("/api/v1/locations").status_code == 200

    def test_scheduler_health_endpoint_unaffected(self, client):
        assert client.get("/api/v1/scheduler/health").status_code == 200
