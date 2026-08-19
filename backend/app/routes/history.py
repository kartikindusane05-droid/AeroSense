"""
backend/app/routes/history.py
------------------------------
FastAPI endpoints for historical environmental data retrieval from PostgreSQL.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.schemas.environmental_reading import (
    HistoricalReadingsResponse,
    LatestReadingResponse,
)

router = APIRouter(prefix="/api/v1", tags=["Historical Data"])


@router.get(
    "/history/{location}",
    response_model=HistoricalReadingsResponse,
    summary="Get Historical Environmental Readings for Location",
    description=(
        "Retrieves previously stored historical environmental observations from PostgreSQL. "
        "Supports limit-based queries (returns newest first) and timezone-aware start/end time-range queries (returns oldest first). "
        "Does NOT call OpenWeather."
    ),
)
def get_historical_readings(
    location: str,
    limit: int = Query(20, ge=1, le=100, description="Maximum number of records to return (1-100)"),
    start: Optional[datetime] = Query(None, description="Start timestamp (must include timezone)"),
    end: Optional[datetime] = Query(None, description="End timestamp (must include timezone)"),
    db: Session = Depends(get_db),
) -> HistoricalReadingsResponse:
    """
    Retrieve stored environmental readings for a monitored location.
    
    If no start/end range is provided, returns recent records newest first (timestamp DESC).
    If start/end range is provided, returns records in range oldest first (timestamp ASC).
    """
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # Timezone validation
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

    # Date range validation
    if start is not None and end is not None and start > end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start timestamp cannot be later than end timestamp.",
        )

    repo = EnvironmentalReadingRepository(db)

    if start is not None or end is not None:
        readings = repo.get_readings_in_range(
            location_name=target_location.name,
            start=start,
            end=end,
            limit=limit,
        )
    else:
        readings = repo.get_recent_readings(
            location_name=target_location.name,
            limit=limit,
        )

    return HistoricalReadingsResponse(
        location=target_location.name,
        count=len(readings),
        readings=readings,
    )


@router.get(
    "/history/{location}/latest",
    response_model=LatestReadingResponse,
    summary="Get Latest Stored Environmental Reading for Location",
    description=(
        "Retrieves the single most recent stored environmental reading from PostgreSQL for a monitored location. "
        "Does NOT call OpenWeather. Returns 404 if no stored observations exist."
    ),
)
def get_latest_historical_reading(
    location: str,
    db: Session = Depends(get_db),
) -> LatestReadingResponse:
    """
    Retrieve the newest stored environmental reading for a monitored location.
    """
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    repo = EnvironmentalReadingRepository(db)
    latest = repo.get_latest_reading(location_name=target_location.name)

    if not latest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No stored historical environmental observations found for location '{target_location.name}'.",
        )

    return LatestReadingResponse(
        location=target_location.name,
        reading=latest,
    )
