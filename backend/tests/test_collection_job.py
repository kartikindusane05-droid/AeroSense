"""
tests/test_collection_job.py
------------------------------
Unit tests for Phase 3E-2 — collect_environmental_data() job.
All external dependencies (OpenWeather, PostgreSQL) are mocked.
Tests verify failure isolation, secret safety, and correct pipeline usage.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List
from unittest.mock import MagicMock, patch, call

import pytest

from app.scheduler.jobs import collect_environmental_data, CollectionCycleResult, heartbeat_job
from app.locations import MONITORED_LOCATIONS, Location
from app.services.exceptions import (
    ExternalAPIError,
    APIKeyError,
    APITimeoutError,
    APINotAvailableError,
    AirQualityServiceError,
    WeatherServiceError,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_mock_reading(location_name: str = "TestCity") -> MagicMock:
    """Return a minimal mock EnvironmentalReading."""
    r = MagicMock()
    r.location_name = location_name
    r.id = 1
    return r


def _make_mock_db():
    """Return a mock SQLAlchemy session."""
    db = MagicMock()
    db.commit = MagicMock()
    db.rollback = MagicMock()
    db.close = MagicMock()
    return db


# ---------------------------------------------------------------------------
# 1-2. All locations attempted, successful collection persisted
# ---------------------------------------------------------------------------

class TestCollectionJobBasicBehavior:

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_all_monitored_locations_are_attempted(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """collect_environmental_data() attempts every location in MONITORED_LOCATIONS."""
        locations = [
            Location(name="Nashik", country="India", latitude=20.0, longitude=73.7),
            Location(name="Mumbai", country="India", latitude=19.0, longitude=72.8),
            Location(name="Pune", country="India", latitude=18.5, longitude=73.8),
        ]
        mock_get_locations.return_value = locations

        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.return_value = _make_mock_reading()
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.attempted == 3
        assert mock_service.collect_and_store.call_count == 3

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_successful_collection_increments_success_count(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """Each successful collect_and_store increments result.successful by 1."""
        mock_get_locations.return_value = [
            Location(name="Delhi", country="India", latitude=28.6, longitude=77.2)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.return_value = _make_mock_reading("Delhi")
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.successful == 1
        assert result.failed == 0

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_datacollector_called_with_correct_location(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """EnvironmentalStorageService.collect_and_store is called with the correct Location."""
        loc = Location(name="Bengaluru", country="India", latitude=12.9, longitude=77.5)
        mock_get_locations.return_value = [loc]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.return_value = _make_mock_reading("Bengaluru")
        mock_service_cls.return_value = mock_service

        collect_environmental_data()

        mock_service.collect_and_store.assert_called_once_with(loc)

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_environmental_storage_service_is_used(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """EnvironmentalStorageService is instantiated and used, not some duplicate logic."""
        mock_get_locations.return_value = [
            Location(name="Nashik", country="India", latitude=20.0, longitude=73.7)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.return_value = _make_mock_reading()
        mock_service_cls.return_value = mock_service

        collect_environmental_data()

        mock_service_cls.assert_called_once()
        mock_service.collect_and_store.assert_called_once()

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_result_has_cycle_timestamps(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """CollectionCycleResult has timezone-aware started_at and completed_at."""
        mock_get_locations.return_value = []
        mock_session_local.return_value = _make_mock_db()

        result = collect_environmental_data()

        assert result.started_at is not None
        assert result.completed_at is not None
        assert result.started_at.tzinfo is not None
        assert result.completed_at.tzinfo is not None


# ---------------------------------------------------------------------------
# 3-8. Failure isolation
# ---------------------------------------------------------------------------

class TestFailureIsolation:

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_one_location_api_failure_does_not_stop_others(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """APITimeoutError on Mumbai does not stop Pune or Delhi processing."""
        locations = [
            Location(name="Mumbai", country="India", latitude=19.0, longitude=72.8),
            Location(name="Pune", country="India", latitude=18.5, longitude=73.8),
            Location(name="Delhi", country="India", latitude=28.6, longitude=77.2),
        ]
        mock_get_locations.return_value = locations

        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = [
            APITimeoutError("timeout"),   # Mumbai fails
            _make_mock_reading("Pune"),   # Pune succeeds
            _make_mock_reading("Delhi"),  # Delhi succeeds
        ]
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.attempted == 3
        assert result.successful == 2
        assert result.failed == 1
        assert mock_service.collect_and_store.call_count == 3

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_multiple_location_failures_handled_independently(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """Each location failure is counted independently without cascading."""
        locations = [
            Location(name="A", country="India", latitude=1.0, longitude=1.0),
            Location(name="B", country="India", latitude=2.0, longitude=2.0),
            Location(name="C", country="India", latitude=3.0, longitude=3.0),
        ]
        mock_get_locations.return_value = locations

        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = [
            APIKeyError("key error"),
            AirQualityServiceError("aqi error"),
            _make_mock_reading("C"),
        ]
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.attempted == 3
        assert result.successful == 1
        assert result.failed == 2

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_database_failure_for_one_does_not_stop_cycle(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """SQLAlchemyError for one location triggers rollback but cycle continues."""
        from sqlalchemy.exc import SQLAlchemyError

        locations = [
            Location(name="Nashik", country="India", latitude=20.0, longitude=73.7),
            Location(name="Mumbai", country="India", latitude=19.0, longitude=72.8),
        ]
        mock_get_locations.return_value = locations

        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = [
            SQLAlchemyError("db failure"),   # Nashik DB fails
            _make_mock_reading("Mumbai"),    # Mumbai succeeds
        ]
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.attempted == 2
        assert result.successful == 1
        assert result.failed == 1
        mock_db.rollback.assert_called()

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_unexpected_error_does_not_crash_cycle(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """A completely unexpected exception still allows remaining locations to run."""
        locations = [
            Location(name="X", country="India", latitude=1.0, longitude=1.0),
            Location(name="Y", country="India", latitude=2.0, longitude=2.0),
        ]
        mock_get_locations.return_value = locations

        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = [
            RuntimeError("unexpected"),  # Unknown error
            _make_mock_reading("Y"),
        ]
        mock_service_cls.return_value = mock_service

        result = collect_environmental_data()

        assert result.attempted == 2
        assert result.successful == 1
        assert result.failed == 1

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_rollback_called_on_failure(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """db.rollback() is called when a location fails, not db.commit()."""
        mock_get_locations.return_value = [
            Location(name="Pune", country="India", latitude=18.5, longitude=73.8)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = APINotAvailableError("503")
        mock_service_cls.return_value = mock_service

        collect_environmental_data()

        mock_db.rollback.assert_called_once()
        mock_db.commit.assert_not_called()

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_db_session_closed_after_cycle(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """Database session is always closed after the cycle, even if errors occurred."""
        mock_get_locations.return_value = [
            Location(name="Delhi", country="India", latitude=28.6, longitude=77.2)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = ExternalAPIError("fail")
        mock_service_cls.return_value = mock_service

        collect_environmental_data()

        mock_db.close.assert_called_once()


# ---------------------------------------------------------------------------
# 9. Architecture purity — no direct HTTP or SQL in jobs.py
# ---------------------------------------------------------------------------

class TestArchitecturePurity:

    def test_jobs_module_does_not_import_httpx_or_urllib_at_module_level(self):
        """The jobs module must not import httpx, urllib, or requests at module level."""
        import ast, inspect
        import app.scheduler.jobs as jobs_module
        source = inspect.getsource(jobs_module)
        tree = ast.parse(source)
        top_level_imports = [
            node for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
        ]
        for node in top_level_imports:
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                assert "urllib" not in module, "urllib imported at module level in jobs.py"
                assert "httpx" not in module, "httpx imported at module level in jobs.py"
                assert "requests" not in module, "requests imported at module level in jobs.py"

    def test_jobs_module_does_not_contain_raw_sql(self):
        """The jobs module must not contain raw SQL text."""
        import inspect
        import app.scheduler.jobs as jobs_module
        source = inspect.getsource(jobs_module)
        for keyword in ("SELECT ", "INSERT INTO", "UPDATE ", "DELETE FROM", "CREATE TABLE"):
            assert keyword not in source, f"Raw SQL keyword '{keyword}' found in jobs.py"

    def test_collect_environmental_data_is_callable(self):
        """collect_environmental_data must be importable and callable."""
        from app.scheduler.jobs import collect_environmental_data
        assert callable(collect_environmental_data)

    def test_collection_cycle_result_has_expected_fields(self):
        """CollectionCycleResult dataclass exposes attempted, successful, failed."""
        result = CollectionCycleResult(attempted=5, successful=4, failed=1)
        assert result.attempted == 5
        assert result.successful == 4
        assert result.failed == 1


# ---------------------------------------------------------------------------
# 10. Secret safety in logging
# ---------------------------------------------------------------------------

class TestSecretSafety:

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_api_key_not_logged_on_failure(
        self, mock_get_locations, mock_service_cls, mock_session_local, caplog
    ):
        """API key value must never appear in log output during a failure."""
        import os
        api_key = os.getenv("OPENWEATHER_API_KEY", "test_api_key_placeholder")

        mock_get_locations.return_value = [
            Location(name="Nashik", country="India", latitude=20.0, longitude=73.7)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = APIKeyError(f"key={api_key}")
        mock_service_cls.return_value = mock_service

        with caplog.at_level(logging.WARNING, logger="aerosense.scheduler"):
            collect_environmental_data()

        # Check that the actual API key value is not in any log record
        for record in caplog.records:
            assert api_key not in record.getMessage()

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_database_url_not_logged_on_failure(
        self, mock_get_locations, mock_service_cls, mock_session_local, caplog
    ):
        """DATABASE_URL must never appear in log output."""
        from sqlalchemy.exc import SQLAlchemyError
        import os
        db_url = os.getenv("DATABASE_URL", "postgresql+psycopg://user:pass@localhost/db")

        mock_get_locations.return_value = [
            Location(name="Mumbai", country="India", latitude=19.0, longitude=72.8)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.side_effect = SQLAlchemyError(f"url={db_url}")
        mock_service_cls.return_value = mock_service

        with caplog.at_level(logging.ERROR, logger="aerosense.scheduler"):
            collect_environmental_data()

        for record in caplog.records:
            assert db_url not in record.getMessage()


# ---------------------------------------------------------------------------
# 11. Scheduler lifecycle with real collection job
# ---------------------------------------------------------------------------

class TestSchedulerWithCollectionJob:

    def test_scheduler_default_job_is_collect_environmental_data(self):
        """When scheduler starts without explicit job_func, it uses collect_environmental_data."""
        from app.scheduler.scheduler import SchedulerManager
        from app.scheduler.jobs import collect_environmental_data

        mgr = SchedulerManager()
        # Start with long interval so job never fires in test
        mgr.start(interval_seconds=3600.0)
        try:
            assert mgr._job_func is collect_environmental_data
        finally:
            mgr.stop()

    def test_scheduler_accepts_heartbeat_as_override(self):
        """Scheduler can be started with heartbeat_job as explicit override."""
        from app.scheduler.scheduler import SchedulerManager

        mgr = SchedulerManager()
        mgr.start(interval_seconds=3600.0, job_func=heartbeat_job)
        try:
            assert mgr._job_func is heartbeat_job
        finally:
            mgr.stop()

    def test_collection_interval_comes_from_config(self):
        """Scheduler uses settings.scheduler_interval_minutes * 60 for interval."""
        import os
        from app.scheduler.scheduler import SchedulerManager

        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "15"}):
            mgr = SchedulerManager()
            mgr.start()  # No explicit interval — reads from config
            try:
                assert mgr._interval_seconds == 15 * 60.0
            finally:
                mgr.stop()

    def test_no_duplicate_interval_configuration(self):
        """Only AEROSENSE_COLLECTION_INTERVAL_MINUTES controls the scheduler interval."""
        from app.config import Settings
        import os

        # Verify exactly one interval variable exists and is validated correctly
        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "45"}):
            s = Settings()
            assert s.scheduler_interval_minutes == 45


# ---------------------------------------------------------------------------
# 12. Scheduler status tracking
# ---------------------------------------------------------------------------

class TestSchedulerStatusTracking:

    def test_last_run_status_none_before_any_cycle(self):
        """get_last_run_status() returns None values before any collection cycle."""
        from app.scheduler.scheduler import SchedulerManager

        mgr = SchedulerManager()
        status = mgr.get_last_run_status()

        assert status["last_run_at"] is None
        assert status["last_run_success_count"] is None
        assert status["last_run_failure_count"] is None

    @patch("app.scheduler.jobs.SessionLocal")
    @patch("app.scheduler.jobs.EnvironmentalStorageService")
    @patch("app.scheduler.jobs.get_monitored_locations")
    def test_status_updates_after_cycle_via_run_loop(
        self, mock_get_locations, mock_service_cls, mock_session_local
    ):
        """Scheduler updates last_run status after a job execution in _run_loop."""
        import time
        from app.scheduler.scheduler import SchedulerManager

        mock_get_locations.return_value = [
            Location(name="Nashik", country="India", latitude=20.0, longitude=73.7)
        ]
        mock_db = _make_mock_db()
        mock_session_local.return_value = mock_db

        mock_service = MagicMock()
        mock_service.collect_and_store.return_value = _make_mock_reading()
        mock_service_cls.return_value = mock_service

        from app.scheduler.jobs import collect_environmental_data
        mgr = SchedulerManager()
        mgr.start(interval_seconds=0.05, job_func=collect_environmental_data)

        try:
            deadline = time.monotonic() + 2.0
            while mgr.get_last_run_status()["last_run_at"] is None:
                if time.monotonic() > deadline:
                    break
                time.sleep(0.05)
        finally:
            mgr.stop()

        status = mgr.get_last_run_status()
        assert status["last_run_at"] is not None
        assert status["last_run_success_count"] is not None
        assert status["last_run_failure_count"] is not None


# ---------------------------------------------------------------------------
# 13. Scheduler health endpoint with new fields
# ---------------------------------------------------------------------------

class TestSchedulerHealthEndpointExtended:

    def test_scheduler_health_returns_last_run_fields(self):
        """GET /api/v1/scheduler/health returns last_run_at, success, failure fields."""
        from fastapi.testclient import TestClient
        from app.main import app

        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        assert response.status_code == 200
        data = response.json()

        assert "last_run_at" in data
        assert "last_run_success_count" in data
        assert "last_run_failure_count" in data

    def test_scheduler_health_last_run_null_before_cycle(self):
        """last_run_at is null before any collection cycle has completed."""
        from fastapi.testclient import TestClient
        from app.main import app
        from app.scheduler.scheduler import scheduler_manager

        # Reset status
        with scheduler_manager._status_lock:
            scheduler_manager._last_run_at = None
            scheduler_manager._last_success_count = None
            scheduler_manager._last_failure_count = None

        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        data = response.json()

        assert data["last_run_at"] is None
        assert data["last_run_success_count"] is None
        assert data["last_run_failure_count"] is None
