"""
backend/app/routes/analytics.py
--------------------------------
FastAPI endpoint for location environmental analytics computed from PostgreSQL.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.services.analytics import AnalyticsService
from app.schemas.analytics import LocationAnalyticsResponse

router = APIRouter(prefix="/api/v1", tags=["Analytics"])


@router.get(
    "/analytics/{location}",
    response_model=LocationAnalyticsResponse,
    summary="Get Environmental Analytics for Location",
    description=(
        "Calculates aggregate statistics (averages for pollutants/weather, min/max PM2.5, "
        "and reading count) from historical PostgreSQL environmental readings. "
        "Returns 404 if the location is not monitored. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_analytics(
    location: str,
    db: Session = Depends(get_db),
) -> LocationAnalyticsResponse:
    """Retrieve aggregate environmental analytics for a monitored location."""
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    service = AnalyticsService(db)
    return service.get_location_analytics(location_name=target_location.name)
