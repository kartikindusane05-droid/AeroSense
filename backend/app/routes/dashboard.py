"""
backend/app/routes/dashboard.py
---------------------------------
FastAPI endpoint for the Phase 3F-5 Environmental Dashboard Summary.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.services.dashboard import DashboardSummaryService
from app.schemas.dashboard import DashboardSummaryResponse

router = APIRouter(prefix="/api/v1", tags=["Dashboard"])


@router.get(
    "/dashboard/{location}",
    response_model=DashboardSummaryResponse,
    summary="Get Environmental Dashboard Summary for Location",
    description=(
        "Returns a consolidated environmental dashboard summary for a monitored location "
        "including the latest reading snapshot, AQI risk insight, active alerts, and "
        "historical aggregate statistics. "
        "All data is sourced exclusively from PostgreSQL — no OpenWeather API calls are made. "
        "Returns 404 if the location is not monitored. "
        "Returns has_data=false with empty blocks when no historical reading exists."
    ),
)
def get_dashboard_summary(
    location: str,
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Aggregate dashboard summary for a monitored location from PostgreSQL."""
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    service = DashboardSummaryService(db)
    return service.get_dashboard_summary(location_name=target_location.name)
