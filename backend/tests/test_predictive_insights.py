"""
backend/tests/test_predictive_insights.py
-------------------------------------------
Unit tests for Phase 4E — Predictive Environmental Intelligence.
Tests cover:
- Graceful empty-state handling for locations with 0 readings
- Condition determination: worsening, improving, stable
- Primary risk identification & severity levels (critical, high, moderate, low)
- Outlook narrative and recommendation generation
- API endpoint GET /api/v1/predictive-insights/{location} (200 OK, 404 Not Found)
- Zero external OpenWeather API calls
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_reading import EnvironmentalReading
from app.schemas.anomalies import AnomalyInsightsResponse, StoredAnomalyRecord
from app.schemas.forecast import ForecastDataPoint, ForecastResponse
from app.schemas.predictive_insights import PredictiveInsightsResponse
from app.services.predictive_insights import PredictiveInsightsService


@pytest.fixture
def client():
    return TestClient(app)


def _make_reading(
    reading_id: int = 1,
    location_name: str = "Nashik",
    pm25: float = 25.0,
    temperature: float = 28.0,
    aqi: int = 1,
    humidity: float = 50.0,
) -> EnvironmentalReading:
    return EnvironmentalReading(
        id=reading_id,
        location_name=location_name,
        country="India",
        latitude=20.0059,
        longitude=73.7898,
        timestamp=datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc),
        pm25=pm25,
        pm10=45.0,
        no2=10.0,
        o3=15.0,
        co=200.0,
        so2=5.0,
        aqi=aqi,
        temperature=temperature,
        humidity=humidity,
        wind_speed=3.0,
        pressure=1012.0,
    )


# ===========================================================================
# 1. PredictiveInsightsService Unit Tests
# ===========================================================================

class TestPredictiveInsightsService:

    def test_empty_state_when_no_readings(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        service._reading_repo.get_latest_reading = MagicMock(return_value=None)

        resp = service.get_predictive_insights("Nashik")

        assert isinstance(resp, PredictiveInsightsResponse)
        assert resp.has_data is False
        assert resp.overall_condition == "stable"
        assert resp.primary_risk is None
        assert resp.risk_severity == "low"
        assert resp.latest_reading is None
        assert "No historical environmental data" in resp.outlook
        assert "Collect initial" in resp.recommendation

    def test_worsening_condition_from_rising_pm25(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=20.0, temperature=25.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        # No anomalies
        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                trend="stable",
                summary="Clean baseline.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Nashik",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=10,
                method="linear_ols",
                forecast=[
                    ForecastDataPoint(
                        timestamp=datetime(2026, 8, 17, 13, 0, tzinfo=timezone.utc),
                        predicted_value=35.0 if metric == "pm25" else 25.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                    )
                ],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.has_data is True
        assert resp.overall_condition == "worsening"
        assert "pm25" in resp.forecast_summary
        assert resp.forecast_summary["pm25"].trend == "increasing"

    def test_improving_condition_from_falling_pm25(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=50.0, temperature=25.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                trend="stable",
                summary="Clean baseline.",
            )
        )

        # Falling PM2.5 forecast: 50 -> 20
        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Nashik",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=10,
                method="linear_ols",
                forecast=[
                    ForecastDataPoint(
                        timestamp=datetime(2026, 8, 17, 13, 0, tzinfo=timezone.utc),
                        predicted_value=20.0 if metric == "pm25" else 25.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                    )
                ],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.has_data is True
        assert resp.overall_condition == "improving"
        assert resp.forecast_summary["pm25"].trend == "decreasing"

    def test_critical_risk_from_critical_anomaly(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=20.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        critical_record = StoredAnomalyRecord(
            id=1,
            location_name="Nashik",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc),
            observed_value=180.0,
            baseline=20.0,
            deviation=160.0,
            z_score=3.8,
            severity="critical",
            message="Critical spike",
            created_at=datetime(2026, 8, 17, 12, 5, tzinfo=timezone.utc),
        )

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=True,
                total_anomalies=1,
                frequency_by_metric={"pm25": 1},
                frequency_by_severity={"critical": 1},
                most_frequently_anomalous_metric="pm25",
                most_severe_anomaly=critical_record,
                most_recent_anomaly=critical_record,
                trend="increasing",
                summary="Critical anomaly detected.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            return_value=ForecastResponse(
                location="Nashik",
                metric="pm25",
                unit="µg/m³",
                has_data=False,
                horizon=6,
                data_points_used=1,
                method="linear_ols",
                forecast=[],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.has_data is True
        assert resp.risk_severity == "critical"
        assert "Critical" in resp.primary_risk
        assert "High environmental hazard" in resp.recommendation

    def test_severe_pm25_spike_risk(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=130.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                trend="stable",
                summary="Clean baseline.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            return_value=ForecastResponse(
                location="Nashik",
                metric="pm25",
                unit="µg/m³",
                has_data=False,
                horizon=6,
                data_points_used=1,
                method="linear_ols",
                forecast=[],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.risk_severity == "critical"
        assert resp.primary_risk == "Severe PM2.5 Pollution Spike"

    def test_extreme_heat_risk(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=15.0, temperature=41.5)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                trend="stable",
                summary="Clean baseline.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            return_value=ForecastResponse(
                location="Nashik",
                metric="pm25",
                unit="µg/m³",
                has_data=False,
                horizon=6,
                data_points_used=1,
                method="linear_ols",
                forecast=[],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.risk_severity == "high"
        assert resp.primary_risk == "Extreme Heat Risk"

    def test_low_risk_clean_conditions(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        reading = _make_reading(pm25=12.0, temperature=24.0, aqi=1)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                trend="stable",
                summary="Clean baseline.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Nashik",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=10,
                method="linear_ols",
                forecast=[
                    ForecastDataPoint(
                        timestamp=datetime(2026, 8, 17, 13, 0, tzinfo=timezone.utc),
                        predicted_value=12.5 if metric == "pm25" else 24.2,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                    )
                ],
            )
        )

        resp = service.get_predictive_insights("Nashik")

        assert resp.overall_condition == "stable"
        assert resp.risk_severity == "low"
        assert resp.primary_risk == "Low Atmospheric Risk"
        assert "Optimal Conditions" in resp.recommendation


# ===========================================================================
# 2. Predictive Insights API Endpoint Tests
# ===========================================================================

class TestPredictiveInsightsEndpoint:

    @patch("app.routes.predictive_insights.PredictiveInsightsService")
    def test_endpoint_success_200(self, mock_service_cls, client):
        mock_service = MagicMock()
        mock_service.get_predictive_insights.return_value = PredictiveInsightsResponse(
            location="Nashik",
            has_data=True,
            generated_at=datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc),
            overall_condition="stable",
            primary_risk="Low Atmospheric Risk",
            risk_severity="low",
            outlook="Atmospheric outlook for Nashik is stable.",
            recommendation="Optimal conditions.",
            latest_reading=None,
            forecast_summary={},
            anomaly_summary=None,
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/predictive-insights/nashik")
        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["overall_condition"] == "stable"
        assert data["primary_risk"] == "Low Atmospheric Risk"
        assert data["risk_severity"] == "low"
        assert "outlook" in data
        assert "recommendation" in data

    def test_endpoint_unknown_location_returns_404(self, client):
        response = client.get("/api/v1/predictive-insights/unknown_place_xyz")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_endpoint_makes_zero_openweather_calls(self, mock_weather, mock_aq, client):
        with patch("app.routes.predictive_insights.PredictiveInsightsService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_predictive_insights.return_value = PredictiveInsightsResponse(
                location="Delhi",
                has_data=False,
                generated_at=datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc),
                overall_condition="stable",
                primary_risk=None,
                risk_severity="low",
                outlook="No historical data.",
                recommendation="Collect data.",
                latest_reading=None,
                forecast_summary={},
                anomaly_summary=None,
            )
            mock_service_cls.return_value = mock_service
            client.get("/api/v1/predictive-insights/delhi")
            mock_weather.assert_not_called()
            mock_aq.assert_not_called()
