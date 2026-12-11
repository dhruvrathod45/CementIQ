"""FastAPI application entry point for CementIQ."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    alerts,
    analytics,
    auth,
    dashboard,
    equipment,
    maintenance,
    predictions,
    sensors,
    simulator,
    ws,
)
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.redis_client import redis_manager
from app.db.session import check_database_health
from app.ml.service import ml_service
from app.simulator.sensor_simulator import sensor_simulator

settings = get_settings()
logger = setup_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s backend (env=%s)", settings.app_name, settings.environment)
    await redis_manager.initialize()
    try:
        ml_service.ensure_loaded()
    except Exception as exc:
        logger.warning("ML model warm-up deferred or failed: %s", exc)

    if settings.simulator_auto_start:
        await sensor_simulator.start()

    yield

    await sensor_simulator.stop()
    await redis_manager.close()
    logger.info("CementIQ backend shutdown complete.")


app = FastAPI(
    title="CementIQ Industrial Intelligence API",
    description=(
        "AI-Powered Cement Plant Intelligence & Predictive Maintenance Prototype API. "
        "Note: Uses synthetic/simulated educational sensor telemetry and prototype ML models."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "detail": exc.errors(),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "detail": "An unexpected internal error occurred.",
        },
    )


@app.get("/health", tags=["System"])
def health_check() -> dict:
    """Liveness probe."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.environment,
        "is_simulated_data": True,
    }


@app.get("/ready", tags=["System"])
async def readiness_check() -> JSONResponse:
    """Readiness probe verifying DB, Redis/cache, and ML model availability."""
    db_ok = check_database_health()
    redis_ok = await redis_manager.ping()
    ml_ok = True
    try:
        ml_service.ensure_loaded()
    except Exception:
        ml_ok = False

    ready = db_ok and redis_ok and ml_ok
    payload = {
        "status": "ready" if ready else "degraded",
        "checks": {
            "database": db_ok,
            "redis": redis_ok,
            "redis_mode": redis_manager.mode,
            "ml_model": ml_ok,
        },
    }
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )


# Versioned REST API v1
app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(dashboard.router, prefix=settings.api_v1_prefix)
app.include_router(equipment.router, prefix=settings.api_v1_prefix)
app.include_router(sensors.router, prefix=settings.api_v1_prefix)
app.include_router(predictions.router, prefix=settings.api_v1_prefix)
app.include_router(alerts.router, prefix=settings.api_v1_prefix)
app.include_router(maintenance.router, prefix=settings.api_v1_prefix)
app.include_router(analytics.router, prefix=settings.api_v1_prefix)
app.include_router(simulator.router, prefix=settings.api_v1_prefix)

# WebSocket routes
app.include_router(ws.router)

