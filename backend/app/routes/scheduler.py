"""
backend/app/routes/scheduler.py
--------------------------------
Status endpoint for background scheduler health.
Phase 3E-2: extended with last_run status fields.
"""

from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from app.config import settings
from app.scheduler import is_scheduler_running, get_scheduler_last_run_status

router = APIRouter(prefix="/api/v1", tags=["Scheduler"])


class SchedulerHealthResponse(BaseModel):
    """Response model for scheduler health check."""
    enabled: bool
    running: bool
    interval_minutes: int
    last_run_at: Optional[str] = None
    last_run_success_count: Optional[int] = None
    last_run_failure_count: Optional[int] = None
    last_successful_run_at: Optional[str] = None
    last_failed_run_at: Optional[str] = None
    last_run_status: Optional[str] = None
    total_cycles_executed: int = 0

    model_config = ConfigDict(from_attributes=True)


@router.get(
    "/scheduler/health",
    response_model=SchedulerHealthResponse,
    summary="Get Scheduler Health Status",
    description=(
        "Returns configuration and operational status of the background scheduler. "
        "last_run_at, last_run_success_count, and last_run_failure_count are null "
        "before any collection cycle has completed."
    ),
)
def get_scheduler_health() -> SchedulerHealthResponse:
    """Retrieve scheduler status including last collection cycle results."""
    try:
        interval = settings.scheduler_interval_minutes
    except ValueError:
        interval = 30

    last_run = get_scheduler_last_run_status()

    return SchedulerHealthResponse(
        enabled=settings.scheduler_enabled,
        running=is_scheduler_running(),
        interval_minutes=interval,
        last_run_at=last_run.get("last_run_at"),
        last_run_success_count=last_run.get("last_run_success_count"),
        last_run_failure_count=last_run.get("last_run_failure_count"),
        last_successful_run_at=last_run.get("last_successful_run_at"),
        last_failed_run_at=last_run.get("last_failed_run_at"),
        last_run_status=last_run.get("last_run_status"),
        total_cycles_executed=last_run.get("total_cycles_executed", 0),
    )
