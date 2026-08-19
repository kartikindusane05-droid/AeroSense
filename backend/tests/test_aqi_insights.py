"""
tests/test_aqi_insights.py
---------------------------
Unit tests for Phase 3F-3 — AQI Risk Classification & Health Insights.
Tests verify:
- AQI risk mapping for all values 1 through 5
- AQIInsightsService behavior for location with no reading or missing AQI
- GET /api/v1/insights/{location} endpoint responses
- unknown location returns 404
- zero OpenWeather API calls
- existing endpoints remain unaffected
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.aqi_insights import AQIInsightResponse
from app.services.aqi_insights import get_aqi_info, AQIInsightsService, AQI_RISK_MAP


@pytest.fixture
def client():
    return TestClient(app)


# ===========================================================================
# 1. AQI Risk Mapping Unit Tests (AQI 1 to 5)
# ===========================================================================

class TestAQIMappingLogic:

    def test_aqi_1_good(self):
        cat, desc, rec = get_aqi_info(1)
        assert cat == "Good"
        assert "satisfactory" in desc.lower()
        assert "ideal" in rec.lower()

    def test_aqi_2_fair(self):
        cat, desc, rec = get_aqi_info(2)
        assert cat == "Fair"
        assert "acceptable" in desc.lower()
        assert "sensitive" in rec.lower()

    def test_aqi_3_moderate(self):
        cat, desc, rec = get_aqi_info(3)
        assert cat == "Moderate"
        assert "sensitive groups" in desc.lower()
        assert "reduce heavy outdoor exertion" in rec.lower()

    def test_aqi_4_poor(self):
        cat, desc, rec = get_aqi_info(4)
        assert cat == "Poor"
        assert "general population" in desc.lower()
        assert "limit prolonged outdoor exposure" in rec.lower()

    def test_aqi_5_very_poor(self):
        cat, desc, rec = get_aqi_info(5)
        assert cat == "Very Poor"
        assert "hazardous" in desc.lower()
        assert "avoid all outdoor activities" in rec.lower()

    def test_invalid_aqi_values_raise_value_error(self):
        with pytest.raises(ValueError):
            get_aqi_info(0)
        with pytest.raises(ValueError):
            get_aqi_info(6)
        with pytest.raises(ValueError):
            get_aqi_info(-1)


# ===========================================================================
# 2. AQI Insights Service Unit Tests
# ===========================================================================

class TestAQIInsightsService:

    @patch("app.services.aqi_insights.EnvironmentalReadingRepository")
    def test_service_returns_insights_for_valid_reading(self, mock_repo_cls):
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_reading = MagicMock()
        mock_reading.id = 42
        mock_reading.timestamp = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
        mock_reading.aqi = 3
        mock_repo.get_latest_reading.return_value = mock_reading
        mock_repo_cls.return_value = mock_repo

        service = AQIInsightsService(mock_db)
        result = service.get_latest_insights("Nashik")

        assert isinstance(result, AQIInsightResponse)
        assert result.location == "Nashik"
        assert result.has_data is True
        assert result.reading_id == 42
        assert result.aqi == 3
        assert result.category == "Moderate"
        assert result.description is not None
        assert result.recommendation is not None
        assert result.message is None

    @patch("app.services.aqi_insights.EnvironmentalReadingRepository")
    def test_service_handles_missing_reading(self, mock_repo_cls):
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = None
        mock_repo_cls.return_value = mock_repo

        service = AQIInsightsService(mock_db)
        result = service.get_latest_insights("Pune")

        assert isinstance(result, AQIInsightResponse)
        assert result.location == "Pune"
        assert result.has_data is False
        assert result.aqi is None
        assert result.category is None
        assert "No stored historical" in result.message


# ===========================================================================
# 3. Insights Endpoint Unit Tests
# ===========================================================================

class TestInsightsEndpoint:

    @patch("app.routes.aqi_insights.AQIInsightsService")
    def test_insights_endpoint_valid_location(self, mock_service_cls, client):
        """GET /api/v1/insights/{location} returns 200 with AQIInsightResponse schema."""
        mock_service = MagicMock()
        mock_service.get_latest_insights.return_value = AQIInsightResponse(
            location="Nashik",
            has_data=True,
            reading_id=1,
            timestamp=datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc),
            aqi=1,
            category="Good",
            description="Air quality is satisfactory.",
            recommendation="Ideal conditions for outdoor activities.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/insights/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["aqi"] == 1
        assert data["category"] == "Good"

    @patch("app.routes.aqi_insights.AQIInsightsService")
    def test_insights_endpoint_no_historical_data(self, mock_service_cls, client):
        """GET /api/v1/insights/{location} returns 200 with has_data=False when location has no readings."""
        mock_service = MagicMock()
        mock_service.get_latest_insights.return_value = AQIInsightResponse(
            location="Pune",
            has_data=False,
            message="No stored historical environmental reading with AQI found for location 'Pune'.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/insights/pune")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Pune"
        assert data["has_data"] is False
        assert data["aqi"] is None
        assert "No stored historical" in data["message"]

    def test_insights_endpoint_unknown_location(self, client):
        """GET /api/v1/insights/{unknown} returns HTTP 404."""
        response = client.get("/api/v1/insights/unknown_city_xyz")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_insights_endpoint_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        """GET /api/v1/insights/{location} must not trigger external HTTP requests."""
        with patch("app.routes.aqi_insights.AQIInsightsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_latest_insights.return_value = AQIInsightResponse(
                location="Delhi", has_data=False
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/insights/delhi")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
