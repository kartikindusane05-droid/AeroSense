"""
backend/app/routes/predictive_insights.py
-------------------------------------------
FastAPI routes for Phase 4E — Predictive Environmental Intelligence.
Endpoint: GET /api/v1/predictive-insights/{location}
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.schemas.predictive_insights import PredictiveInsightsResponse
from app.services.predictive_insights import PredictiveInsightsService

router = APIRouter(prefix="/api/v1", tags=["Predictive Intelligence"])


@router.get(
    "/predictive-insights/{location}",
    response_model=PredictiveInsightsResponse,
    summary="Predictive Environmental Intelligence Report",
    description=(
        "Synthesizes historical anomaly patterns, latest readings, and short-term "
        "time-series forecasts into a unified environmental condition, primary risk assessment, "
        "outlook narrative, and actionable recommendation. "
        "Reads strictly from PostgreSQL; executes 0 external OpenWeather API calls."
    ),
)
def get_location_predictive_insights(
    location: str,
    db: Session = Depends(get_db),
) -> PredictiveInsightsResponse:
    """Generate consolidated predictive environmental intelligence for a monitored location."""
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    service = PredictiveInsightsService(db)
    return service.get_predictive_insights(target_location.name)
