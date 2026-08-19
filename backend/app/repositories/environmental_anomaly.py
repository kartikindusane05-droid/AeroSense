"""
backend/app/repositories/environmental_anomaly.py
--------------------------------------------------
Repository pattern encapsulation for EnvironmentalAnomaly database operations.
Provides methods to persist detected anomalies, query recent anomalies, and handle deduplication.
"""

from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.schemas.anomalies import AnomalyRecord


class EnvironmentalAnomalyRepository:
    """
    Data Access Object / Repository for persisting and querying EnvironmentalAnomaly records.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_existing_anomaly(
        self, location_name: str, timestamp, metric: str
    ) -> Optional[EnvironmentalAnomaly]:
        """Check if an anomaly event for the exact location, timestamp, and metric already exists."""
        return (
            self.db.query(EnvironmentalAnomaly)
            .filter(
                func.lower(EnvironmentalAnomaly.location_name) == func.lower(location_name),
                EnvironmentalAnomaly.timestamp == timestamp,
                func.lower(EnvironmentalAnomaly.metric) == func.lower(metric),
            )
            .first()
        )

    def create_anomaly(
        self,
        record: AnomalyRecord,
        location_name: str,
        country: str = "India",
    ) -> Optional[EnvironmentalAnomaly]:
        """
        Persists a single AnomalyRecord into the database.
        Returns the created entity, or existing entity if duplicate.
        """
        existing = self.get_existing_anomaly(
            location_name=location_name,
            timestamp=record.timestamp,
            metric=record.metric,
        )
        if existing:
            return existing

        entity = EnvironmentalAnomaly(
            location_name=location_name,
            country=country,
            metric=record.metric,
            unit=record.unit,
            timestamp=record.timestamp,
            observed_value=record.observed_value,
            baseline=record.baseline,
            deviation=record.deviation,
            z_score=record.z_score,
            severity=record.severity,
            message=record.message,
        )

        try:
            self.db.add(entity)
            self.db.commit()
            self.db.refresh(entity)
            return entity
        except IntegrityError:
            self.db.rollback()
            return self.get_existing_anomaly(
                location_name=location_name,
                timestamp=record.timestamp,
                metric=record.metric,
            )
        except Exception:
            self.db.rollback()
            raise

    def save_anomalies(
        self,
        anomalies: List[AnomalyRecord],
        location_name: str,
        country: str = "India",
    ) -> int:
        """
        Persists a list of detected AnomalyRecord items for a location, automatically
        deduplicating against already stored anomaly records.
        
        Returns the number of newly created anomaly records.
        """
        new_count = 0
        for record in anomalies:
            existing = self.get_existing_anomaly(
                location_name=location_name,
                timestamp=record.timestamp,
                metric=record.metric,
            )
            if existing:
                continue

            entity = EnvironmentalAnomaly(
                location_name=location_name,
                country=country,
                metric=record.metric,
                unit=record.unit,
                timestamp=record.timestamp,
                observed_value=record.observed_value,
                baseline=record.baseline,
                deviation=record.deviation,
                z_score=record.z_score,
                severity=record.severity,
                message=record.message,
            )
            try:
                self.db.add(entity)
                self.db.commit()
                new_count += 1
            except IntegrityError:
                self.db.rollback()
            except Exception:
                self.db.rollback()
                raise

        return new_count

    def get_recent_anomalies(
        self,
        location_name: str,
        limit: int = 20,
        metric: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[EnvironmentalAnomaly]:
        """
        Retrieves recent stored anomalies for a location ordered newest first (timestamp DESC).
        The limit is clamped between 1 and 100.
        Optional metric and severity filters.
        """
        safe_limit = max(1, min(limit, 100))
        query = self.db.query(EnvironmentalAnomaly).filter(
            func.lower(EnvironmentalAnomaly.location_name) == func.lower(location_name)
        )

        if metric:
            query = query.filter(
                func.lower(EnvironmentalAnomaly.metric) == func.lower(metric)
            )

        if severity:
            query = query.filter(
                func.lower(EnvironmentalAnomaly.severity) == func.lower(severity)
            )

        return (
            query.order_by(EnvironmentalAnomaly.timestamp.desc())
            .limit(safe_limit)
            .all()
        )

    def count(self, location_name: Optional[str] = None) -> int:
        """Count total stored anomalies, optionally filtered by location."""
        query = self.db.query(EnvironmentalAnomaly)
        if location_name:
            query = query.filter(
                func.lower(EnvironmentalAnomaly.location_name) == func.lower(location_name)
            )
        return query.count()
