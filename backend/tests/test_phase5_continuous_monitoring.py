"""
backend/tests/test_phase5_continuous_monitoring.py
---------------------------------------------------
Unit tests for Phase 5 — Continuous Monitoring & Data Quality.

Tests verify:
1. Duplicate reading protection in EnvironmentalReadingRepository.
2. Anomaly detection pipeline invocation on each collection cycle.
3. Resilient error isolation for anomaly detection failures.
4. Enhanced SchedulerManager status tracking (success, failure, status, cycle count).
5. GET /api/v1/scheduler/health returns all Phase 5 status metrics.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.locations import Location
from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.data_collector import EnvironmentalRecord
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.environmental_storage import EnvironmentalStorageService
from app.scheduler.scheduler import SchedulerManager
from app.scheduler.jobs import CollectionCycleResult


# ---------------------------------------------------------------------------
# Helpers & Fixtures
# ---------------------------------------------------------------------------

def _make_sample_record(location_name: str = "Nashik", ts: datetime = None) -> EnvironmentalRecord:
    """Creates a sample EnvironmentalRecord for testing."""
    if ts is None:
        ts = datetime(2026, 8, 17, 12, 0, 0, tzinfo=timezone.utc)

    loc = Location(name=location_name, country="India", latitude=20.0059, longitude=73.7898)
    aq = AirQualityData(
        timestamp=ts,
        latitude=20.0059,
        longitude=73.7898,
        pm25=12.5,
        pm10=22.0,
        no2=8.5,
        o3=15.0,
        co=180.0,
        so2=6.0,
        aqi=2,
    )
    wx = WeatherData(
        timestamp=ts,
        latitude=20.0059,
        longitude=73.7898,
        temperature=24.5,
        humidity=78.0,
        wind_speed=4.5,
        pressure=1010.0,
    )
    return EnvironmentalRecord(location=loc, air_quality=aq, weather=wx)


# ===========================================================================
# 1. Duplicate Reading Protection Tests
# ===========================================================================

class TestDuplicateReadingProtection:
    """Tests that duplicate observation timestamps are prevented."""

    def test_create_from_record_skips_duplicate_insertion(self):
        """When an identical reading exists, create_from_record returns existing without duplicate insert."""
        mock_db = MagicMock()
        existing_reading = EnvironmentalReading(
            id=42,
            location_name="Nashik",
            country="India",
            latitude=20.0059,
            longitude=73.7898,
            timestamp=datetime(2026, 8, 17, 12, 0, 0, tzinfo=timezone.utc),
            pm25=12.5,
            pm10=22.0,
        )

        repo = EnvironmentalReadingRepository(db=mock_db)
        repo.get_by_location_and_timestamp = MagicMock(return_value=existing_reading)

        record = _make_sample_record("Nashik")
        result = repo.create_from_record(record, allow_duplicates=False)

        assert result.id == 42
        assert result.location_name == "Nashik"
        # Verify db.add was NOT called because duplicate was avoided
        mock_db.add.assert_not_called()

    def test_create_from_record_persists_new_reading_when_not_duplicate(self):
        """When no existing reading matches, create_from_record creates and persists new entity."""
        mock_db = MagicMock()

        repo = EnvironmentalReadingRepository(db=mock_db)
        repo.get_by_location_and_timestamp = MagicMock(return_value=None)

        record = _make_sample_record("Nashik")
        result = repo.create_from_record(record, allow_duplicates=False)

        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        assert result.location_name == "Nashik"
        assert result.pm25 == 12.5


# ===========================================================================
# 2. Continuous Monitoring & Anomaly Pipeline Integration Tests
# ===========================================================================

class TestContinuousCollectionPipeline:
    """Tests that collection triggers anomaly detection and handles errors gracefully."""

    def test_collect_and_store_triggers_anomaly_detection(self):
        """collect_and_store calls anomaly detection and returns the stored reading."""
        mock_db = MagicMock()
        mock_collector = MagicMock()
        mock_repo = MagicMock()
        mock_anomaly_svc = MagicMock()

        record = _make_sample_record("Nashik")
        mock_collector.get_environmental_record.return_value = record

        mock_reading = EnvironmentalReading(id=1, location_name="Nashik")
        mock_repo.create_from_record.return_value = mock_reading

        storage_svc = EnvironmentalStorageService(
            db=mock_db,
            data_collector=mock_collector,
            repository=mock_repo,
            anomaly_service=mock_anomaly_svc,
        )

        location = Location(name="Nashik", country="India", latitude=20.0059, longitude=73.7898)
        result = storage_svc.collect_and_store(location)

        assert result.id == 1
        mock_repo.create_from_record.assert_called_once_with(record)
        mock_anomaly_svc.detect_and_persist.assert_called_once_with(
            location_name="Nashik",
            country="India",
        )

    def test_anomaly_detection_failure_does_not_block_reading_persistence(self):
        """If anomaly detection encounters an unexpected exception, reading persistence still succeeds."""
        mock_db = MagicMock()
        mock_collector = MagicMock()
        mock_repo = MagicMock()
        mock_anomaly_svc = MagicMock()

        record = _make_sample_record("Mumbai")
        mock_collector.get_environmental_record.return_value = record
        mock_reading = EnvironmentalReading(id=2, location_name="Mumbai")
        mock_repo.create_from_record.return_value = mock_reading

        # Simulate unexpected anomaly detection failure
        mock_anomaly_svc.detect_and_persist.side_effect = RuntimeError("Statistical engine timeout")

        storage_svc = EnvironmentalStorageService(
            db=mock_db,
            data_collector=mock_collector,
            repository=mock_repo,
            anomaly_service=mock_anomaly_svc,
        )

        location = Location(name="Mumbai", country="India", latitude=19.076, longitude=72.8777)
        # Must not raise an exception; reading must be returned
        result = storage_svc.collect_and_store(location)

        assert result.id == 2
        mock_repo.create_from_record.assert_called_once_with(record)


# ===========================================================================
# 3. Scheduler Health & Status Metrics Tests
# ===========================================================================

class TestSchedulerStatusTracking:
    """Tests for enhanced status tracking in SchedulerManager."""

    def test_initial_status_has_zero_cycles(self):
        """Fresh SchedulerManager has zero total cycles and None status."""
        mgr = SchedulerManager()
        status = mgr.get_last_run_status()

        assert status["total_cycles_executed"] == 0
        assert status["last_run_at"] is None
        assert status["last_run_status"] is None
        assert status["last_successful_run_at"] is None
        assert status["last_failed_run_at"] is None

    def test_status_updates_on_successful_cycle(self):
        """Status updates correctly with 'success' status after a successful cycle."""
        mgr = SchedulerManager()

        # Simulate job execution
        fake_result = CollectionCycleResult(
            attempted=5,
            successful=5,
            failed=0,
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )
        mgr._job_func = MagicMock(return_value=fake_result)
        mgr._interval_seconds = 0.05

        # Run one tick of _run_loop via thread
        mgr.start(interval_seconds=0.05, job_func=lambda: fake_result)
        # Give thread time to tick once
        import time
        time.sleep(0.1)
        mgr.stop()

        status = mgr.get_last_run_status()
        assert status["total_cycles_executed"] >= 1
        assert status["last_run_status"] == "success"
        assert status["last_run_success_count"] == 5
        assert status["last_run_failure_count"] == 0
        assert status["last_successful_run_at"] is not None

    def test_scheduler_health_endpoint_returns_enhanced_metrics(self):
        """GET /api/v1/scheduler/health returns all Phase 5 status fields."""
        client = TestClient(app)

        with patch("app.routes.scheduler.get_scheduler_last_run_status") as mock_status:
            mock_status.return_value = {
                "last_run_at": "2026-08-17T12:00:00+00:00",
                "last_run_success_count": 5,
                "last_run_failure_count": 0,
                "last_successful_run_at": "2026-08-17T12:00:00+00:00",
                "last_failed_run_at": None,
                "last_run_status": "success",
                "total_cycles_executed": 3,
            }

            response = client.get("/api/v1/scheduler/health")
            assert response.status_code == 200
            data = response.json()

            assert data["last_run_at"] == "2026-08-17T12:00:00+00:00"
            assert data["last_run_success_count"] == 5
            assert data["last_run_failure_count"] == 0
            assert data["last_successful_run_at"] == "2026-08-17T12:00:00+00:00"
            assert data["last_failed_run_at"] is None
            assert data["last_run_status"] == "success"
            assert data["total_cycles_executed"] == 3
