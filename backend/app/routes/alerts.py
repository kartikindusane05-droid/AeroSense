"""
backend/app/routes/alerts.py
-----------------------------
FastAPI endpoint for environmental alert detection from PostgreSQL readings.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.services.alerts import AlertsService
from app.schemas.alerts import AlertsResponse

router = APIRouter(prefix="/api/v1", tags=["Alerts"])


@router.get(
    "/alerts/{location}",
    response_model=AlertsResponse,
    summary="Get Environmental Alerts for Location",
    description=(
        "Evaluates the newest stored environmental reading from PostgreSQL for a monitored location "
        "and returns any triggered alerts for high PM2.5, PM10, or AQI. "
        "Returns an empty alerts list when all conditions are normal. "
        "Returns 404 if the location is not monitored. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_alerts(
    location: str,
    db: Session = Depends(get_db),
) -> AlertsResponse:
    """Detect environmental alerts for a monitored location from the latest PostgreSQL reading."""
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    service = AlertsService(db)
    return service.get_location_alerts(location_name=target_location.name)
