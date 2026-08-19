"""
backend/app/routes/trends.py
-----------------------------
FastAPI endpoint for time-series environmental trend queries from PostgreSQL.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.services.trends import TrendsService, SUPPORTED_METRICS
from app.schemas.trends import TrendResponse

router = APIRouter(prefix="/api/v1", tags=["Trends"])


@router.get(
    "/trends/{location}",
    response_model=TrendResponse,
    summary="Get Time-Series Environmental Trends for Location",
    description=(
        "Retrieves chronological time-series observations (oldest -> newest) for a specific metric "
        "from historical PostgreSQL readings. "
        "Supports metric selection, limit clamping (1-100), and timezone-aware start/end filtering. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_trends(
    location: str,
    metric: str = Query("pm25", description="Metric to query (e.g. pm25, pm10, temperature, aqi)"),
    limit: int = Query(50, description="Maximum number of observations to return (1-100)"),
    start: Optional[datetime] = Query(None, description="Start timestamp (must include timezone)"),
    end: Optional[datetime] = Query(None, description="End timestamp (must include timezone)"),
    db: Session = Depends(get_db),
) -> TrendResponse:
    """Retrieve time-series environmental trends for a monitored location."""
    # 1. Location validation
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # 2. Limit validation
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100.",
        )

    # 3. Metric validation
    metric_key = metric.strip().lower()
    if metric_key not in SUPPORTED_METRICS:
        supported_str = ", ".join(sorted(SUPPORTED_METRICS.keys()))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported metric '{metric}'. Supported metrics: {supported_str}.",
        )

    # 4. Timezone validation
    if start is not None and start.tzinfo is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start timestamp must include timezone information.",
        )
    if end is not None and end.tzinfo is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End timestamp must include timezone information.",
        )

    # 5. Date range validation
    if start is not None and end is not None and start > end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start timestamp cannot be later than end timestamp.",
        )

    service = TrendsService(db)
    return service.get_location_trends(
        location_name=target_location.name,
        metric=metric_key,
        limit=limit,
        start=start,
        end=end,
    )
