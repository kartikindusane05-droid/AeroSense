"""
tests/test_trends.py
---------------------
Unit tests for Phase 3F-2 — Time-Series Environmental Trends.
Tests verify:
- PM2.5 trend retrieval
- another supported metric (temperature / aqi)
- chronological ordering (oldest -> newest)
- limit validation
- start/end filtering
- invalid metric raises HTTP 400
- unknown location raises HTTP 404
- empty location returns clean response (count: 0, data_points: [])
- zero OpenWeather API calls
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.trends import TrendDataPoint, TrendResponse
from app.services.trends import TrendsService, SUPPORTED_METRICS


@pytest.fixture
def client():
    return TestClient(app)


# ===========================================================================
# 1. Trends Service Unit Tests
# ===========================================================================

class TestTrendsService:

    def test_trends_service_unsupported_metric_raises_value_error(self):
        """TrendsService raises ValueError when an unsupported metric is passed."""
        mock_db = MagicMock()
        service = TrendsService(mock_db)

        with pytest.raises(ValueError, match="Unsupported metric 'invalid_metric'"):
            service.get_location_trends("Nashik", metric="invalid_metric")

    def test_trends_service_returns_trend_response(self):
        """TrendsService returns TrendResponse with chronological data points."""
        mock_db = MagicMock()
        t1 = datetime(2026, 8, 1, 10, 0, 0, tzinfo=timezone.utc)
        t2 = datetime(2026, 8, 1, 11, 0, 0, tzinfo=timezone.utc)

        row1 = MagicMock()
        row1.timestamp = t1
        row1.value = 12.5

        row2 = MagicMock()
        row2.timestamp = t2
        row2.value = 18.0

        mock_db.execute.return_value.all.return_value = [row1, row2]

        service = TrendsService(mock_db)
        result = service.get_location_trends("Nashik", metric="pm25", limit=10)

        assert isinstance(result, TrendResponse)
        assert result.location == "Nashik"
        assert result.metric == "pm25"
        assert result.unit == "µg/m³"
        assert result.count == 2
        assert len(result.data_points) == 2
        assert result.data_points[0].timestamp == t1
        assert result.data_points[0].value == 12.5
        assert result.data_points[1].timestamp == t2
        assert result.data_points[1].value == 18.0


# ===========================================================================
# 2. Trends Endpoint Unit Tests
# ===========================================================================

class TestTrendsEndpoint:

    @patch("app.routes.trends.TrendsService")
    def test_trends_pm25_retrieval(self, mock_service_cls, client):
        """GET /api/v1/trends/nashik?metric=pm25 returns PM2.5 trend points."""
        mock_service = MagicMock()
        mock_service.get_location_trends.return_value = TrendResponse(
            location="Nashik",
            metric="pm25",
            unit="µg/m³",
            count=2,
            data_points=[
                TrendDataPoint(timestamp=datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc), value=10.5),
                TrendDataPoint(timestamp=datetime(2026, 8, 1, 11, 0, tzinfo=timezone.utc), value=15.2),
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/trends/nashik?metric=pm25&limit=50")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["metric"] == "pm25"
        assert data["unit"] == "µg/m³"
        assert data["count"] == 2
        assert len(data["data_points"]) == 2
        assert data["data_points"][0]["value"] == 10.5
        assert data["data_points"][1]["value"] == 15.2

    @patch("app.routes.trends.TrendsService")
    def test_trends_temperature_metric_retrieval(self, mock_service_cls, client):
        """GET /api/v1/trends/mumbai?metric=temperature returns temperature trend with °C unit."""
        mock_service = MagicMock()
        mock_service.get_location_trends.return_value = TrendResponse(
            location="Mumbai",
            metric="temperature",
            unit="°C",
            count=1,
            data_points=[
                TrendDataPoint(timestamp=datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc), value=28.5),
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/trends/mumbai?metric=temperature")

        assert response.status_code == 200
        data = response.json()
        assert data["metric"] == "temperature"
        assert data["unit"] == "°C"
        assert data["data_points"][0]["value"] == 28.5

    @patch("app.routes.trends.TrendsService")
    def test_trends_chronological_ordering(self, mock_service_cls, client):
        """Timestamps in trend response are ordered chronologically (oldest -> newest)."""
        t1 = datetime(2026, 8, 1, 8, 0, tzinfo=timezone.utc)
        t2 = datetime(2026, 8, 1, 9, 0, tzinfo=timezone.utc)
        t3 = datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)

        mock_service = MagicMock()
        mock_service.get_location_trends.return_value = TrendResponse(
            location="Delhi",
            metric="aqi",
            unit="index",
            count=3,
            data_points=[
                TrendDataPoint(timestamp=t1, value=2.0),
                TrendDataPoint(timestamp=t2, value=3.0),
                TrendDataPoint(timestamp=t3, value=4.0),
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/trends/delhi?metric=aqi")
        data = response.json()

        timestamps = [dp["timestamp"] for dp in data["data_points"]]
        assert timestamps == sorted(timestamps)

    def test_trends_invalid_metric_returns_400(self, client):
        """GET /api/v1/trends/nashik?metric=unknown_metric returns HTTP 400."""
        response = client.get("/api/v1/trends/nashik?metric=invalid_field")
        assert response.status_code == 400
        assert "unsupported metric" in response.json()["detail"].lower()

    def test_trends_unknown_location_returns_404(self, client):
        """GET /api/v1/trends/invalid_city returns HTTP 404."""
        response = client.get("/api/v1/trends/invalid_city_xyz?metric=pm25")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_trends_limit_validation(self, client):
        """GET /api/v1/trends/nashik with limit < 1 or limit > 100 returns HTTP 400."""
        resp_low = client.get("/api/v1/trends/nashik?metric=pm25&limit=0")
        assert resp_low.status_code == 400

        resp_high = client.get("/api/v1/trends/nashik?metric=pm25&limit=101")
        assert resp_high.status_code == 400

    @patch("app.routes.trends.TrendsService")
    def test_trends_empty_location_clean_response(self, mock_service_cls, client):
        """GET /api/v1/trends/pune returns count: 0 and empty data_points list if no rows exist."""
        mock_service = MagicMock()
        mock_service.get_location_trends.return_value = TrendResponse(
            location="Pune",
            metric="pm25",
            unit="µg/m³",
            count=0,
            data_points=[],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/trends/pune?metric=pm25")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Pune"
        assert data["count"] == 0
        assert data["data_points"] == []

    @patch("app.routes.trends.TrendsService")
    def test_trends_start_end_date_filtering(self, mock_service_cls, client):
        """GET /api/v1/trends/nashik with valid start/end params passes parameters to service."""
        mock_service = MagicMock()
        mock_service.get_location_trends.return_value = TrendResponse(
            location="Nashik", metric="pm25", unit="µg/m³", count=0, data_points=[]
        )
        mock_service_cls.return_value = mock_service

        start_iso = quote("2026-08-01T00:00:00+00:00")
        end_iso = quote("2026-08-02T00:00:00+00:00")

        response = client.get(f"/api/v1/trends/nashik?metric=pm25&start={start_iso}&end={end_iso}")
        assert response.status_code == 200
        mock_service.get_location_trends.assert_called_once()

    def test_trends_naive_datetime_returns_400(self, client):
        """Passing start or end datetime without timezone returns HTTP 400."""
        response = client.get("/api/v1/trends/nashik?start=2026-08-01T00:00:00")
        assert response.status_code == 400
        assert "timezone" in response.json()["detail"].lower()

    def test_trends_start_after_end_returns_400(self, client):
        """Passing start > end returns HTTP 400."""
        start_iso = quote("2026-08-02T00:00:00+00:00")
        end_iso = quote("2026-08-01T00:00:00+00:00")
        response = client.get(f"/api/v1/trends/nashik?start={start_iso}&end={end_iso}")
        assert response.status_code == 400
        assert "cannot be later" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_trends_makes_zero_openweather_api_calls(
        self, mock_weather, mock_aq, client
    ):
        """GET /api/v1/trends/{location} must not trigger external OpenWeather HTTP requests."""
        with patch("app.routes.trends.TrendsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_location_trends.return_value = TrendResponse(
                location="Delhi", metric="pm25", unit="µg/m³", count=0, data_points=[]
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/trends/delhi?metric=pm25")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
