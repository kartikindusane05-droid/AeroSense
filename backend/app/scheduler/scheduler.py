"""
backend/app/scheduler/scheduler.py
----------------------------------
Lightweight, thread-safe, pure-Python background scheduler manager.
Uses threading.Event and background daemon thread.

Phase 3E-2: adds thread-safe last_run status tracking.
"""

import logging
import threading
from datetime import datetime, timezone
from typing import Callable, Dict, Any, Optional

from app.config import settings

logger = logging.getLogger("aerosense.scheduler")


class SchedulerManager:
    """
    Lightweight background thread scheduler with thread-safe status tracking.
    """

    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._running = False
        self._job_func: Optional[Callable[[], None]] = None
        self._interval_seconds: float = 1800.0

        # Thread-safe status tracking (guarded by _status_lock)
        self._status_lock = threading.Lock()
        self._last_run_at: Optional[datetime] = None
        self._last_successful_run_at: Optional[datetime] = None
        self._last_failed_run_at: Optional[datetime] = None
        self._last_success_count: Optional[int] = None
        self._last_failure_count: Optional[int] = None
        self._last_run_status: Optional[str] = None
        self._total_cycles_executed: int = 0

    # ------------------------------------------------------------------
    # Public read-only state
    # ------------------------------------------------------------------

    def is_running(self) -> bool:
        """Return True if background scheduler thread is running."""
        return self._running and self._thread is not None and self._thread.is_alive()

    def is_enabled(self) -> bool:
        """Return True if scheduler is configured enabled in Settings."""
        return settings.scheduler_enabled

    def get_last_run_status(self) -> Dict[str, Any]:
        """
        Return a safe snapshot of the last collection cycle result.
        All fields are None if no cycle has completed yet.
        Never exposes secrets.
        """
        with self._status_lock:
            last_run_at = self._last_run_at
            last_succ_at = self._last_successful_run_at
            last_fail_at = self._last_failed_run_at
            success = self._last_success_count
            failure = self._last_failure_count
            status = self._last_run_status
            cycles = self._total_cycles_executed

        return {
            "last_run_at": last_run_at.isoformat() if last_run_at else None,
            "last_run_success_count": success,
            "last_run_failure_count": failure,
            "last_successful_run_at": last_succ_at.isoformat() if last_succ_at else None,
            "last_failed_run_at": last_fail_at.isoformat() if last_fail_at else None,
            "last_run_status": status,
            "total_cycles_executed": cycles,
        }

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(
        self,
        interval_seconds: Optional[float] = None,
        job_func: Optional[Callable[[], None]] = None,
    ) -> bool:
        """
        Start the background scheduler loop.
        Interval defaults to settings.scheduler_interval_minutes * 60 seconds.
        Prevents starting multiple scheduler threads.
        Default job is collect_environmental_data (Phase 3E-2).
        """
        with self._lock:
            if self.is_running():
                logger.warning("Scheduler start called, but scheduler is already running.")
                return False

            # Resolve interval
            if interval_seconds is None:
                interval_minutes = settings.scheduler_interval_minutes
                self._interval_seconds = float(interval_minutes * 60)
            else:
                if interval_seconds <= 0:
                    raise ValueError("Interval seconds must be greater than 0.")
                self._interval_seconds = float(interval_seconds)

            # Resolve job — default is the real collection job
            if job_func is not None:
                self._job_func = job_func
            elif self._job_func is None:
                from app.scheduler.jobs import collect_environmental_data
                self._job_func = collect_environmental_data

            self._stop_event.clear()
            self._running = True
            self._thread = threading.Thread(
                target=self._run_loop,
                name="AeroSenseSchedulerThread",
                daemon=True,
            )
            self._thread.start()
            logger.info(
                f"AeroSense background scheduler started "
                f"(interval: {self._interval_seconds}s, "
                f"job: {getattr(self._job_func, '__name__', str(self._job_func))})."
            )
            return True

    def _run_loop(self) -> None:
        """Worker loop executed inside background daemon thread."""
        while not self._stop_event.is_set():
            # Execute job immediately on first cycle, and after each interval
            if self._job_func:
                try:
                    result = self._job_func()
                    now = datetime.now(timezone.utc)
                    if result is not None and hasattr(result, "successful"):
                        with self._status_lock:
                            self._last_run_at = now
                            self._last_success_count = result.successful
                            self._last_failure_count = result.failed
                            self._total_cycles_executed += 1
                            if result.failed == 0 and result.successful > 0:
                                self._last_run_status = "success"
                                self._last_successful_run_at = now
                            elif result.successful > 0 and result.failed > 0:
                                self._last_run_status = "partial_failure"
                                self._last_successful_run_at = now
                                self._last_failed_run_at = now
                            else:
                                self._last_run_status = "failed"
                                self._last_failed_run_at = now
                except Exception as exc:
                    now = datetime.now(timezone.utc)
                    with self._status_lock:
                        self._last_run_at = now
                        self._last_failed_run_at = now
                        self._last_run_status = "failed"
                        self._total_cycles_executed += 1
                    logger.error(
                        f"Unhandled error in scheduled job "
                        f"({type(exc).__name__}). Cycle skipped."
                    )

            # Wait for interval, or until stop_event is set
            stopped = self._stop_event.wait(timeout=self._interval_seconds)
            if stopped:
                break

        self._running = False

    def stop(self) -> bool:
        """Cleanly stop the background scheduler thread."""
        with self._lock:
            if not self._running or self._thread is None:
                self._running = False
                return False

            logger.info("Stopping AeroSense background scheduler...")
            self._stop_event.set()
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=5.0)
            self._running = False
            self._thread = None
            logger.info("AeroSense background scheduler stopped cleanly.")
            return True


# Global singleton instance
scheduler_manager = SchedulerManager()


def start_scheduler(
    interval_seconds: Optional[float] = None,
    job_func: Optional[Callable[[], None]] = None,
) -> bool:
    """Helper function to start global scheduler manager."""
    return scheduler_manager.start(interval_seconds=interval_seconds, job_func=job_func)


def stop_scheduler() -> bool:
    """Helper function to stop global scheduler manager."""
    return scheduler_manager.stop()


def is_scheduler_running() -> bool:
    """Helper function to check if global scheduler manager is running."""
    return scheduler_manager.is_running()


def is_scheduler_enabled() -> bool:
    """Helper function to check if scheduler is enabled in settings."""
    return scheduler_manager.is_enabled()


def get_scheduler_last_run_status() -> Dict[str, Any]:
    """Helper function to get last collection cycle status from global manager."""
    return scheduler_manager.get_last_run_status()
