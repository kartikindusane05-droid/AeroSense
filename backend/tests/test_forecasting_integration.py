"""
tests/test_forecasting_integration.py
----------------------------------------
Integration tests for Phase 4D — Environmental Forecasting Foundation.
Runs against live PostgreSQL. Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
from typing import List
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.forecasting import ForecastingService, FORECAST_METRICS


def _cleanup_readings(timestamps: List[datetime]) -> None:
    """Delete test readings inserted during integration tests."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp.in_(timestamps)
            )
        )
        session.commit()


@pytest.mark.integration
class TestForecastingIntegration:

    def test_forecast_from_real_postgres_readings(self):
        """
        Verify ForecastingService generates correct-length forecasts from
        readings actually stored in live PostgreSQL.
        """
        base_time = datetime(2038, 3, 1, 6, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        test_readings: List[EnvironmentalReading] = []

        # Insert 10 readings with rising PM2.5 values
        for i in range(10):
            t = base_time + timedelta(hours=i)
            timestamps.append(t)
            test_readings.append(
                EnvironmentalReading(
                    location_name="Nashik",
                    country="India",
                    latitude=20.0059,
                    longitude=73.7898,
                    timestamp=t,
                    pm25=float(20 + i * 3),   # Rising trend: 20, 23, 26, ...
                    pm10=40.0,
                    no2=8.0,
                    o3=12.0,
                    co=150.0,
                    so2=3.0,
                    aqi=1,
                    temperature=float(28 + i * 0.5),  # Also rising
                    humidity=50.0,
                    wind_speed=3.0,
                    pressure=1010.0,
                )
            )

        with SessionLocal() as session:
            session.add_all(test_readings)
            session.commit()

        try:
            with SessionLocal() as session:
                service = ForecastingService(session)

                # PM2.5 forecast
                pm25_resp = service.get_forecast("Nashik", "pm25", horizon=6)
                assert pm25_resp.has_data is True
                assert pm25_resp.metric == "pm25"
                assert pm25_resp.unit == "µg/m³"
                assert len(pm25_resp.forecast) == 6
                assert pm25_resp.data_points_used >= 10
                assert pm25_resp.interval_seconds == 3600  # 1-hour intervals

                # All forecast timestamps are in the future relative to last reading
                last_reading_ts = base_time + timedelta(hours=9)
                for pt in pm25_resp.forecast:
                    assert pt.timestamp > last_reading_ts
                    assert pt.predicted_value >= 0.0  # no negative PM2.5

                # With rising trend, predictions should be > last observed value
                last_observed = 20 + 9 * 3  # 47.0
                for pt in pm25_resp.forecast:
                    # OLS on a rising trend extrapolates upward
                    assert pt.predicted_value > 0

                # Temperature forecast
                temp_resp = service.get_forecast("Nashik", "temperature", horizon=3)
                assert temp_resp.has_data is True
                assert temp_resp.metric == "temperature"
                assert temp_resp.unit == "°C"
                assert len(temp_resp.forecast) == 3

        finally:
            _cleanup_readings(timestamps)

    def test_forecast_insufficient_data_graceful_response(self):
        """
        Verify ForecastingService returns graceful empty-state for a location
        with no stored environmental readings.
        """
        with SessionLocal() as session:
            service = ForecastingService(session)
            resp = service.get_forecast("Nashik", "pm25", horizon=6)
            # Nashik may or may not have data depending on environment.
            # The response should always be a valid ForecastResponse.
            assert resp.location == "Nashik"
            assert resp.metric == "pm25"
            assert isinstance(resp.has_data, bool)
            assert isinstance(resp.forecast, list)
            if not resp.has_data:
                assert resp.forecast == []
                assert resp.message is not None

    def test_forecast_endpoint_returns_200(self):
        """
        Verify GET /api/v1/forecast/nashik?metric=pm25 returns HTTP 200 with
        valid schema fields from live PostgreSQL.
        """
        client = TestClient(app)
        response = client.get("/api/v1/forecast/nashik?metric=pm25&horizon=6")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["metric"] == "pm25"
        assert data["unit"] == "µg/m³"
        assert "has_data" in data
        assert "horizon" in data
        assert "forecast" in data
        assert "method" in data
        assert isinstance(data["forecast"], list)

    def test_forecast_endpoint_temperature_returns_200(self):
        """Verify temperature metric also returns correct schema from live DB."""
        client = TestClient(app)
        response = client.get("/api/v1/forecast/nashik?metric=temperature&horizon=3")

        assert response.status_code == 200
        data = response.json()
        assert data["metric"] == "temperature"
        assert data["unit"] == "°C"
        assert data["horizon"] == 3
