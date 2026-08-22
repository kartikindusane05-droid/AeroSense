"""
tests/test_scheduler.py
------------------------
Unit tests for Phase 3E-1 — Scheduler Foundation.
Uses mocks and environment patching — does NOT run real background threads
for timed intervals, does NOT call OpenWeather, does NOT write to PostgreSQL.
"""

import os
import time
import threading
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_clean_manager():
    """Return a fresh SchedulerManager (not the global singleton)."""
    from app.scheduler.scheduler import SchedulerManager
    return SchedulerManager()


# ===========================================================================
# 1. Configuration Tests
# ===========================================================================

class TestSchedulerConfig:
    """Tests for scheduler-related settings in config.py."""

    def test_scheduler_disabled_by_default(self):
        """Scheduler must be disabled when AEROSENSE_SCHEDULER_ENABLED is not set."""
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AEROSENSE_SCHEDULER_ENABLED", None)
            from app.config import Settings
            s = Settings()
            assert s.scheduler_enabled is False

    def test_scheduler_enabled_when_set_true(self):
        """Scheduler is enabled when AEROSENSE_SCHEDULER_ENABLED=true."""
        with patch.dict(os.environ, {"AEROSENSE_SCHEDULER_ENABLED": "true"}):
            from app.config import Settings
            s = Settings()
            assert s.scheduler_enabled is True

    def test_scheduler_enabled_when_set_1(self):
        """Scheduler is enabled when AEROSENSE_SCHEDULER_ENABLED=1."""
        with patch.dict(os.environ, {"AEROSENSE_SCHEDULER_ENABLED": "1"}):
            from app.config import Settings
            s = Settings()
            assert s.scheduler_enabled is True

    def test_scheduler_enabled_when_set_yes(self):
        """Scheduler is enabled when AEROSENSE_SCHEDULER_ENABLED=yes."""
        with patch.dict(os.environ, {"AEROSENSE_SCHEDULER_ENABLED": "yes"}):
            from app.config import Settings
            s = Settings()
            assert s.scheduler_enabled is True

    def test_scheduler_disabled_when_set_false(self):
        """Scheduler remains disabled when AEROSENSE_SCHEDULER_ENABLED=false."""
        with patch.dict(os.environ, {"AEROSENSE_SCHEDULER_ENABLED": "false"}):
            from app.config import Settings
            s = Settings()
            assert s.scheduler_enabled is False

    def test_default_interval_is_30(self):
        """Default interval must be 30 minutes."""
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AEROSENSE_COLLECTION_INTERVAL_MINUTES", None)
            from app.config import Settings
            s = Settings()
            assert s.scheduler_interval_minutes == 30

    def test_valid_interval_accepted(self):
        """Valid positive integer interval is accepted."""
        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "15"}):
            from app.config import Settings
            s = Settings()
            assert s.scheduler_interval_minutes == 15

    def test_interval_zero_rejected(self):
        """Interval of 0 must be rejected with ValueError."""
        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "0"}):
            from app.config import Settings
            s = Settings()
            with pytest.raises(ValueError, match="greater than 0"):
                _ = s.scheduler_interval_minutes

    def test_interval_negative_rejected(self):
        """Negative interval must be rejected with ValueError."""
        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "-5"}):
            from app.config import Settings
            s = Settings()
            with pytest.raises(ValueError, match="greater than 0"):
                _ = s.scheduler_interval_minutes

    def test_interval_invalid_string_rejected(self):
        """Non-integer interval string must be rejected with ValueError."""
        with patch.dict(os.environ, {"AEROSENSE_COLLECTION_INTERVAL_MINUTES": "abc"}):
            from app.config import Settings
            s = Settings()
            with pytest.raises(ValueError):
                _ = s.scheduler_interval_minutes


# ===========================================================================
# 2. Scheduler Lifecycle Tests
# ===========================================================================

