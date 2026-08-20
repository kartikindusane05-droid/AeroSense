from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
import logging

from app.config import settings
from app.locations import get_monitored_locations
from app.routes.environmental import router as environmental_router
from app.routes.database import router as database_router
from app.routes.history import router as history_router
from app.routes.scheduler import router as scheduler_router
from app.routes.analytics import router as analytics_router
from app.routes.trends import router as trends_router
from app.routes.aqi_insights import router as aqi_insights_router
from app.routes.alerts import router as alerts_router
from app.routes.anomalies import router as anomalies_router
from app.routes.dashboard import router as dashboard_router
from app.routes.live_dashboard import router as live_dashboard_router
from app.routes.forecast import router as forecast_router
from app.routes.predictive_insights import router as predictive_insights_router

from app.scheduler import start_scheduler, stop_scheduler, is_scheduler_running

logger = logging.getLogger("aerosense.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan manager: handles startup and shutdown events."""
    # --- Startup ---
    if settings.scheduler_enabled:
        logger.info("Scheduler is enabled — starting background scheduler...")
        try:
            start_scheduler()
        except Exception as exc:
            logger.error(
                "Failed to start background scheduler during startup: %s",
                type(exc).__name__,
                exc_info=True,
            )
    else:
        logger.info("Scheduler is disabled (AEROSENSE_SCHEDULER_ENABLED=false). No automatic collection.")

    yield  # Application runs

    # --- Shutdown ---
    try:
        if is_scheduler_running():
            logger.info("Application shutting down — stopping background scheduler...")
            stop_scheduler()
    except Exception as exc:
        logger.error(
            "Error stopping background scheduler during shutdown: %s",
            type(exc).__name__,
            exc_info=True,
        )


app = FastAPI(
    title="AeroSense Backend API",
    description="Intelligent Air Quality Monitoring, Anomaly Detection & Forecasting System",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Register routers
app.include_router(environmental_router)
app.include_router(database_router)
app.include_router(history_router)
app.include_router(scheduler_router)
app.include_router(analytics_router)
app.include_router(trends_router)
app.include_router(aqi_insights_router)
app.include_router(alerts_router)
app.include_router(anomalies_router)
app.include_router(live_dashboard_router)
app.include_router(dashboard_router)
app.include_router(forecast_router)
app.include_router(predictive_insights_router)


# Enable CORS (Configurable via AEROSENSE_ALLOWED_ORIGINS environment variable)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    Production-safe global unhandled exception handler.
    Logs full tracebacks internally without leaking secrets, connection strings,
    or database credentials to clients.
    """
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    logger.error(
        "Unhandled exception processing %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.get("/", tags=["General"])
def read_root():
    """Root endpoint confirming AeroSense backend is operational."""
    return {
        "message": "AeroSense backend is running"
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint returning system and scheduler status."""
    return {
        "status": "healthy",
        "service": "AeroSense Backend",
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_key_configured": settings.is_api_key_configured(),
        "database_configured": settings.is_database_configured(),
        "monitored_locations_count": len(get_monitored_locations()),
        "scheduler_enabled": settings.scheduler_enabled,
        "scheduler_running": is_scheduler_running(),
    }
