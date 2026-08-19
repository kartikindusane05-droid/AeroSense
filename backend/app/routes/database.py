"""
backend/app/routes/database.py  --  Phase 3A: Database Health Endpoint

Provides:
  GET /api/v1/database/health

A lightweight endpoint that tests the PostgreSQL connection.
Never exposes DATABASE_URL, passwords, connection strings, or stack traces.
"""

from fastapi import APIRouter, Response
from app.database import check_database_connection

router = APIRouter(prefix="/api/v1", tags=["Database"])


@router.get(
    "/database/health",
    summary="Database Health Check",
    description=(
        "Tests the PostgreSQL connection by executing a lightweight SELECT 1 query. "
        "Returns HTTP 200 when healthy, HTTP 503 when the database is unreachable. "
        "Never exposes credentials or connection details."
    ),
)
def database_health(response: Response) -> dict:
    """
    Check PostgreSQL connectivity for the aerosense database.

    Success (HTTP 200):
        {"status": "healthy", "database": "aerosense"}

    Failure (HTTP 503):
        {"status": "unhealthy", "error": "<safe message>"}
    """
    is_healthy = check_database_connection()

    if is_healthy:
        return {
            "status": "healthy",
            "database": "aerosense",
        }

    # Database is unreachable -- return a safe, credential-free error
    response.status_code = 503
    return {
        "status": "unhealthy",
        "error": (
            "PostgreSQL database is unreachable. "
            "Verify that PostgreSQL is running on localhost:5432 "
            "and that the connection string is correctly configured in backend/.env."
        ),
    }
