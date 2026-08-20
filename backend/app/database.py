"""
backend/app/database.py  --  Phase 3A: PostgreSQL Connection Layer

Provides:
  - SQLAlchemy 2.x engine configured from DATABASE_URL env variable
  - SessionLocal factory for database sessions
  - get_db() FastAPI dependency generator (ready for use in future phases)
  - check_database_connection() lightweight connectivity test (SELECT 1)

No tables, models, or migrations are created here.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase
from typing import Generator

from app.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy 2.x ORM models in AeroSense."""
    pass


def _build_engine():
    """
    Build the SQLAlchemy engine from DATABASE_URL.
    Pool settings are tuned for local development.
    Returns None if DATABASE_URL is not configured so the app
    stays importable in environments that do not have PostgreSQL.
    """
    if not settings.is_database_configured():
        return None

    url = settings.database_url
    return create_engine(
        url,
        pool_size=5,         # Persistent connections kept in the pool
        max_overflow=10,     # Extra connections allowed beyond pool_size
        pool_pre_ping=True,  # Test connections before checkout (handles stale connections)
        pool_recycle=3600,   # Recycle connections after 1 hour
        connect_args={"connect_timeout": 10},  # Fast failure on unreachable database host
        echo=False,          # Set True temporarily for SQL debugging; never in production
    )


# Module-level engine -- None if DATABASE_URL is not configured
engine = _build_engine()

# Session factory -- bound to the engine when available
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency generator that provides a database session.

    Usage in future route handlers:
        from fastapi import Depends
        from app.database import get_db

        @router.get("/example")
        def example(db: Session = Depends(get_db)):
            ...

    The session is always closed after the request, even on exceptions.
    """
    if engine is None:
        raise RuntimeError(
            "Database is not configured. "
            "Please set DATABASE_URL in backend/.env"
        )
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """
    Perform a lightweight connectivity check against the configured PostgreSQL database.

    Executes: SELECT 1

    Returns:
        True  -- PostgreSQL server is reachable, credentials are correct,
                 and the aerosense database is accessible.
        False -- Connection failed for any reason.

    Never raises or logs the DATABASE_URL, password, or any sensitive credential.
    """
    if engine is None:
        return False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        # Intentionally swallow the exception.
        # The caller (health endpoint) returns a safe error message.
        return False
