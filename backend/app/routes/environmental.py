from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import Location, get_monitored_locations, get_location_by_name
from app.schemas.environmental_reading import CollectionResponse
from app.services.data_collector import DataCollector, EnvironmentalRecord
from app.services.environmental_storage import EnvironmentalStorageService
from app.services.exceptions import (
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
    ExternalAPIError,
)

router = APIRouter(prefix="/api/v1", tags=["Environmental Data"])


@router.get(
    "/locations",
    response_model=List[Location],
    summary="Get Monitored Locations",
    description="Returns all geographic locations currently monitored by AeroSense.",
)
def get_locations() -> List[Location]:
    """Retrieve all pre-configured monitored locations without calling external APIs."""
    return get_monitored_locations()


@router.get(
    "/data/{location}",
    response_model=EnvironmentalRecord,
    summary="Get Current Environmental Data for Location",
    description="Retrieves live air quality and current weather metrics for a monitored location without storing them.",
)
def get_environmental_data_for_location(location: str) -> EnvironmentalRecord:
    """
    Fetch and combine real-time air quality and weather metrics for the specified location name.
    
    Location matching is user-friendly and case-insensitive (e.g. 'nashik' resolves to 'Nashik, India').
    Note: This endpoint is strictly read-only and does not persist records into PostgreSQL.
    """
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    collector = DataCollector()
    try:
        return collector.get_environmental_record(target_location)
    except APIKeyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="External service API key configuration error.",
        )
    except APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Timeout requesting external environmental data.",
        )
    except APINotAvailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External environmental service is currently unavailable.",
        )
    except InvalidAPIResponseError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Invalid response payload received from external environmental service.",
        )
    except ExternalAPIError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to retrieve external environmental data.",
        )


@router.post(
    "/data/{location}/collect",
    response_model=CollectionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Collect and Store Environmental Reading for Location",
    description=(
        "Retrieves real-time air quality and weather data for a location via OpenWeather, "
        "stores the observation in the PostgreSQL database, and returns the persisted record."
    ),
)
def collect_and_store_environmental_data(
    location: str,
    db: Session = Depends(get_db),
) -> CollectionResponse:
    """
    Manually trigger data collection and PostgreSQL storage for a monitored location.
    
    Location matching is case-insensitive (e.g. 'nashik' resolves to 'Nashik, India').
    """
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    storage_service = EnvironmentalStorageService(db=db)
    try:
        stored_reading = storage_service.collect_and_store(target_location)
        return CollectionResponse(
            message="Environmental reading collected and stored successfully",
            reading=stored_reading,
        )
    except APIKeyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="External service API key configuration error.",
        )
    except APITimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Timeout requesting external environmental data.",
        )
    except APINotAvailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="External environmental service is currently unavailable.",
        )
    except InvalidAPIResponseError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Invalid response payload received from external environmental service.",
        )
    except ExternalAPIError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to retrieve external environmental data.",
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database persistence error while storing environmental reading.",
        )