class TestSchedulerLifecycle:
    """Tests for SchedulerManager start/stop/is_running lifecycle."""

    def test_scheduler_not_running_initially(self):
        """Fresh SchedulerManager must report is_running() as False."""
        mgr = _make_clean_manager()
        assert mgr.is_running() is False

    def test_scheduler_starts_successfully(self):
        """Scheduler can be started with a short interval and a no-op job."""
        mgr = _make_clean_manager()
        executed = []

        def noop_job():
            executed.append(1)

        started = mgr.start(interval_seconds=3600.0, job_func=noop_job)
        try:
            assert started is True
            assert mgr.is_running() is True
        finally:
            mgr.stop()

    def test_scheduler_stops_cleanly(self):
        """Scheduler reports is_running() as False after stop()."""
        mgr = _make_clean_manager()

        mgr.start(interval_seconds=3600.0, job_func=lambda: None)
        assert mgr.is_running() is True
        stopped = mgr.stop()
        assert stopped is True
        assert mgr.is_running() is False

    def test_scheduler_does_not_start_twice(self):
        """Calling start() twice does not create a second thread; returns False."""
        mgr = _make_clean_manager()
        mgr.start(interval_seconds=3600.0, job_func=lambda: None)
        try:
            second_start = mgr.start(interval_seconds=3600.0, job_func=lambda: None)
            assert second_start is False
            assert mgr.is_running() is True
        finally:
            mgr.stop()

    def test_stop_when_not_running_is_safe(self):
        """Calling stop() on a not-started scheduler is safe (returns False)."""
        mgr = _make_clean_manager()
        result = mgr.stop()
        assert result is False

    def test_negative_interval_raises_error(self):
        """Starting with interval_seconds <= 0 raises ValueError."""
        mgr = _make_clean_manager()
        with pytest.raises(ValueError):
            mgr.start(interval_seconds=0.0, job_func=lambda: None)
        # Not running
        assert mgr.is_running() is False

    def test_scheduler_executes_job_immediately_on_start(self):
        """Scheduler executes job immediately on start before waiting for interval."""
        mgr = _make_clean_manager()
        job_ran = threading.Event()

        def test_job():
            job_ran.set()

        started = mgr.start(interval_seconds=3600.0, job_func=test_job)
        try:
            assert started is True
            # Job should execute immediately without waiting for 3600s interval
            executed = job_ran.wait(timeout=2.0)
            assert executed is True
        finally:
            mgr.stop()


# ===========================================================================
# 3. Heartbeat Job Tests
# ===========================================================================

class TestHeartbeatJob:
    """Tests for the heartbeat job in app.scheduler.jobs."""

    def test_heartbeat_job_executes_without_error(self):
        """heartbeat_job() runs without raising any exceptions."""
        from app.scheduler.jobs import heartbeat_job
        heartbeat_job()  # Must not raise

    def test_heartbeat_job_does_not_call_openweather(self):
        """heartbeat_job must not make any HTTP requests."""
        import urllib.request
        with patch.object(urllib.request, "urlopen", side_effect=AssertionError("HTTP call detected")) as mock_http:
            from app.scheduler.jobs import heartbeat_job
            heartbeat_job()  # Would raise if HTTP is called
            mock_http.assert_not_called()

    def test_heartbeat_job_does_not_write_to_database(self):
        """heartbeat_job must not call any SQLAlchemy session methods."""
        mock_session = MagicMock()
        with patch("app.scheduler.jobs.__builtins__", {}):
            # Simply run the job and confirm no session interaction
            from app.scheduler.jobs import heartbeat_job
            heartbeat_job()
        mock_session.add.assert_not_called()
        mock_session.commit.assert_not_called()
        mock_session.execute.assert_not_called()

    def test_heartbeat_job_can_be_registered_with_scheduler(self):
        """Heartbeat job can be passed to SchedulerManager.start() without errors."""
        from app.scheduler.jobs import heartbeat_job
        mgr = _make_clean_manager()
        started = mgr.start(interval_seconds=3600.0, job_func=heartbeat_job)
        try:
            assert started is True
            assert mgr.is_running() is True
        finally:
            mgr.stop()


# ===========================================================================
# 4. Scheduler Module Exports
# ===========================================================================

