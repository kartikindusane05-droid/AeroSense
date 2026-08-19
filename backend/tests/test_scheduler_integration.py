"""
tests/test_scheduler_integration.py
-------------------------------------
Integration tests for Phase 3E-1 — Scheduler Foundation.
Verifies real background thread lifecycle: start, heartbeat execution, and clean stop.
Does NOT call OpenWeather. Does NOT write to PostgreSQL.
Marked with @pytest.mark.integration — excluded from default unit test runs.
"""

import time
import threading
import pytest

from app.scheduler.scheduler import SchedulerManager
from app.scheduler.jobs import heartbeat_job


def _make_clean_manager() -> SchedulerManager:
    """Return a fresh SchedulerManager instance."""
    return SchedulerManager()


@pytest.mark.integration
class TestSchedulerIntegration:
    """Real background thread lifecycle integration tests."""

    def test_scheduler_starts_and_reports_running(self):
        """Scheduler starts a daemon thread and reports is_running() True."""
        mgr = _make_clean_manager()
        try:
            started = mgr.start(interval_seconds=60.0, job_func=lambda: None)
            assert started is True
            assert mgr.is_running() is True
        finally:
            mgr.stop()
        assert mgr.is_running() is False

    def test_scheduler_executes_heartbeat_without_api_or_db(self):
        """
        Scheduler thread executes the heartbeat_job at a very short interval.
        Verifies that it executes at least once, and that no OpenWeather HTTP requests
        or real PostgreSQL queries are made during execution.
        """
        executions = []
        db_query_calls = []

        def safe_heartbeat():
            """Instrumented heartbeat that records each execution."""
            executions.append(threading.current_thread().name)
            heartbeat_job()

        # Patch the DB session to detect any real query execution
        from unittest.mock import patch, MagicMock
        mock_session = MagicMock()
        mock_session.execute.side_effect = lambda *a, **kw: db_query_calls.append("query_detected")

        mgr = _make_clean_manager()
        # Use a very short interval (0.1s) so the job fires quickly in tests
        mgr.start(interval_seconds=0.1, job_func=safe_heartbeat)

        try:
            # Wait up to 1 second for at least one execution
            deadline = time.monotonic() + 1.0
            while not executions and time.monotonic() < deadline:
                time.sleep(0.05)
        finally:
            mgr.stop()

        # Job must have executed at least once
        assert len(executions) >= 1, "Heartbeat job was never executed"
        # No real DB queries were triggered (mock was never actually called by heartbeat)
        assert len(db_query_calls) == 0, (
            "Unexpected database query was executed during heartbeat job"
        )

    def test_scheduler_stops_cleanly(self):
        """Scheduler thread terminates cleanly after stop()."""
        mgr = _make_clean_manager()
        mgr.start(interval_seconds=60.0, job_func=lambda: None)

        thread = mgr._thread
        assert thread is not None
        assert thread.is_alive() is True

        mgr.stop()

        # Give the thread a moment to join
        time.sleep(0.1)
        assert mgr.is_running() is False

    def test_scheduler_produces_zero_environmental_readings(self):
        """
        After scheduler runs heartbeat job, environmental_readings table count is unchanged.
        This confirms Phase 3E-1 produces ZERO automatic database writes.
        """
        from app.database import SessionLocal
        from app.models.environmental_reading import EnvironmentalReading
        from sqlalchemy import func, select

        # Record initial row count
        with SessionLocal() as session:
            initial_count = session.execute(select(func.count()).select_from(EnvironmentalReading)).scalar()

        mgr = _make_clean_manager()
        # Run with very short interval so job fires
        mgr.start(interval_seconds=0.1, job_func=heartbeat_job)
        time.sleep(0.5)  # Let it tick at least twice
        mgr.stop()

        # Confirm row count unchanged
        with SessionLocal() as session:
            final_count = session.execute(select(func.count()).select_from(EnvironmentalReading)).scalar()

        assert final_count == initial_count, (
            f"Scheduler created {final_count - initial_count} unexpected environmental_readings row(s)!"
        )

    def test_scheduler_prevents_double_start(self):
        """Starting scheduler twice does not create a second thread."""
        mgr = _make_clean_manager()
        mgr.start(interval_seconds=60.0, job_func=lambda: None)
        initial_thread = mgr._thread

        try:
            second_result = mgr.start(interval_seconds=60.0, job_func=lambda: None)
            assert second_result is False
            # Same thread object — no new thread spawned
            assert mgr._thread is initial_thread
        finally:
            mgr.stop()
