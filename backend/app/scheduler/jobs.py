"""
backend/app/scheduler/jobs.py
------------------------------
Scheduler jobs for AeroSense.

Phase 3E-1: heartbeat_job() — safe, no side-effects.
Phase 3E-2: collect_environmental_data() — full collection pipeline for all monitored locations.

IMPORTANT:
- No OpenWeather HTTP logic is written here directly.
- No raw SQL is written here directly.
- Secrets (API keys, passwords, DB URLs) are NEVER logged.
- A failure for one location does NOT stop collection for other locations.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.exc import SQLAlchemyError

from app.locations import get_monitored_locations
from app.database import SessionLocal
from app.services.environmental_storage import EnvironmentalStorageService
from app.services.exceptions import ExternalAPIError

logger = logging.getLogger("aerosense.scheduler")


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class CollectionCycleResult:
    """Summary of a single automated collection cycle."""
    attempted: int = 0
    successful: int = 0
    failed: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Phase 3E-1 Heartbeat (kept for backward compatibility)
# ---------------------------------------------------------------------------

def heartbeat_job() -> None:
    """
    Harmless test job confirming the scheduler execution loop is operational.
    Does NOT call external APIs or modify database state.
    """
    logger.info("AeroSense scheduler heartbeat executed")


# ---------------------------------------------------------------------------
# Phase 3E-2 Collection Job
# ---------------------------------------------------------------------------

def collect_environmental_data() -> CollectionCycleResult:
    """
    Automated environmental data collection job.

    Retrieves all monitored locations and for each:
      1. Calls DataCollector to fetch live OpenWeather data.
      2. Calls EnvironmentalStorageService to persist the reading to PostgreSQL.

    A failure for one location is logged and skipped — other locations continue.
    Each cycle creates a fresh database session and closes it cleanly when done.

    Returns a CollectionCycleResult with attempted/successful/failed counts.
    Secrets are never logged.
    """
    result = CollectionCycleResult(
        started_at=datetime.now(timezone.utc),
    )

    locations = get_monitored_locations()
    result.attempted = len(locations)

    logger.info(
        f"Scheduled collection cycle started — {result.attempted} location(s) to process."
    )

    # One DB session for the entire cycle — each location uses a nested try/except
    # so a DB failure for one location doesn't break the session for others.
    db = SessionLocal()
    try:
        for location in locations:
            logger.info(f"Collecting data for: {location.name}")
            try:
                service = EnvironmentalStorageService(db=db)
                service.collect_and_store(location)
                db.commit()  # Commit each successful location individually
                result.successful += 1
                logger.info(f"{location.name} collection successful.")

            except ExternalAPIError as exc:
                # OpenWeather / network failures — safe to log type without secrets
                db.rollback()
                result.failed += 1
                logger.warning(
                    f"{location.name} collection failed (external API error): "
                    f"{type(exc).__name__}"
                )

            except SQLAlchemyError as exc:
                # Database errors — rollback and continue
                db.rollback()
                result.failed += 1
                logger.error(
                    f"{location.name} collection failed (database error): "
                    f"{type(exc).__name__}"
                )

            except Exception as exc:
                # Unexpected programming errors — log type only, never message (may contain secrets)
                db.rollback()
                result.failed += 1
                logger.error(
                    f"{location.name} collection failed (unexpected error): "
                    f"{type(exc).__name__}"
                )
    finally:
        db.close()

    result.completed_at = datetime.now(timezone.utc)
    logger.info(
        f"Scheduled collection cycle completed — "
        f"{result.attempted} attempted, "
        f"{result.successful} successful, "
        f"{result.failed} failed."
    )

    return result