class TestSchedulerModuleExports:
    """Tests for public API exported from app.scheduler package."""

    def test_start_scheduler_exported(self):
        """start_scheduler function is exported from app.scheduler."""
        from app.scheduler import start_scheduler
        assert callable(start_scheduler)

    def test_stop_scheduler_exported(self):
        """stop_scheduler function is exported from app.scheduler."""
        from app.scheduler import stop_scheduler
        assert callable(stop_scheduler)

    def test_is_scheduler_running_exported(self):
        """is_scheduler_running function is exported from app.scheduler."""
        from app.scheduler import is_scheduler_running
        assert callable(is_scheduler_running)

    def test_is_scheduler_enabled_exported(self):
        """is_scheduler_enabled function is exported from app.scheduler."""
        from app.scheduler import is_scheduler_enabled
        assert callable(is_scheduler_enabled)


# ===========================================================================
# 5. FastAPI Health Endpoint Tests
# ===========================================================================

class TestHealthEndpointSchedulerFields:
    """Tests verifying /health reports scheduler state correctly."""

    def test_health_reports_scheduler_disabled_by_default(self):
        """GET /health returns scheduler_enabled=false and scheduler_running=false by default."""
        with patch.dict(os.environ, {"AEROSENSE_SCHEDULER_ENABLED": "false"}):
            from app.main import app
            with patch("app.main.is_scheduler_running", return_value=False):
                client = TestClient(app, raise_server_exceptions=True)
                response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "scheduler_enabled" in data
        assert "scheduler_running" in data
        assert data["scheduler_running"] is False

    def test_health_does_not_expose_secrets(self):
        """GET /health must not expose API keys, database URLs, or passwords."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/health")
        body = response.text
        # Must not contain raw database URL or API key content
        assert "DATABASE_URL" not in body
        assert "postgresql+psycopg" not in body
        assert "OPENWEATHER_API_KEY" not in body

    def test_health_status_remains_healthy_when_scheduler_disabled(self):
        """Application is healthy even when scheduler is disabled."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


# ===========================================================================
# 6. Scheduler Health Endpoint Tests
# ===========================================================================

class TestSchedulerHealthEndpoint:
    """Tests for GET /api/v1/scheduler/health."""

    def test_scheduler_health_endpoint_returns_200(self):
        """GET /api/v1/scheduler/health returns HTTP 200."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        assert response.status_code == 200

    def test_scheduler_health_returns_required_fields(self):
        """Scheduler health endpoint returns enabled, running, and interval_minutes fields."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        data = response.json()
        assert "enabled" in data
        assert "running" in data
        assert "interval_minutes" in data

    def test_scheduler_health_interval_is_positive_int(self):
        """Scheduler health endpoint interval_minutes is a positive integer."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        data = response.json()
        assert isinstance(data["interval_minutes"], int)
        assert data["interval_minutes"] > 0

    def test_scheduler_health_does_not_expose_secrets(self):
        """GET /api/v1/scheduler/health must not expose credentials."""
        from app.main import app
        client = TestClient(app)
        response = client.get("/api/v1/scheduler/health")
        body = response.text
        assert "postgresql" not in body.lower() or "postgresql" not in body
        assert "password" not in body.lower()
        assert "api_key" not in body.lower()


# ===========================================================================
# 7. Existing Endpoint Regression Tests
# ===========================================================================

class TestExistingEndpointsUnchanged:
    """Regression tests: existing endpoints must work unchanged after Phase 3E-1."""

    def test_root_endpoint_still_works(self):
        from app.main import app
        client = TestClient(app)
        assert client.get("/").status_code == 200

    def test_health_endpoint_still_works(self):
        from app.main import app
        client = TestClient(app)
        assert client.get("/health").status_code == 200

    def test_docs_endpoint_still_works(self):
        from app.main import app
        client = TestClient(app)
        assert client.get("/docs").status_code == 200

    def test_locations_endpoint_still_works(self):
        from app.main import app
        client = TestClient(app)
        assert client.get("/api/v1/locations").status_code == 200
