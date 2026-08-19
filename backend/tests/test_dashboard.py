"""
tests/test_dashboard.py
--------------------------
Unit tests for Phase 3F-5 — Environmental Dashboard Summary Service & Endpoint.

Tests verify:
- Full data response correctly aggregates latest reading, AQI insight, alerts, and stats
- alert_count matches len(alerts)
- has_data=False when no reading exists; all optional blocks are None, alerts empty
- Active alerts surface correctly in the dashboard response
- Unknown location → HTTP 404
- Zero OpenWeather API calls
- generated_at is always populated
- historical_stats reflects analytics data
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, PropertyMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    LatestReadingSnapshot,
    AQIInsightSnapshot,
    AlertSnapshot,
    HistoricalStatsSnapshot,
)
from app.schemas.alerts import EnvironmentalAlert, AlertsResponse
from app.schemas.aqi_insights import AQIInsightResponse
from app.schemas.analytics import LocationAnalyticsResponse
from app.services.dashboard import DashboardSummaryService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_TS = datetime(2026, 8, 14, 10, 0, tzinfo=timezone.utc)


def _make_reading(
    pm25: float = 12.0,
    pm10: float = 22.0,
    aqi: int = 2,
    temperature: float = 28.5,
    humidity: float = 60.0,
    wind_speed: float = 3.2,
):
    """Build a mock EnvironmentalReading for service-level tests."""
    r = MagicMock()
    r.id = 42
    r.timestamp = _TS
    r.pm25 = pm25
    r.pm10 = pm10
    r.aqi = aqi
    r.temperature = temperature
    r.humidity = humidity
    r.wind_speed = wind_speed
    return r


def _make_aqi_response(has_data: bool = True):
    return AQIInsightResponse(
        location="Nashik",
        has_data=has_data,
        reading_id=42,
        timestamp=_TS,
        aqi=2,
        category="Fair",
        description="Air quality is acceptable for the general public.",
        recommendation="Unusually sensitive individuals should consider limiting prolonged outdoor exertion.",
    )


def _make_alerts_response(with_alert: bool = False):
    alerts = []
    if with_alert:
        alerts = [
            EnvironmentalAlert(
                severity="warning",
                metric="pm25",
                current_value=30.0,
                threshold=25.0,
                message="PM2.5 is warning: current value 30.0 µg/m³ exceeds the warning threshold of 25.0 µg/m³.",
            )
        ]
    return AlertsResponse(
        location="Nashik",
        has_data=True,
        timestamp=_TS,
        alert_count=len(alerts),
        alerts=alerts,
    )


def _make_analytics_response(has_data: bool = True):
    if not has_data:
        return LocationAnalyticsResponse(
            location="Nashik",
            has_data=False,
            reading_count=0,
            message="No data.",
        )
    return LocationAnalyticsResponse(
        location="Nashik",
        has_data=True,
        reading_count=15,
        avg_pm25=14.3,
        avg_pm10=28.1,
        avg_temperature=29.0,
        avg_humidity=58.5,
        min_pm25=5.0,
        max_pm25=35.0,
    )


@pytest.fixture
def client():
    return TestClient(app)


# ===========================================================================
# 1. DashboardSummaryService Unit Tests
# ===========================================================================

class TestDashboardSummaryService:

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_full_data_response(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """Service returns a complete DashboardSummaryResponse when a reading exists."""
        mock_db = MagicMock()

        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading()
        mock_repo_cls.return_value = mock_repo

        mock_aqi = MagicMock()
        mock_aqi.get_latest_insights.return_value = _make_aqi_response()
        mock_aqi_cls.return_value = mock_aqi

        mock_alerts = MagicMock()
        mock_alerts.get_location_alerts.return_value = _make_alerts_response()
        mock_alerts_cls.return_value = mock_alerts

        mock_analytics = MagicMock()
        mock_analytics.get_location_analytics.return_value = _make_analytics_response()
        mock_analytics_cls.return_value = mock_analytics

        service = DashboardSummaryService(mock_db)
        result = service.get_dashboard_summary("Nashik")

        assert isinstance(result, DashboardSummaryResponse)
        assert result.has_data is True
        assert result.location == "Nashik"
        assert result.generated_at is not None

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_latest_reading_snapshot_populated(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """latest_reading snapshot contains correct field values."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading(pm25=18.5, pm10=30.0, aqi=2)
        mock_aqi_cls.return_value.get_latest_insights.return_value = _make_aqi_response()
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response()
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.latest_reading is not None
        assert result.latest_reading.reading_id == 42
        assert result.latest_reading.pm25 == 18.5
        assert result.latest_reading.pm10 == 30.0
        assert result.latest_reading.aqi == 2

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_aqi_insight_snapshot_populated(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """aqi_insight snapshot has correct category and recommendation."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading()
        mock_aqi_cls.return_value.get_latest_insights.return_value = _make_aqi_response()
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response()
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.aqi_insight is not None
        assert result.aqi_insight.aqi == 2
        assert result.aqi_insight.category == "Fair"

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_active_alerts_surface_in_response(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """Triggered alerts appear in DashboardSummaryResponse.alerts with correct alert_count."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading(pm25=30.0)
        mock_aqi_cls.return_value.get_latest_insights.return_value = _make_aqi_response()
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response(with_alert=True)
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.alert_count == 1
        assert len(result.alerts) == 1
        assert result.alerts[0].metric == "pm25"
        assert result.alerts[0].severity == "warning"

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_alert_count_matches_alerts_length(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """alert_count is always exactly len(alerts)."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading()
        mock_aqi_cls.return_value.get_latest_insights.return_value = _make_aqi_response()
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response(with_alert=False)
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.alert_count == len(result.alerts)

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_historical_stats_populated(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """historical_stats snapshot contains expected aggregate values."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading()
        mock_aqi_cls.return_value.get_latest_insights.return_value = _make_aqi_response()
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response()
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.historical_stats is not None
        assert result.historical_stats.reading_count == 15
        assert result.historical_stats.avg_pm25 == 14.3
        assert result.historical_stats.min_pm25 == 5.0
        assert result.historical_stats.max_pm25 == 35.0

    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_no_reading_returns_has_data_false(self, mock_repo_cls):
        """Returns has_data=False with all optional blocks None when no reading exists."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = None

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.has_data is False
        assert result.latest_reading is None
        assert result.aqi_insight is None
        assert result.historical_stats is None
        assert result.alert_count == 0
        assert result.alerts == []
        assert result.message is not None

    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_no_reading_generated_at_is_set(self, mock_repo_cls):
        """generated_at is present even when has_data=False."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = None

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.generated_at is not None

    @patch("app.services.dashboard.AnalyticsService")
    @patch("app.services.dashboard.AlertsService")
    @patch("app.services.dashboard.AQIInsightsService")
    @patch("app.services.dashboard.EnvironmentalReadingRepository")
    def test_aqi_insight_is_none_when_aqi_missing(self, mock_repo_cls, mock_aqi_cls, mock_alerts_cls, mock_analytics_cls):
        """aqi_insight is None in the dashboard when AQI insight reports has_data=False."""
        mock_db = MagicMock()
        mock_repo_cls.return_value.get_latest_reading.return_value = _make_reading()
        # Simulate no AQI data
        mock_aqi_cls.return_value.get_latest_insights.return_value = AQIInsightResponse(
            location="Nashik", has_data=False, message="No AQI."
        )
        mock_alerts_cls.return_value.get_location_alerts.return_value = _make_alerts_response()
        mock_analytics_cls.return_value.get_location_analytics.return_value = _make_analytics_response()

        result = DashboardSummaryService(mock_db).get_dashboard_summary("Nashik")

        assert result.has_data is True
        assert result.aqi_insight is None


# ===========================================================================
# 2. Dashboard Endpoint Unit Tests
# ===========================================================================

class TestDashboardEndpoint:

    @patch("app.routes.dashboard.DashboardSummaryService")
    def test_valid_location_full_data_returns_200(self, mock_service_cls, client):
        """GET /api/v1/dashboard/{location} returns 200 with valid DashboardSummaryResponse."""
        mock_service = MagicMock()
        mock_service.get_dashboard_summary.return_value = DashboardSummaryResponse(
            location="Nashik",
            has_data=True,
            generated_at=_TS,
            latest_reading=LatestReadingSnapshot(
                reading_id=1, timestamp=_TS, pm25=12.0, pm10=22.0, aqi=2
            ),
            aqi_insight=AQIInsightSnapshot(
                aqi=2,
                category="Fair",
                description="Acceptable.",
                recommendation="Limit exertion if sensitive.",
            ),
            alert_count=0,
            alerts=[],
            historical_stats=HistoricalStatsSnapshot(
                reading_count=10,
                avg_pm25=13.5,
                avg_pm10=25.0,
                avg_temperature=28.0,
                avg_humidity=60.0,
                min_pm25=5.0,
                max_pm25=30.0,
            ),
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/dashboard/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["alert_count"] == 0
        assert data["alerts"] == []
        assert data["latest_reading"]["pm25"] == 12.0
        assert data["aqi_insight"]["category"] == "Fair"
        assert data["historical_stats"]["reading_count"] == 10

    @patch("app.routes.dashboard.DashboardSummaryService")
    def test_valid_location_no_data_returns_200_with_has_data_false(self, mock_service_cls, client):
        """GET /api/v1/dashboard/{location} returns 200 with has_data=False for empty location."""
        mock_service = MagicMock()
        mock_service.get_dashboard_summary.return_value = DashboardSummaryResponse(
            location="Pune",
            has_data=False,
            generated_at=_TS,
            alert_count=0,
            alerts=[],
            message="No historical environmental reading found for location 'Pune'.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/dashboard/pune")

        assert response.status_code == 200
        data = response.json()
        assert data["has_data"] is False
        assert data["latest_reading"] is None
        assert data["aqi_insight"] is None
        assert data["historical_stats"] is None
        assert data["alerts"] == []
        assert data["message"] is not None

    def test_unknown_location_returns_404(self, client):
        """GET /api/v1/dashboard/{unknown} returns HTTP 404."""
        response = client.get("/api/v1/dashboard/unknown_city_xyz")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.routes.dashboard.DashboardSummaryService")
    def test_alerts_present_in_dashboard_response(self, mock_service_cls, client):
        """Triggered alerts surface correctly in the dashboard endpoint response."""
        mock_service = MagicMock()
        mock_service.get_dashboard_summary.return_value = DashboardSummaryResponse(
            location="Delhi",
            has_data=True,
            generated_at=_TS,
            alert_count=1,
            alerts=[
                AlertSnapshot(
                    severity="critical",
                    metric="pm25",
                    current_value=80.0,
                    threshold=75.0,
                    message="PM2.5 is critical.",
                )
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/dashboard/delhi")

        assert response.status_code == 200
        data = response.json()
        assert data["alert_count"] == 1
        assert data["alerts"][0]["severity"] == "critical"
        assert data["alerts"][0]["metric"] == "pm25"

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_dashboard_makes_zero_openweather_api_calls(self, mock_weather, mock_aq, client):
        """GET /api/v1/dashboard/{location} must not trigger any external HTTP requests."""
        with patch("app.routes.dashboard.DashboardSummaryService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_dashboard_summary.return_value = DashboardSummaryResponse(
                location="Bengaluru",
                has_data=False,
                generated_at=_TS,
                alert_count=0,
                alerts=[],
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/dashboard/bengaluru")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()

    @patch("app.routes.dashboard.DashboardSummaryService")
    def test_generated_at_present_in_response(self, mock_service_cls, client):
        """generated_at timestamp is always present in the response."""
        mock_service = MagicMock()
        mock_service.get_dashboard_summary.return_value = DashboardSummaryResponse(
            location="Mumbai",
            has_data=True,
            generated_at=_TS,
            alert_count=0,
            alerts=[],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/dashboard/mumbai")

        assert response.status_code == 200
        assert response.json()["generated_at"] is not None
