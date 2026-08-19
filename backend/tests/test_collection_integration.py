"""
tests/test_collection_integration.py
--------------------------------------
Integration tests for Phase 3E-2 — Automated Collection Pipeline.
Uses real PostgreSQL. Mocks DataCollector to avoid real OpenWeather API calls.
Cleans up all test rows after each test.
Marked @pytest.mark.integration.
"""

import time
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import func, select, delete

from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.locations import get_monitored_locations, Location
from app.scheduler.jobs import collect_environmental_data, CollectionCycleResult
from app.services.data_collector import EnvironmentalRecord
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_record(location: Location) -> EnvironmentalRecord:
    """
    Build a minimal EnvironmentalRecord that maps cleanly to EnvironmentalReading.
    Values are safe test data — not real environmental readings.
    """
    return EnvironmentalRecord(
        location=location,
        air_quality=AirQualityData(
            timestamp=datetime(2000, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
            latitude=location.latitude,
            longitude=location.longitude,
            pm25=1.0,
            pm10=2.0,
            no2=3.0,
            o3=4.0,
            co=5.0,
            so2=6.0,
            aqi=1,
        ),
        weather=WeatherData(
            timestamp=datetime(2000, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
            latitude=location.latitude,
            longitude=location.longitude,
            temperature=20.0,
            humidity=50.0,
            wind_speed=2.0,
            pressure=1013.0,
        ),
    )


def _get_row_count() -> int:
    """Return current total row count in environmental_readings."""
    with SessionLocal() as session:
        return session.execute(
            select(func.count()).select_from(EnvironmentalReading)
        ).scalar()


def _delete_test_rows(timestamp: datetime) -> None:
    """Delete all rows inserted with the given test timestamp."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp == timestamp
            )
        )
        session.commit()


# ---------------------------------------------------------------------------
# Integration Tests
# ---------------------------------------------------------------------------

@pytest.mark.integration
class TestCollectionPipelineIntegration:

    def test_collection_job_inserts_rows_for_all_locations(self):
        """
        collect_environmental_data() with mocked DataCollector inserts one row
        per monitored location into real PostgreSQL.
        """
        locations = get_monitored_locations()
        test_ts = datetime(2000, 1, 2, 0, 0, 0, tzinfo=timezone.utc)

        # Patch DataCollector.get_environmental_record to return a controlled record
        def mock_get_record(location):
            record = _make_mock_record(location)
            record.air_quality.timestamp = test_ts
            return record

        count_before = _get_row_count()

        try:
            with patch(
                "app.services.data_collector.DataCollector.get_environmental_record",
                side_effect=mock_get_record,
            ):
                result = collect_environmental_data()

            count_after = _get_row_count()

            assert isinstance(result, CollectionCycleResult)
            assert result.attempted == len(locations)
            assert result.successful == len(locations)
            assert result.failed == 0
            assert count_after == count_before + len(locations)
        finally:
            _delete_test_rows(test_ts)

    def test_collection_job_failure_isolation_with_real_db(self):
        """
        When some locations raise ExternalAPIError (mocked), the others still insert rows.
        Only successful locations appear in the database.
        """
        from app.services.exceptions import APITimeoutError

        locations = get_monitored_locations()
        test_ts = datetime(2000, 1, 3, 0, 0, 0, tzinfo=timezone.utc)

        call_count = [0]

        def mock_get_record(location):
            call_count[0] += 1
            # Fail even-indexed locations (0-based)
            if call_count[0] % 2 == 0:
                raise APITimeoutError(f"Timeout for {location.name}")
            record = _make_mock_record(location)
            record.air_quality.timestamp = test_ts
            return record

        count_before = _get_row_count()

        try:
            with patch(
                "app.services.data_collector.DataCollector.get_environmental_record",
                side_effect=mock_get_record,
            ):
                result = collect_environmental_data()

            count_after = _get_row_count()

            assert result.attempted == len(locations)
            assert result.successful > 0
            assert result.failed > 0
            assert result.successful + result.failed == result.attempted
            # DB rows increased only by successful count
            assert count_after == count_before + result.successful
        finally:
            _delete_test_rows(test_ts)

    def test_collection_job_produces_zero_rows_when_all_fail(self):
        """If all locations fail, no rows are inserted and DB count is unchanged."""
        from app.services.exceptions import APINotAvailableError

        test_ts = datetime(2000, 1, 4, 0, 0, 0, tzinfo=timezone.utc)
        count_before = _get_row_count()

        with patch(
            "app.services.data_collector.DataCollector.get_environmental_record",
            side_effect=APINotAvailableError("all fail"),
        ):
            result = collect_environmental_data()

        count_after = _get_row_count()

        assert result.successful == 0
        assert result.failed == result.attempted
        assert count_after == count_before

    def test_inserted_rows_have_correct_location_data(self):
        """
        Rows inserted by collect_environmental_data() have correct location_name,
        country, latitude, and longitude matching MONITORED_LOCATIONS.
        """
        test_ts = datetime(2000, 1, 5, 0, 0, 0, tzinfo=timezone.utc)
        locations = get_monitored_locations()

        def mock_get_record(location):
            record = _make_mock_record(location)
            record.air_quality.timestamp = test_ts
            return record

        try:
            with patch(
                "app.services.data_collector.DataCollector.get_environmental_record",
                side_effect=mock_get_record,
            ):
                collect_environmental_data()

            with SessionLocal() as session:
                rows = session.execute(
                    select(EnvironmentalReading).where(
                        EnvironmentalReading.timestamp == test_ts
                    )
                ).scalars().all()

            location_names = {loc.name for loc in locations}
            row_names = {row.location_name for row in rows}

            assert row_names == location_names

            for row in rows:
                matching = next(
                    loc for loc in locations if loc.name == row.location_name
                )
                assert abs(row.latitude - matching.latitude) < 0.001
                assert abs(row.longitude - matching.longitude) < 0.001
                assert row.country == matching.country
        finally:
            _delete_test_rows(test_ts)

    def test_historical_endpoint_sees_new_rows_after_collection(self):
        """
        After collect_environmental_data() runs, GET /api/v1/history/{location}
        returns the newly inserted rows.
        """
        from fastapi.testclient import TestClient
        from app.main import app

        test_ts = datetime(2000, 1, 6, 0, 0, 0, tzinfo=timezone.utc)

        def mock_get_record(location):
            if location.name == "Nashik":
                record = _make_mock_record(location)
                record.air_quality.timestamp = test_ts
                return record
            from app.services.exceptions import APINotAvailableError
            raise APINotAvailableError("skip")

        try:
            with patch(
                "app.services.data_collector.DataCollector.get_environmental_record",
                side_effect=mock_get_record,
            ):
                result = collect_environmental_data()

            assert result.successful >= 1

            client = TestClient(app)
            response = client.get("/api/v1/history/nashik?limit=100")
            assert response.status_code == 200
            data = response.json()

            timestamps = [r["timestamp"] for r in data["readings"]]
            # 2000-01-06 UTC should appear in history
            assert any("2000-01-06" in ts for ts in timestamps), (
                "Newly inserted test row not found in history endpoint"
            )
        finally:
            _delete_test_rows(test_ts)
