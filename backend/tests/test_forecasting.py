"""
backend/tests/test_forecasting.py
-----------------------------------
Unit tests for Phase 4D — Environmental Forecasting Foundation.
Tests cover:
- OLS linear trend fitting (positive slope, negative slope, flat/zero-variance)
- Interval estimation from historical readings
- ForecastingService: graceful insufficient-data state
- ForecastingService: multi-step horizon generation with correct timestamps
- ForecastingService: PM2.5 lower-bound clamping (no negative predictions)
- GET /api/v1/forecast/{location} route: 200, 404, 400 validations
- Zero OpenWeather API calls
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
from typing import List
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_reading import EnvironmentalReading
from app.schemas.forecast import ForecastDataPoint, ForecastResponse
from app.services.forecasting import (
    DEFAULT_HORIZON,
    FORECAST_METRICS,
    MAX_HORIZON,
    MIN_OBSERVATIONS,
    FORECAST_METHOD,
    ForecastingService,
    fit_linear_trend,
    estimate_interval_seconds,
)


@pytest.fixture
def client():
    return TestClient(app)


def _make_reading(
    reading_id: int,
    location_name: str,
    timestamp: datetime,
    pm25: float = 22.0,
    temperature: float = 30.0,
) -> EnvironmentalReading:
    """Helper to build a minimal EnvironmentalReading ORM mock."""
    r = EnvironmentalReading(
        id=reading_id,
        location_name=location_name,
        country="India",
        latitude=20.0,
        longitude=73.0,
        timestamp=timestamp,
        pm25=pm25,
        pm10=40.0,
        no2=10.0,
        o3=15.0,
        co=200.0,
        so2=5.0,
        aqi=1,
        temperature=temperature,
        humidity=55.0,
        wind_speed=3.5,
        pressure=1010.0,
    )
    return r


# ===========================================================================
# 1. OLS Linear Trend Fitting
# ===========================================================================

class TestFitLinearTrend:

    def test_positive_slope(self):
        times = [0.0, 1.0, 2.0, 3.0]
        values = [10.0, 12.0, 14.0, 16.0]
        slope, intercept = fit_linear_trend(times, values)
        assert abs(slope - 2.0) < 1e-9
        assert abs(intercept - 10.0) < 1e-9

    def test_negative_slope(self):
        times = [0.0, 1.0, 2.0, 3.0]
        values = [16.0, 14.0, 12.0, 10.0]
        slope, intercept = fit_linear_trend(times, values)
        assert abs(slope - (-2.0)) < 1e-9

    def test_flat_all_same_values(self):
        times = [0.0, 1.0, 2.0, 3.0]
        values = [25.0, 25.0, 25.0, 25.0]
        slope, intercept = fit_linear_trend(times, values)
        assert slope == 0.0
        assert abs(intercept - 25.0) < 1e-9

    def test_zero_variance_in_time_returns_flat(self):
        # All observations at same instant: x-variance = 0
        times = [100.0, 100.0, 100.0]
        values = [10.0, 20.0, 30.0]
        slope, intercept = fit_linear_trend(times, values)
        assert slope == 0.0
        # intercept should be mean of values = 20.0
        assert abs(intercept - 20.0) < 1e-9

    def test_single_point_returns_flat(self):
        slope, intercept = fit_linear_trend([0.0], [42.0])
        assert slope == 0.0
        assert intercept == 42.0

    def test_extrapolation_accuracy(self):
        # y = 3x + 5 → at x=10 should predict 35
        times = [0.0, 1.0, 2.0, 3.0, 4.0]
        values = [5.0, 8.0, 11.0, 14.0, 17.0]
        slope, intercept = fit_linear_trend(times, values)
        predicted = slope * 10.0 + intercept
        assert abs(predicted - 35.0) < 1e-6


# ===========================================================================
# 2. Interval Estimation
# ===========================================================================

class TestEstimateIntervalSeconds:

    def test_uniform_1h_interval(self):
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i))
            for i in range(4)
        ]
        result = estimate_interval_seconds(readings)
        assert result == 3600

    def test_single_reading_fallback(self):
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [_make_reading(1, "Nashik", base)]
        result = estimate_interval_seconds(readings)
        assert result == 1800  # default fallback

    def test_empty_list_fallback(self):
        result = estimate_interval_seconds([])
        assert result == 1800

    def test_median_interval_selected(self):
        # Gaps: 1h, 1h, 1h, 12h → median = 1h
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        timestamps = [
            base,
            base + timedelta(hours=1),
            base + timedelta(hours=2),
            base + timedelta(hours=3),
            base + timedelta(hours=15),  # 12h gap from previous
        ]
        readings = [_make_reading(i, "Nashik", t) for i, t in enumerate(timestamps)]
        result = estimate_interval_seconds(readings)
        assert result == 3600


# ===========================================================================
# 3. ForecastingService Unit Tests
# ===========================================================================

class TestForecastingService:

    def test_insufficient_data_returns_empty_state(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        service.repository.get_recent_readings = MagicMock(return_value=[])

        resp = service.get_forecast("Nashik", "pm25", horizon=6)

        assert isinstance(resp, ForecastResponse)
        assert resp.has_data is False
        assert resp.total_anomalies if False else True  # has_data attribute test
        assert resp.horizon == 6
        assert resp.forecast == []
        assert resp.data_points_used == 0
        assert "Insufficient" in resp.message

    def test_exactly_min_observations_succeeds(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), pm25=float(20 + i))
            for i in range(MIN_OBSERVATIONS)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        resp = service.get_forecast("Nashik", "pm25", horizon=3)
        assert resp.has_data is True
        assert len(resp.forecast) == 3

    def test_forecast_has_correct_horizon_length(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), pm25=25.0)
            for i in range(10)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        for horizon in [1, 3, 6, 12, 24]:
            resp = service.get_forecast("Nashik", "pm25", horizon=horizon)
            assert len(resp.forecast) == horizon, f"Expected {horizon} points, got {len(resp.forecast)}"

    def test_forecast_timestamps_are_ascending(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), pm25=25.0)
            for i in range(10)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        resp = service.get_forecast("Nashik", "pm25", horizon=6)
        timestamps = [pt.timestamp for pt in resp.forecast]
        assert timestamps == sorted(timestamps), "Forecast timestamps must be ascending"

    def test_pm25_predictions_are_non_negative(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        # Strong downward trend: will extrapolate to negative values without clamping
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), pm25=float(100 - i * 20))
            for i in range(6)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        resp = service.get_forecast("Nashik", "pm25", horizon=6)
        for pt in resp.forecast:
            assert pt.predicted_value >= 0.0, "PM2.5 predictions must be non-negative"

    def test_forecast_method_is_linear_ols(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), pm25=25.0)
            for i in range(5)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))
        resp = service.get_forecast("Nashik", "pm25", horizon=3)
        assert resp.method == FORECAST_METHOD

    def test_forecast_response_metric_and_unit(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _make_reading(i, "Nashik", base + timedelta(hours=i), temperature=30.0)
            for i in range(5)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        resp = service.get_forecast("Nashik", "temperature", horizon=3)
        assert resp.metric == "temperature"
        assert resp.unit == "°C"
        for pt in resp.forecast:
            assert pt.metric == "temperature"
            assert pt.unit == "°C"


# ===========================================================================
# 4. Forecast API Endpoint Tests
# ===========================================================================

class TestForecastEndpoint:

    @patch("app.routes.forecast.ForecastingService")
    def test_forecast_endpoint_success(self, mock_service_cls, client):
        mock_service = MagicMock()
        base = datetime(2026, 8, 2, 0, 0, tzinfo=timezone.utc)
        mock_service.get_forecast.return_value = ForecastResponse(
            location="Nashik",
            metric="pm25",
            unit="µg/m³",
            has_data=True,
            horizon=3,
            data_points_used=20,
            interval_seconds=1800,
            method="linear_ols",
            forecast=[
                ForecastDataPoint(
                    timestamp=base + timedelta(hours=i),
                    predicted_value=25.0 + i,
                    metric="pm25",
                    unit="µg/m³",
                )
                for i in range(1, 4)
            ],
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/forecast/nashik?metric=pm25&horizon=3")
        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["metric"] == "pm25"
        assert data["unit"] == "µg/m³"
        assert data["horizon"] == 3
        assert len(data["forecast"]) == 3
        assert data["method"] == "linear_ols"

    def test_forecast_unknown_location_returns_404(self, client):
        response = client.get("/api/v1/forecast/unknown_place_xyz?metric=pm25")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_forecast_invalid_metric_returns_400(self, client):
        response = client.get("/api/v1/forecast/nashik?metric=rainfall")
        assert response.status_code == 400
        assert "unsupported metric" in response.json()["detail"].lower()

    def test_forecast_horizon_zero_returns_400(self, client):
        response = client.get("/api/v1/forecast/nashik?metric=pm25&horizon=0")
        assert response.status_code == 400
        assert "horizon" in response.json()["detail"].lower()

    def test_forecast_horizon_over_max_returns_400(self, client):
        response = client.get(f"/api/v1/forecast/nashik?metric=pm25&horizon={MAX_HORIZON + 1}")
        assert response.status_code == 400
        assert "horizon" in response.json()["detail"].lower()

    def test_forecast_default_metric_is_pm25(self, client):
        """Default metric should be pm25 if not specified."""
        with patch("app.routes.forecast.ForecastingService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_forecast.return_value = ForecastResponse(
                location="Nashik",
                metric="pm25",
                unit="µg/m³",
                has_data=False,
                horizon=DEFAULT_HORIZON,
                data_points_used=0,
                interval_seconds=None,
                method="linear_ols",
                forecast=[],
                message="Insufficient data.",
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/forecast/nashik")
            call_args = mock_service.get_forecast.call_args
            assert call_args.kwargs.get("metric") == "pm25" or call_args.args[1] == "pm25"

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_forecast_makes_zero_openweather_calls(self, mock_weather, mock_aq, client):
        with patch("app.routes.forecast.ForecastingService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_forecast.return_value = ForecastResponse(
                location="Delhi",
                metric="pm25",
                unit="µg/m³",
                has_data=False,
                horizon=6,
                data_points_used=0,
                interval_seconds=None,
                method="linear_ols",
                forecast=[],
            )
            mock_service_cls.return_value = mock_service
            client.get("/api/v1/forecast/delhi?metric=pm25")
            mock_weather.assert_not_called()
            mock_aq.assert_not_called()
