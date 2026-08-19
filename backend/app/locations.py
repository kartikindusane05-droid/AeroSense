from typing import List, Optional
from pydantic import BaseModel, Field


class Location(BaseModel):
    """Data model representing a geographic location monitored by AeroSense."""
    name: str
    country: str
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees")


# Pre-configured monitored locations list for Phase 2A
MONITORED_LOCATIONS: List[Location] = [
    Location(name="Nashik", country="India", latitude=20.0059, longitude=73.7898),
    Location(name="Mumbai", country="India", latitude=19.0760, longitude=72.8777),
    Location(name="Pune", country="India", latitude=18.5204, longitude=73.8567),
    Location(name="Delhi", country="India", latitude=28.6139, longitude=77.2090),
    Location(name="Bengaluru", country="India", latitude=12.9716, longitude=77.5946),
]


def get_monitored_locations() -> List[Location]:
    """Retrieve all monitored locations."""
    return MONITORED_LOCATIONS


def get_location_by_name(name: str) -> Optional[Location]:
    """
    Search for a location by its name (case-insensitive).
    Returns None if the location is not found.
    """
    target = name.strip().lower()
    for loc in MONITORED_LOCATIONS:
        if loc.name.lower() == target:
            return loc
    return None
