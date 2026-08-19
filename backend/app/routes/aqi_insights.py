"""
backend/app/routes/aqi_insights.py
----------------------------------
FastAPI endpoint for AQI risk classification and health recommendations computed from PostgreSQL.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.services.aqi_insights import AQIInsightsService
from app.schemas.aqi_insights import AQIInsightResponse

router = APIRouter(prefix="/api/v1", tags=["Insights"])


@router.get(
    "/insights/{location}",
    response_model=AQIInsightResponse,
    summary="Get AQI Risk Insights for Location",
    description=(
        "Retrieves the newest stored environmental reading for a monitored location from PostgreSQL, "
        "maps its AQI value (1-5) to a risk category (Good, Fair, Moderate, Poor, Very Poor), "
        "and provides actionable health recommendations. "
        "Returns 404 if the location is not monitored. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_insights(
    location: str,
    db: Session = Depends(get_db),
) -> AQIInsightResponse:
    """Retrieve AQI risk category and health insights for a monitored location."""
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    service = AQIInsightsService(db)
    return service.get_latest_insights(location_name=target_location.name)
