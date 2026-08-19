"""
backend/app/services/environmental_storage.py
----------------------------------------------
Service orchestrating data collection and PostgreSQL persistence for environmental readings.
"""

from typing import Optional
from sqlalchemy.orm import Session

from app.locations import Location
from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.data_collector import DataCollector, EnvironmentalRecord
from app.services.anomalies import AnomalyDetectionService


class EnvironmentalStorageService:
    """
    Storage service responsible for converting EnvironmentalRecords, persisting
    them into PostgreSQL via EnvironmentalReadingRepository, and triggering
    anomaly detection and persistence.
    """

    def __init__(
        self,
        db: Session,
        data_collector: Optional[DataCollector] = None,
        repository: Optional[EnvironmentalReadingRepository] = None,
        anomaly_service: Optional[AnomalyDetectionService] = None,
    ):
        self.db = db
        self.collector = data_collector or DataCollector()
        self.repository = repository or EnvironmentalReadingRepository(db)
        self.anomaly_service = anomaly_service or AnomalyDetectionService(db)

    def collect_and_store(self, location: Location) -> EnvironmentalReading:
        """
        1. Fetches current live environmental data using DataCollector.
        2. Converts EnvironmentalRecord into EnvironmentalReading.
        3. Saves reading to PostgreSQL database via repository.
        4. Detects and persists any environmental anomalies from the updated historical series.
        5. Returns the stored EnvironmentalReading ORM object.

        Raises external service exceptions (APIKeyError, etc.) if data fetch fails.
        Raises database exceptions if persistence fails (transaction is rolled back).
        """
        record: EnvironmentalRecord = self.collector.get_environmental_record(location)
        stored_reading: EnvironmentalReading = self.repository.create_from_record(record)
        
        # Trigger anomaly detection & persistence for this location
        try:
            self.anomaly_service.detect_and_persist(
                location_name=location.name,
                country=location.country,
            )
        except Exception:
            # Anomaly detection error should not prevent reading storage, but transaction state is clean
            pass

        return stored_reading

