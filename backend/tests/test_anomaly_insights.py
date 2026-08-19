"""
backend/tests/test_anomaly_insights.py
---------------------------------------
Unit tests for Phase 4C — Anomaly Intelligence & Insights Service.
Tests cover:
- Anomaly trend calculation (increasing, decreasing, stable)
- Severity ranking & most severe anomaly determination
- Metric frequency counting & most frequent metric identification
- Most recent anomaly selection
- Human-readable summary generation
- Empty-state graceful handling
- GET /api/v1/anomalies/{location}/insights route validation (200, 404, 400)
- Zero OpenWeather API calls
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.schemas.anomalies import AnomalyInsightsResponse, StoredAnomalyRecord
from app.services.anomaly_insights import (
    AnomalyInsightsService,
    calculate_anomaly_trend,
    SEVERITY_RANK,
)


@pytest.fixture
def client():
    return TestClient(app)


def _make_anomaly_entity(
    anomaly_id: int,
    location_name: str,
    metric: str,
    timestamp: datetime,
    observed_value: float,
    baseline: float,
    deviation: float,
    z_score: float,
    severity: str,
    unit: str = "µg/m³",
) -> EnvironmentalAnomaly:
    """Helper to construct EnvironmentalAnomaly ORM model mocks."""
    return EnvironmentalAnomaly(
        id=anomaly_id,
        location_name=location_name,
        country="India",
        metric=metric,
        unit=unit,
        timestamp=timestamp,
        observed_value=observed_value,
        baseline=baseline,
        deviation=deviation,
        z_score=z_score,
        severity=severity,
        message=f"{metric} anomaly at {observed_value} {unit}",
        created_at=timestamp + timedelta(minutes=5),
    )


# ===========================================================================
# 1. Trend Calculation Unit Tests
# ===========================================================================

class TestCalculateAnomalyTrend:

    def test_trend_empty_list_is_stable(self):
        assert calculate_anomaly_trend([]) == "stable"

    def test_trend_single_item_is_stable(self):
        t = datetime.now(timezone.utc)
        item = _make_anomaly_entity(1, "Nashik", "pm25", t, 120.0, 20.0, 100.0, 3.2, "critical")
        assert calculate_anomaly_trend([item]) == "stable"

    def test_trend_identical_timestamps_is_stable(self):
        t = datetime.now(timezone.utc)
        i1 = _make_anomaly_entity(1, "Nashik", "pm25", t, 120.0, 20.0, 100.0, 3.2, "critical")
        i2 = _make_anomaly_entity(2, "Nashik", "pm10", t, 150.0, 40.0, 110.0, 2.9, "high")
        assert calculate_anomaly_trend([i1, i2]) == "stable"

    def test_trend_increasing_when_more_recent(self):
        base = datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)
        # 1 older event at hour 0, 3 recent events at hours 8, 9, 10
        anomalies = [
            _make_anomaly_entity(1, "Nashik", "pm25", base, 100.0, 20.0, 80.0, 2.5, "high"),
            _make_anomaly_entity(2, "Nashik", "pm25", base + timedelta(hours=8), 120.0, 20.0, 100.0, 3.0, "critical"),
            _make_anomaly_entity(3, "Nashik", "pm10", base + timedelta(hours=9), 140.0, 40.0, 100.0, 2.8, "high"),
            _make_anomaly_entity(4, "Nashik", "pm25", base + timedelta(hours=10), 160.0, 20.0, 140.0, 3.5, "critical"),
        ]
        assert calculate_anomaly_trend(anomalies) == "increasing"

    def test_trend_decreasing_when_more_prior(self):
        base = datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)
        # 3 older events at hours 0, 1, 2, 1 recent event at hour 10
        anomalies = [
            _make_anomaly_entity(1, "Nashik", "pm25", base, 100.0, 20.0, 80.0, 2.5, "high"),
            _make_anomaly_entity(2, "Nashik", "pm25", base + timedelta(hours=1), 120.0, 20.0, 100.0, 3.0, "critical"),
            _make_anomaly_entity(3, "Nashik", "pm10", base + timedelta(hours=2), 140.0, 40.0, 100.0, 2.8, "high"),
            _make_anomaly_entity(4, "Nashik", "pm25", base + timedelta(hours=10), 160.0, 20.0, 140.0, 3.5, "critical"),
        ]
        assert calculate_anomaly_trend(anomalies) == "decreasing"

    def test_trend_stable_when_equal_distribution(self):
        base = datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)
        # 1 event in first half (hour 0), 1 event in second half (hour 10)
        anomalies = [
            _make_anomaly_entity(1, "Nashik", "pm25", base, 100.0, 20.0, 80.0, 2.5, "high"),
            _make_anomaly_entity(2, "Nashik", "pm25", base + timedelta(hours=10), 120.0, 20.0, 100.0, 3.0, "critical"),
        ]
        assert calculate_anomaly_trend(anomalies) == "stable"


# ===========================================================================
# 2. AnomalyInsightsService Unit Tests
# ===========================================================================

class TestAnomalyInsightsService:

    def test_insights_empty_state(self):
        mock_db = MagicMock()
        service = AnomalyInsightsService(mock_db)
        service.repository.get_recent_anomalies = MagicMock(return_value=[])

        resp = service.get_location_insights("Nashik")

        assert isinstance(resp, AnomalyInsightsResponse)
        assert resp.location == "Nashik"
        assert resp.has_anomalies is False
        assert resp.total_anomalies == 0
        assert resp.frequency_by_metric == {}
        assert resp.frequency_by_severity == {}
        assert resp.most_frequently_anomalous_metric is None
        assert resp.most_severe_anomaly is None
        assert resp.most_recent_anomaly is None
        assert resp.trend == "stable"
        assert "No environmental anomalies recorded" in resp.summary

    def test_insights_multi_metric_and_severity_calculation(self):
        mock_db = MagicMock()
        service = AnomalyInsightsService(mock_db)
        base = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)

        anomalies = [
            _make_anomaly_entity(1, "Mumbai", "pm25", base - timedelta(hours=4), 90.0, 20.0, 70.0, 2.6, "high"),
            _make_anomaly_entity(2, "Mumbai", "pm25", base - timedelta(hours=3), 140.0, 20.0, 120.0, 3.8, "critical"),
            _make_anomaly_entity(3, "Mumbai", "pm25", base - timedelta(hours=2), 85.0, 20.0, 65.0, 2.2, "medium"),
            _make_anomaly_entity(4, "Mumbai", "temperature", base - timedelta(hours=1), 42.0, 30.0, 12.0, 2.7, "high", unit="°C"),
            _make_anomaly_entity(5, "Mumbai", "humidity", base, 95.0, 60.0, 35.0, 2.1, "medium", unit="%"),
        ]
        service.repository.get_recent_anomalies = MagicMock(return_value=anomalies)

        resp = service.get_location_insights("Mumbai")

        assert resp.has_anomalies is True
        assert resp.total_anomalies == 5

        # Metric breakdown
        assert resp.frequency_by_metric == {"pm25": 3, "temperature": 1, "humidity": 1}
        assert resp.most_frequently_anomalous_metric == "pm25"

        # Severity breakdown
        assert resp.frequency_by_severity == {"critical": 1, "high": 2, "medium": 2}

        # Most severe anomaly (ID 2 with critical severity & z=3.8)
        assert resp.most_severe_anomaly is not None
        assert resp.most_severe_anomaly.id == 2
        assert resp.most_severe_anomaly.severity == "critical"
        assert resp.most_severe_anomaly.z_score == 3.8

        # Most recent anomaly (ID 5 with base timestamp)
        assert resp.most_recent_anomaly is not None
        assert resp.most_recent_anomaly.id == 5
        assert resp.most_recent_anomaly.metric == "humidity"

        # Summary check
        assert "Mumbai has recorded 5 environmental anomaly event(s)" in resp.summary
        assert "PM2.5 (3 event(s))" in resp.summary
        assert "CRITICAL PM25" in resp.summary


# ===========================================================================
# 3. Anomaly Insights API Endpoint Unit Tests
# ===========================================================================

class TestAnomalyInsightsEndpoint:

    @patch("app.routes.anomalies.AnomalyInsightsService")
    def test_get_insights_endpoint_success(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.get_location_insights.return_value = AnomalyInsightsResponse(
            location="Nashik",
            has_anomalies=True,
            total_anomalies=2,
            frequency_by_metric={"pm25": 2},
            frequency_by_severity={"critical": 1, "high": 1},
            most_frequently_anomalous_metric="pm25",
            most_severe_anomaly=StoredAnomalyRecord(
                id=1,
                location_name="Nashik",
                country="India",
                metric="pm25",
                unit="µg/m³",
                timestamp=datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc),
                observed_value=150.0,
                baseline=20.0,
                deviation=130.0,
                z_score=3.5,
                severity="critical",
                message="PM2.5 extreme spike",
                created_at=datetime(2026, 8, 1, 10, 5, tzinfo=timezone.utc),
            ),
            most_recent_anomaly=None,
            trend="increasing",
            summary="Nashik has recorded 2 environmental anomaly event(s).",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/anomalies/nashik/insights?limit=50")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_anomalies"] is True
        assert data["total_anomalies"] == 2
        assert data["frequency_by_metric"]["pm25"] == 2
        assert data["most_frequently_anomalous_metric"] == "pm25"
        assert data["most_severe_anomaly"]["severity"] == "critical"
        assert data["trend"] == "increasing"

    def test_get_insights_unknown_location_returns_404(self, client):
        response = client.get("/api/v1/anomalies/unknown_place_city/insights")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_insights_invalid_limit_returns_400(self, client):
        resp_low = client.get("/api/v1/anomalies/nashik/insights?limit=0")
        assert resp_low.status_code == 400
        assert "limit must be between 1 and 100" in resp_low.json()["detail"].lower()

        resp_high = client.get("/api/v1/anomalies/nashik/insights?limit=101")
        assert resp_high.status_code == 400
        assert "limit must be between 1 and 100" in resp_high.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_get_insights_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        with patch("app.routes.anomalies.AnomalyInsightsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_location_insights.return_value = AnomalyInsightsResponse(
                location="Delhi",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                most_frequently_anomalous_metric=None,
                most_severe_anomaly=None,
                most_recent_anomaly=None,
                trend="stable",
                summary="Clean readings.",
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/anomalies/delhi/insights")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
