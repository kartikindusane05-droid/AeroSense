"""
backend/app/services/aqi_insights.py
------------------------------------
Service for evaluating OpenWeather AQI (1-5) risk categories and health recommendations.
"""

from typing import Dict, Tuple, Optional
from sqlalchemy.orm import Session

from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.schemas.aqi_insights import AQIInsightResponse


# AQI value -> (Category name, Description, Recommendation)
AQI_RISK_MAP: Dict[int, Tuple[str, str, str]] = {
    1: (
        "Good",
        "Air quality is satisfactory, posing little to no health risk.",
        "Ideal conditions for all outdoor activities.",
    ),
    2: (
        "Fair",
        "Air quality is acceptable for the general public.",
        "Unusually sensitive individuals should consider limiting prolonged outdoor exertion.",
    ),
    3: (
        "Moderate",
        "Air quality is moderate; sensitive groups may experience health effects.",
        "Sensitive groups (children, elderly, asthmatics) should reduce heavy outdoor exertion.",
    ),
    4: (
        "Poor",
        "Air quality is poor; general population may begin to experience health effects.",
        "Limit prolonged outdoor exposure and avoid strenuous outdoor activities.",
    ),
    5: (
        "Very Poor",
        "Air quality is hazardous; emergency health warnings apply to all individuals.",
        "Avoid all outdoor activities, keep windows closed, and remain indoors.",
    ),
}


def get_aqi_info(aqi: int) -> Tuple[str, str, str]:
    """
    Returns (category, description, recommendation) for AQI integer 1-5.
    Raises ValueError for AQI values outside 1-5 range.
    """
    if aqi not in AQI_RISK_MAP:
        raise ValueError(f"Invalid AQI value '{aqi}'. AQI must be an integer between 1 and 5.")
    return AQI_RISK_MAP[aqi]


class AQIInsightsService:
    """
    Service retrieving latest stored reading for a location and returning AQI risk category & insights.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = EnvironmentalReadingRepository(db)

    def get_latest_insights(self, location_name: str) -> AQIInsightResponse:
        """
        Retrieves the newest stored EnvironmentalReading for location_name and generates AQI risk insights.

        Reads strictly from PostgreSQL. Does NOT call OpenWeather APIs.
        Returns has_data=False if no reading or missing AQI.
        """
        reading = self.repository.get_latest_reading(location_name)

        if not reading or reading.aqi is None:
            return AQIInsightResponse(
                location=location_name,
                has_data=False,
                message=f"No stored historical environmental reading with AQI found for location '{location_name}'.",
            )

        try:
            category, description, recommendation = get_aqi_info(reading.aqi)
        except ValueError:
            return AQIInsightResponse(
                location=location_name,
                has_data=False,
                message=f"Stored reading has invalid AQI value '{reading.aqi}'.",
            )

        return AQIInsightResponse(
            location=location_name,
            has_data=True,
            reading_id=reading.id,
            timestamp=reading.timestamp,
            aqi=reading.aqi,
            category=category,
            description=description,
            recommendation=recommendation,
        )
