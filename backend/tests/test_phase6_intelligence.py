"""
backend/tests/test_phase6_intelligence.py
-------------------------------------------
Unit tests for Phase 6 & Risk Model Semantics.
Tests cover:
1. Robust weighted linear regression with exponential recency decay
2. Forecast prediction intervals (95% CI) and confidence scores
3. Composite Environmental Risk Score (0-100) computation and breakdown
4. Risk category tiering (low, moderate, high, critical)
5. Low-pollution anomalies do NOT substantially increase health risk
6. Recent high-pollution anomalies increase health risk
7. Old anomalies have reduced influence due to recency decay
8. Backward compatibility across forecast and predictive intelligence schemas
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
import pytest

from app.models.environmental_reading import EnvironmentalReading
from app.schemas.anomalies import AnomalyInsightsResponse, StoredAnomalyRecord
from app.schemas.forecast import ForecastResponse, ForecastDataPoint
from app.schemas.predictive_insights import PredictiveInsightsResponse, EnvironmentalRiskScore
from app.services.forecasting import (
    ForecastingService,
    fit_linear_trend,
    fit_weighted_linear_trend,
    FORECAST_METHOD,
)
from app.services.predictive_insights import PredictiveInsightsService


def _build_reading(
    reading_id: int,
    location_name: str,
    timestamp: datetime,
    pm25: float = 25.0,
    pm10: float = 45.0,
    aqi: int = 1,
    temperature: float = 26.0,
    humidity: float = 50.0,
) -> EnvironmentalReading:
    return EnvironmentalReading(
        id=reading_id,
        location_name=location_name,
        country="India",
        latitude=20.0,
        longitude=73.0,
        timestamp=timestamp,
        pm25=pm25,
        pm10=pm10,
        no2=10.0,
        o3=15.0,
        co=200.0,
        so2=5.0,
        aqi=aqi,
        temperature=temperature,
        humidity=humidity,
        wind_speed=3.0,
        pressure=1010.0,
    )


# ===========================================================================
# 1. Weighted Regression & Uncertainty Unit Tests
# ===========================================================================

class TestWeightedRegression:

    def test_fit_weighted_linear_trend_linear_series(self):
        times = [0.0, 1800.0, 3600.0, 5400.0]
        values = [20.0, 24.0, 28.0, 32.0]
        slope, intercept, residual_se, mean_x, ss_xx = fit_weighted_linear_trend(times, values)
        expected_slope = (32.0 - 20.0) / 5400.0
        assert abs(slope - expected_slope) < 1e-4
        assert residual_se >= 0.0

    def test_recency_weighting_favors_recent_slope_change(self):
        times = [0.0, 1800.0, 3600.0, 5400.0, 7200.0, 9000.0]
        values = [10.0, 10.0, 10.0, 10.0, 20.0, 30.0]

        ols_slope, _ = fit_linear_trend(times, values)
        w_slope, _, _, _, _ = fit_weighted_linear_trend(times, values, half_life_ratio=0.3)

        assert w_slope > ols_slope

    def test_forecast_confidence_bounds_and_scores(self):
        mock_db = MagicMock()
        service = ForecastingService(mock_db)
        base = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)
        readings = [
            _build_reading(i, "Nashik", base + timedelta(minutes=30 * i), pm25=float(20 + i * 2))
            for i in range(12)
        ]
        service.repository.get_recent_readings = MagicMock(return_value=list(reversed(readings)))

        resp = service.get_forecast("Nashik", "pm25", horizon=6)
        assert resp.has_data is True
        assert resp.average_confidence is not None
        assert 0.0 <= resp.average_confidence <= 1.0

        for pt in resp.forecast:
            assert pt.confidence_score is not None
            assert 0.0 <= pt.confidence_score <= 1.0
            assert pt.lower_bound is not None
            assert pt.upper_bound is not None
            assert pt.lower_bound <= pt.upper_bound
            assert pt.lower_bound >= 0.0


# ===========================================================================
# 2. Environmental Risk Score & Health Semantics Unit Tests
# ===========================================================================

class TestEnvironmentalRiskScore:

    def test_risk_score_low_tier(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        base = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
        reading = _build_reading(1, "Nashik", base, pm25=12.0, pm10=25.0, aqi=1, temperature=24.0)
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
                data_points_used=15,
                method=FORECAST_METHOD,
                forecast=[
                    ForecastDataPoint(
                        timestamp=base + timedelta(minutes=30 * i),
                        predicted_value=12.0 if metric == "pm25" else 24.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                        confidence_score=0.92,
                        lower_bound=10.0,
                        upper_bound=14.0,
                    )
                    for i in range(1, 7)
                ],
            )
        )

        resp = service.get_predictive_insights("Nashik")
        assert resp.has_data is True
        assert resp.risk_score is not None
        assert isinstance(resp.risk_score, EnvironmentalRiskScore)
        assert 0 <= resp.risk_score.score <= 25
        assert resp.risk_score.category == "low"
        assert resp.risk_score.air_quality_factor <= 15.0

    def test_low_pollution_anomaly_does_not_increase_health_risk(self):
        """
        An anomaly indicates an unusual observation; it does not necessarily indicate a health risk.
        Unusually clean air (e.g. PM2.5 = 8.0 vs baseline 25.0, negative z-score) is an anomaly
        but must NOT increase the environmental health risk score.
        """
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        base = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
        reading = _build_reading(1, "Nashik", base, pm25=8.0, pm10=16.0, aqi=1, temperature=23.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        clean_anomaly = StoredAnomalyRecord(
            id=1,
            location_name="Nashik",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=base,
            observed_value=8.0,
            baseline=25.0,
            deviation=-17.0,
            z_score=-2.4,
            severity="medium",
            message="Unusually low PM2.5 (clean air anomaly)",
            created_at=base,
        )

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Nashik",
                has_anomalies=True,
                total_anomalies=4,
                frequency_by_metric={"pm25": 4},
                frequency_by_severity={"medium": 4},
                most_frequently_anomalous_metric="pm25",
                most_severe_anomaly=clean_anomaly,
                most_recent_anomaly=clean_anomaly,
                trend="decreasing",
                summary="Clean air anomaly recorded.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Nashik",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=15,
                method=FORECAST_METHOD,
                forecast=[
                    ForecastDataPoint(
                        timestamp=base + timedelta(minutes=30 * i),
                        predicted_value=8.0 if metric == "pm25" else 23.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                        confidence_score=0.9,
                        lower_bound=6.0,
                        upper_bound=10.0,
                    )
                    for i in range(1, 7)
                ],
            )
        )

        resp = service.get_predictive_insights("Nashik")
        assert resp.has_data is True
        assert resp.risk_score is not None
        # Must be in Low Risk tier (0-25)
        assert resp.risk_score.score <= 15
        assert resp.risk_score.category == "low"
        assert resp.risk_score.anomaly_factor == 0.0
        assert resp.primary_risk == "Low Atmospheric Risk"

    def test_recent_high_pollution_anomaly_increases_risk(self):
        """
        A recent positive pollution spike anomaly (high z-score and elevated concentration)
        must increase the health risk score.
        """
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        base = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
        reading = _build_reading(1, "Delhi", base, pm25=75.0, pm10=140.0, aqi=3, temperature=32.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        spike_anomaly = StoredAnomalyRecord(
            id=2,
            location_name="Delhi",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=base - timedelta(minutes=15),  # very recent (15 mins ago)
            observed_value=85.0,
            baseline=25.0,
            deviation=60.0,
            z_score=3.2,
            severity="high",
            message="High PM2.5 particulate surge",
            created_at=base - timedelta(minutes=15),
        )

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Delhi",
                has_anomalies=True,
                total_anomalies=2,
                frequency_by_metric={"pm25": 2},
                frequency_by_severity={"high": 2},
                most_frequently_anomalous_metric="pm25",
                most_severe_anomaly=spike_anomaly,
                most_recent_anomaly=spike_anomaly,
                trend="increasing",
                summary="Recent particulate spike.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Delhi",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=15,
                method=FORECAST_METHOD,
                forecast=[
                    ForecastDataPoint(
                        timestamp=base + timedelta(minutes=30 * i),
                        predicted_value=75.0 + i * 3.0 if metric == "pm25" else 32.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                        confidence_score=0.88,
                        lower_bound=70.0,
                        upper_bound=100.0,
                    )
                    for i in range(1, 7)
                ],
            )
        )

        resp = service.get_predictive_insights("Delhi")
        assert resp.has_data is True
        assert resp.risk_score is not None
        assert resp.risk_score.anomaly_factor >= 15.0
        assert resp.risk_score.score >= 51
        assert resp.risk_score.category in ("high", "critical")

    def test_old_anomaly_has_reduced_influence(self):
        """
        Historical anomalies from days ago decay exponentially in weight so they
        do not dominate the current risk score when current conditions are favorable.
        """
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        base = datetime(2026, 8, 5, 12, 0, tzinfo=timezone.utc)
        reading = _build_reading(1, "Pune", base, pm25=12.0, pm10=25.0, aqi=1, temperature=24.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        # Old spike from 4 days ago (96 hours)
        old_spike = StoredAnomalyRecord(
            id=3,
            location_name="Pune",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=base - timedelta(days=4),
            observed_value=90.0,
            baseline=25.0,
            deviation=65.0,
            z_score=3.5,
            severity="high",
            message="Old PM2.5 spike from 4 days ago",
            created_at=base - timedelta(days=4),
        )

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Pune",
                has_anomalies=True,
                total_anomalies=1,
                frequency_by_metric={"pm25": 1},
                frequency_by_severity={"high": 1},
                most_frequently_anomalous_metric="pm25",
                most_severe_anomaly=old_spike,
                most_recent_anomaly=old_spike,
                trend="decreasing",
                summary="Old anomaly event.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Pune",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=15,
                method=FORECAST_METHOD,
                forecast=[
                    ForecastDataPoint(
                        timestamp=base + timedelta(minutes=30 * i),
                        predicted_value=12.0 if metric == "pm25" else 24.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                        confidence_score=0.9,
                        lower_bound=10.0,
                        upper_bound=14.0,
                    )
                    for i in range(1, 7)
                ],
            )
        )

        resp = service.get_predictive_insights("Pune")
        assert resp.has_data is True
        assert resp.risk_score is not None
        # Old anomaly contributes <= 3.0 points due to exponential recency decay
        assert resp.risk_score.anomaly_factor <= 3.0
        assert resp.risk_score.score <= 25
        assert resp.risk_score.category == "low"

    def test_risk_score_critical_tier_with_recent_critical_anomaly(self):
        mock_db = MagicMock()
        service = PredictiveInsightsService(mock_db)
        base = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)
        reading = _build_reading(1, "Mumbai", base, pm25=130.0, pm10=220.0, aqi=5, temperature=30.0)
        service._reading_repo.get_latest_reading = MagicMock(return_value=reading)

        crit_anomaly = StoredAnomalyRecord(
            id=99,
            location_name="Mumbai",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=base,
            observed_value=250.0,
            baseline=40.0,
            deviation=210.0,
            z_score=4.5,
            severity="critical",
            message="Critical PM2.5 surge",
            created_at=base,
        )

        service._anomaly_insights_service.get_location_insights = MagicMock(
            return_value=AnomalyInsightsResponse(
                location="Mumbai",
                has_anomalies=True,
                total_anomalies=3,
                frequency_by_metric={"pm25": 3},
                frequency_by_severity={"critical": 1, "high": 2},
                most_frequently_anomalous_metric="pm25",
                most_severe_anomaly=crit_anomaly,
                most_recent_anomaly=crit_anomaly,
                trend="increasing",
                summary="Critical anomaly cluster.",
            )
        )

        service._forecasting_service.get_forecast = MagicMock(
            side_effect=lambda location_name=None, metric="pm25", horizon=6, **kwargs: ForecastResponse(
                location=location_name or "Mumbai",
                metric=metric,
                unit="µg/m³" if metric == "pm25" else "°C",
                has_data=True,
                horizon=6,
                data_points_used=15,
                method=FORECAST_METHOD,
                forecast=[
                    ForecastDataPoint(
                        timestamp=base + timedelta(minutes=30 * i),
                        predicted_value=130.0 + i * 5.0 if metric == "pm25" else 30.0,
                        metric=metric,
                        unit="µg/m³" if metric == "pm25" else "°C",
                        confidence_score=0.85,
                        lower_bound=110.0,
                        upper_bound=180.0,
                    )
                    for i in range(1, 7)
                ],
            )
        )

        resp = service.get_predictive_insights("Mumbai")
        assert resp.has_data is True
        assert resp.risk_score is not None
        assert resp.risk_score.score >= 76
        assert resp.risk_score.category == "critical"
        assert resp.risk_score.anomaly_factor >= 20.0
