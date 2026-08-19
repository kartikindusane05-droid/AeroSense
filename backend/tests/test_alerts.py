"""
tests/test_alerts.py
----------------------
Unit tests for Phase 3F-4 — Environmental Alerts Service & Endpoint.
Tests verify:
- No alerts generated when all metrics are below thresholds (normal conditions)
- PM2.5 warning alert triggered (value > 25.0 µg/m³)
- PM2.5 critical alert triggered (value > 75.0 µg/m³)
- PM10 warning alert triggered (value > 50.0 µg/m³)
- PM10 critical alert triggered (value > 150.0 µg/m³)
- AQI warning alert triggered (AQI >= 3)
- AQI critical alert triggered (AQI >= 4)
- Multiple simultaneous alerts across metrics
- Missing reading → clean response with has_data=False and empty alerts list
- Unknown location → HTTP 404
- Zero OpenWeather API calls
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.alerts import EnvironmentalAlert, AlertsResponse
from app.services.alerts import AlertsService, ALERT_THRESHOLDS


@pytest.fixture
def client():
    return TestClient(app)


def _make_reading(
    pm25: float = 10.0,
    pm10: float = 20.0,
    aqi: int = 1,
    timestamp: datetime = None,
    reading_id: int = 1,
):
    """Build a mock EnvironmentalReading with configurable metric values."""
    reading = MagicMock()
    reading.id = reading_id
    reading.pm25 = pm25
    reading.pm10 = pm10
    reading.aqi = aqi
    reading.timestamp = timestamp or datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
    return reading


# ===========================================================================
# 1. ALERT_THRESHOLDS sanity checks
# ===========================================================================

class TestAlertThresholds:

    def test_all_three_metrics_defined(self):
        """ALERT_THRESHOLDS must define pm25, pm10, and aqi."""
        assert "pm25" in ALERT_THRESHOLDS
        assert "pm10" in ALERT_THRESHOLDS
        assert "aqi" in ALERT_THRESHOLDS

    def test_pm25_warning_less_than_critical(self):
        _, _, warn, crit, _ = ALERT_THRESHOLDS["pm25"]
        assert warn < crit

    def test_pm10_warning_less_than_critical(self):
        _, _, warn, crit, _ = ALERT_THRESHOLDS["pm10"]
        assert warn < crit

    def test_aqi_warning_less_than_critical(self):
        _, _, warn, crit, _ = ALERT_THRESHOLDS["aqi"]
        assert warn < crit


# ===========================================================================
# 2. AlertsService Unit Tests
# ===========================================================================

class TestAlertsService:

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_no_alerts_when_all_metrics_normal(self, mock_repo_cls):
        """No alerts triggered when PM2.5, PM10, and AQI are below warning thresholds."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=10.0, pm10=20.0, aqi=1)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        assert result.has_data is True
        assert result.alert_count == 0
        assert result.alerts == []

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_pm25_warning_alert(self, mock_repo_cls):
        """PM2.5 value above warning threshold triggers a 'warning' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=30.0, pm10=20.0, aqi=1)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        pm25_alert = next((a for a in result.alerts if a.metric == "pm25"), None)
        assert pm25_alert is not None
        assert pm25_alert.severity == "warning"
        assert pm25_alert.current_value == 30.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_pm25_critical_alert(self, mock_repo_cls):
        """PM2.5 value above critical threshold triggers a 'critical' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=80.0, pm10=20.0, aqi=1)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        pm25_alert = next((a for a in result.alerts if a.metric == "pm25"), None)
        assert pm25_alert is not None
        assert pm25_alert.severity == "critical"
        assert pm25_alert.current_value == 80.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_pm10_warning_alert(self, mock_repo_cls):
        """PM10 value above warning threshold triggers a 'warning' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=10.0, pm10=60.0, aqi=1)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        pm10_alert = next((a for a in result.alerts if a.metric == "pm10"), None)
        assert pm10_alert is not None
        assert pm10_alert.severity == "warning"
        assert pm10_alert.current_value == 60.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_pm10_critical_alert(self, mock_repo_cls):
        """PM10 value above critical threshold triggers a 'critical' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=10.0, pm10=200.0, aqi=1)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        pm10_alert = next((a for a in result.alerts if a.metric == "pm10"), None)
        assert pm10_alert is not None
        assert pm10_alert.severity == "critical"
        assert pm10_alert.current_value == 200.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_aqi_warning_alert(self, mock_repo_cls):
        """AQI value of 3 (Moderate) triggers a 'warning' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=10.0, pm10=20.0, aqi=3)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        aqi_alert = next((a for a in result.alerts if a.metric == "aqi"), None)
        assert aqi_alert is not None
        assert aqi_alert.severity == "warning"
        assert aqi_alert.current_value == 3.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_aqi_critical_alert(self, mock_repo_cls):
        """AQI value of 4 or 5 triggers a 'critical' severity alert."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(pm25=10.0, pm10=20.0, aqi=4)
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        aqi_alert = next((a for a in result.alerts if a.metric == "aqi"), None)
        assert aqi_alert is not None
        assert aqi_alert.severity == "critical"
        assert aqi_alert.current_value == 4.0

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_multiple_simultaneous_alerts(self, mock_repo_cls):
        """Multiple metrics exceeding thresholds all produce individual alerts."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = _make_reading(
            pm25=80.0, pm10=160.0, aqi=5
        )
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Nashik")

        assert result.alert_count == 3
        severities = {a.metric: a.severity for a in result.alerts}
        assert severities["pm25"] == "critical"
        assert severities["pm10"] == "critical"
        assert severities["aqi"] == "critical"

    @patch("app.services.alerts.EnvironmentalReadingRepository")
    def test_no_reading_returns_clean_empty_response(self, mock_repo_cls):
        """When no reading exists, returns has_data=False with an empty alerts list."""
        mock_db = MagicMock()
        mock_repo = MagicMock()
        mock_repo.get_latest_reading.return_value = None
        mock_repo_cls.return_value = mock_repo

        service = AlertsService(mock_db)
        result = service.get_location_alerts("Pune")

        assert isinstance(result, AlertsResponse)
        assert result.has_data is False
        assert result.alert_count == 0
        assert result.alerts == []
        assert result.message is not None


# ===========================================================================
# 3. Alerts Endpoint Unit Tests
# ===========================================================================

class TestAlertsEndpoint:

    @patch("app.routes.alerts.AlertsService")
    def test_alerts_endpoint_valid_location_no_alerts(self, mock_service_cls, client):
        """GET /api/v1/alerts/{location} returns 200 with empty alerts in normal conditions."""
        mock_service = MagicMock()
        mock_service.get_location_alerts.return_value = AlertsResponse(
            location="Nashik",
            has_data=True,
            timestamp=datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc),
            alert_count=0,
            alerts=[],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/alerts/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["alert_count"] == 0
        assert data["alerts"] == []

    @patch("app.routes.alerts.AlertsService")
    def test_alerts_endpoint_with_triggered_alerts(self, mock_service_cls, client):
        """GET /api/v1/alerts/{location} returns triggered alerts in response."""
        mock_service = MagicMock()
        mock_service.get_location_alerts.return_value = AlertsResponse(
            location="Mumbai",
            has_data=True,
            timestamp=datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc),
            alert_count=1,
            alerts=[
                EnvironmentalAlert(
                    severity="critical",
                    metric="pm25",
                    current_value=80.0,
                    threshold=75.0,
                    message="PM2.5 is critical: current value 80.0 µg/m³ exceeds the critical threshold of 75.0 µg/m³.",
                )
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/alerts/mumbai")

        assert response.status_code == 200
        data = response.json()
        assert data["alert_count"] == 1
        assert data["alerts"][0]["severity"] == "critical"
        assert data["alerts"][0]["metric"] == "pm25"

    def test_alerts_endpoint_unknown_location_returns_404(self, client):
        """GET /api/v1/alerts/{unknown} returns HTTP 404."""
        response = client.get("/api/v1/alerts/unknown_city_xyz")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_alerts_endpoint_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        """GET /api/v1/alerts/{location} must not trigger external HTTP requests."""
        with patch("app.routes.alerts.AlertsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_location_alerts.return_value = AlertsResponse(
                location="Delhi", has_data=False, alert_count=0, alerts=[]
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/alerts/delhi")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
