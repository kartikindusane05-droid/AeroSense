"""
backend/tests/test_anomalies.py
---------------------------------
Unit tests for Phase 4A — Environmental Anomaly Detection Foundation.
Tests cover:
- Severity classification logic (low, medium, high, critical)
- AnomalyDetectionService calculations (mean, std dev, z-score)
- Zero standard deviation / uniform data handling
- Insufficient historical data (< 3 readings) and empty data handling
- Metric filtering (PM2.5, PM10, AQI, Temperature, Humidity)
- Invalid metric and threshold validation
- GET /api/v1/anomalies/{location} endpoint status codes & schema responses
- 404 for unknown location, 400 for invalid query parameters
- Zero OpenWeather external API calls
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_reading import EnvironmentalReading
from app.schemas.anomalies import AnomalyRecord, AnomalyResponse, MetricAnomalySummary
from app.services.anomalies import (
    ANOMALY_METRICS,
    DEFAULT_Z_SCORE_THRESHOLD,
    MIN_OBSERVATIONS_FOR_ANOMALY,
    AnomalyDetectionService,
    determine_severity,
)


@pytest.fixture
def client():
    return TestClient(app)


def _make_mock_reading(
    timestamp: datetime,
    pm25: float = 20.0,
    pm10: float = 35.0,
    aqi: int = 2,
    temperature: float = 25.0,
    humidity: float = 50.0,
    location_name: str = "Nashik",
) -> EnvironmentalReading:
    """Helper to construct mock EnvironmentalReading model instances."""
    r = MagicMock(spec=EnvironmentalReading)
    r.timestamp = timestamp
    r.location_name = location_name
    r.country = "India"
    r.latitude = 20.0059
    r.longitude = 73.7898
    r.pm25 = pm25
    r.pm10 = pm10
    r.aqi = aqi
    r.temperature = temperature
    r.humidity = humidity
    return r


# ===========================================================================
# 1. Severity Classifier Unit Tests
# ===========================================================================

class TestSeverityClassifier:

    def test_severity_critical_positive(self):
        assert determine_severity(3.0) == "critical"
        assert determine_severity(4.5) == "critical"

    def test_severity_critical_negative(self):
        assert determine_severity(-3.1) == "critical"

    def test_severity_high_positive(self):
        assert determine_severity(2.5) == "high"
        assert determine_severity(2.99) == "high"

    def test_severity_high_negative(self):
        assert determine_severity(-2.6) == "high"

    def test_severity_medium_positive(self):
        assert determine_severity(2.0) == "medium"
        assert determine_severity(2.49) == "medium"

    def test_severity_medium_negative(self):
        assert determine_severity(-2.1) == "medium"

    def test_severity_low(self):
        assert determine_severity(1.9) == "low"
        assert determine_severity(-1.2) == "low"
        assert determine_severity(0.0) == "low"


# ===========================================================================
# 2. AnomalyDetectionService Unit Tests
# ===========================================================================

class TestAnomalyDetectionService:

    def test_service_unsupported_metric_raises_value_error(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        with pytest.raises(ValueError, match="Unsupported metric 'invalid_key'"):
            service.detect_anomalies("Nashik", metric="invalid_key")

    def test_service_non_positive_threshold_raises_value_error(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        with pytest.raises(ValueError, match="must be a positive number"):
            service.detect_anomalies("Nashik", threshold=0.0)

        with pytest.raises(ValueError, match="must be a positive number"):
            service.detect_anomalies("Nashik", threshold=-1.5)

    def test_service_empty_readings_returns_has_data_false(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        service.repository.get_recent_readings = MagicMock(return_value=[])

        resp = service.detect_anomalies("Nashik")
        assert resp.location == "Nashik"
        assert resp.has_data is False
        assert resp.reading_count == 0
        assert resp.anomaly_count == 0
        assert resp.anomalies == []
        assert "No historical environmental data" in resp.message

    def test_service_insufficient_readings_returns_has_data_false(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)
        # 2 readings (< MIN_OBSERVATIONS_FOR_ANOMALY=3)
        readings = [
            _make_mock_reading(t, pm25=20.0),
            _make_mock_reading(t - timedelta(hours=1), pm25=22.0),
        ]
        service.repository.get_recent_readings = MagicMock(return_value=readings)

        resp = service.detect_anomalies("Nashik")
        assert resp.location == "Nashik"
        assert resp.has_data is False
        assert resp.reading_count == 2
        assert resp.anomaly_count == 0
        assert resp.anomalies == []
        assert "Insufficient historical data" in resp.message

    def test_service_zero_variance_detects_zero_anomalies(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)
        # All identical values -> std_dev = 0
        readings = [
            _make_mock_reading(t - timedelta(hours=i), pm25=25.0, pm10=40.0, aqi=2, temperature=22.0, humidity=50.0)
            for i in range(5)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=readings)

        resp = service.detect_anomalies("Nashik")
        assert resp.has_data is True
        assert resp.reading_count == 5
        assert resp.anomaly_count == 0
        assert resp.anomalies == []
        assert resp.metric_summaries["pm25"].std_dev == 0.0
        assert resp.metric_summaries["pm25"].anomalies_detected == 0

    def test_service_detects_pm25_spike_anomaly(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)

        # Baseline: 10 readings at pm25 ~ 15.0, 1 extreme spike at pm25 = 150.0
        readings = [
            _make_mock_reading(t - timedelta(hours=0), pm25=150.0, pm10=50.0, aqi=4, temperature=25.0, humidity=50.0)
        ]
        for i in range(1, 10):
            readings.append(
                _make_mock_reading(
                    t - timedelta(hours=i), pm25=15.0, pm10=50.0, aqi=1, temperature=25.0, humidity=50.0
                )
            )

        service.repository.get_recent_readings = MagicMock(return_value=readings)

        resp = service.detect_anomalies("Nashik", metric="pm25", threshold=2.0)

        assert resp.has_data is True
        assert resp.reading_count == 10
        assert resp.anomaly_count >= 1
        assert "pm25" in resp.metric_summaries
        pm25_summary = resp.metric_summaries["pm25"]
        assert pm25_summary.sample_size == 10
        assert pm25_summary.anomalies_detected >= 1

        top_anomaly = resp.anomalies[0]
        assert top_anomaly.metric == "pm25"
        assert top_anomaly.observed_value == 150.0
        assert top_anomaly.z_score >= 2.0
        assert top_anomaly.severity in ["critical", "high", "medium"]
        assert "PM2.5 spike" in top_anomaly.message

    def test_service_detects_temperature_drop_anomaly(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)

        # Baseline: normal temp around 30.0 °C, one sudden drop to 2.0 °C
        readings = [
            _make_mock_reading(t, temperature=2.0)
        ]
        for i in range(1, 8):
            readings.append(
                _make_mock_reading(t - timedelta(hours=i), temperature=30.0)
            )

        service.repository.get_recent_readings = MagicMock(return_value=readings)

        resp = service.detect_anomalies("Pune", metric="temperature", threshold=2.0)

        assert resp.has_data is True
        assert resp.anomaly_count >= 1
        drop_anomaly = resp.anomalies[0]
        assert drop_anomaly.metric == "temperature"
        assert drop_anomaly.observed_value == 2.0
        assert drop_anomaly.z_score < 0  # negative z-score for drop
        assert "Temperature drop" in drop_anomaly.message

    def test_service_all_metrics_evaluated_when_metric_none(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)

        readings = [
            _make_mock_reading(t - timedelta(hours=i), pm25=20.0 + i, pm10=30.0 + i, aqi=1, temperature=25.0, humidity=60.0)
            for i in range(5)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=readings)

        resp = service.detect_anomalies("Mumbai", metric=None)
        assert resp.has_data is True
        assert set(resp.metric_summaries.keys()) == {"pm25", "pm10", "aqi", "temperature", "humidity"}


# ===========================================================================
# 3. Anomaly API Endpoint Unit Tests (GET /api/v1/anomalies/{location})
# ===========================================================================

class TestAnomaliesEndpoint:

    @patch("app.routes.anomalies.AnomalyDetectionService")
    def test_get_anomalies_success_200(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.detect_anomalies.return_value = AnomalyResponse(
            location="Nashik",
            has_data=True,
            reading_count=20,
            anomaly_count=1,
            threshold_z=2.0,
            anomalies=[
                AnomalyRecord(
                    metric="pm25",
                    unit="µg/m³",
                    timestamp=datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc),
                    observed_value=95.0,
                    baseline=20.0,
                    deviation=75.0,
                    z_score=3.2,
                    severity="critical",
                    message="PM2.5 spike: observed 95.0 µg/m³ vs baseline mean 20.0 µg/m³ (z-score: +3.20, severity: critical).",
                )
            ],
            metric_summaries={
                "pm25": MetricAnomalySummary(
                    metric="pm25",
                    unit="µg/m³",
                    sample_size=20,
                    mean=20.0,
                    std_dev=23.4,
                    anomalies_detected=1,
                )
            },
            message="Successfully analyzed 20 historical readings.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/anomalies/nashik?limit=20&threshold=2.0")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["reading_count"] == 20
        assert data["anomaly_count"] == 1
        assert len(data["anomalies"]) == 1
        assert data["anomalies"][0]["metric"] == "pm25"
        assert data["anomalies"][0]["severity"] == "critical"
        assert data["anomalies"][0]["observed_value"] == 95.0

    @patch("app.routes.anomalies.AnomalyDetectionService")
    def test_get_anomalies_metric_filter_query_param(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.detect_anomalies.return_value = AnomalyResponse(
            location="Mumbai",
            has_data=True,
            reading_count=10,
            anomaly_count=0,
            threshold_z=2.5,
            anomalies=[],
            metric_summaries={},
            message="No anomalies detected.",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/anomalies/mumbai?metric=temperature&threshold=2.5&limit=30")

        assert response.status_code == 200
        mock_service.detect_anomalies.assert_called_once_with(
            location_name="Mumbai",
            metric="temperature",
            limit=30,
            threshold=2.5,
        )

    def test_get_anomalies_unknown_location_returns_404(self, client):
        response = client.get("/api/v1/anomalies/atlantis_city")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_anomalies_invalid_metric_returns_400(self, client):
        response = client.get("/api/v1/anomalies/nashik?metric=unsupported_pollutant")
        assert response.status_code == 400
        assert "unsupported metric" in response.json()["detail"].lower()

    def test_get_anomalies_invalid_limit_low_returns_400(self, client):
        response = client.get("/api/v1/anomalies/nashik?limit=0")
        assert response.status_code == 400
        assert "limit must be between 1 and 100" in response.json()["detail"].lower()

    def test_get_anomalies_invalid_limit_high_returns_400(self, client):
        response = client.get("/api/v1/anomalies/nashik?limit=101")
        assert response.status_code == 400
        assert "limit must be between 1 and 100" in response.json()["detail"].lower()

    def test_get_anomalies_invalid_threshold_returns_400(self, client):
        response = client.get("/api/v1/anomalies/nashik?threshold=0")
        assert response.status_code == 400
        assert "threshold must be a positive number" in response.json()["detail"].lower()

        resp_neg = client.get("/api/v1/anomalies/nashik?threshold=-2.0")
        assert resp_neg.status_code == 400

    @patch("app.routes.anomalies.AnomalyDetectionService")
    def test_get_anomalies_insufficient_data_returns_200_with_flag(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.detect_anomalies.return_value = AnomalyResponse(
            location="Pune",
            has_data=False,
            reading_count=1,
            anomaly_count=0,
            threshold_z=2.0,
            anomalies=[],
            metric_summaries={},
            message="Insufficient historical data for anomaly detection: 1 reading(s) found (at least 3 required).",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/anomalies/pune")
        assert response.status_code == 200
        data = response.json()
        assert data["has_data"] is False
        assert data["anomaly_count"] == 0
        assert "insufficient" in data["message"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_anomalies_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        with patch("app.routes.anomalies.AnomalyDetectionService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.detect_anomalies.return_value = AnomalyResponse(
                location="Delhi",
                has_data=True,
                reading_count=10,
                anomaly_count=0,
                threshold_z=2.0,
                anomalies=[],
                metric_summaries={},
                message="Clean readings.",
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/anomalies/delhi")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
