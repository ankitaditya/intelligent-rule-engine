"""
FastAPI Application

Main application factory and configuration for the Intelligent Rule Engine API.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from src.api.config import settings, validate_settings
from src.api.exceptions import APIException
from src.api.routes import evaluate, criteria, monitoring, ai, datasets, auth, rule_sets
from src.api.batch_routes import router as batch_router
from src.batch_processing.metrics import get_metrics, get_health_check

logger = logging.getLogger(__name__)


# Global state for metrics
class AppMetrics:
    """Application metrics tracking"""

    def __init__(self):
        self.total_evaluations = 0
        self.total_errors = 0
        self.start_time = datetime.now()

    def get_uptime_seconds(self) -> int:
        return int((datetime.now() - self.start_time).total_seconds())


app_metrics = AppMetrics()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    validate_settings()
    
    # Initialize CosmosDB
    try:
        from src.api.dependencies import initialize_cosmos, shutdown_cosmos
        initialize_cosmos()
        logger.info("CosmosDB initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize CosmosDB: {e}")
        raise
    
    # Initialize metrics
    metrics = get_metrics()
    metrics.set_system_ready(True)
    logger.info("Batch processing metrics initialized")
    
    logger.info("Application started successfully")
    yield
    # Shutdown
    logger.info("Shutting down application")
    logger.info(f"Total evaluations: {app_metrics.total_evaluations}")
    logger.info(f"Total errors: {app_metrics.total_errors}")
    
    # Shutdown CosmosDB
    try:
        shutdown_cosmos()
        logger.info("CosmosDB connection closed")
    except Exception as e:
        logger.error(f"Error during CosmosDB shutdown: {e}")
    
    # Shutdown metrics
    metrics.set_system_ready(False)
    logger.info("Batch processing metrics shutdown")


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Production Rule Engine with CosmosDB, Multi-Format Input, and Investigation Mode",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_credentials,
        allow_methods=settings.cors_methods,
        allow_headers=settings.cors_headers,
    )

    # Compress responses > 500 bytes
    app.add_middleware(GZipMiddleware, minimum_size=500)

    # Add custom middleware for logging
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Log all HTTP requests and responses"""
        start_time = datetime.now()

        # Process request
        response = await call_next(request)

        # Calculate duration
        duration_ms = (datetime.now() - start_time).total_seconds() * 1000

        # Log request
        logger.debug(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - Duration: {duration_ms:.2f}ms"
        )

        # Track metrics
        if 200 <= response.status_code < 300:
            if "evaluate" in request.url.path:
                app_metrics.total_evaluations += 1
        else:
            app_metrics.total_errors += 1

        return response

    # Add exception handler for custom exceptions
    @app.exception_handler(APIException)
    async def api_exception_handler(request: Request, exc: APIException):
        """Handle custom API exceptions"""
        logger.error(f"API Exception: {exc.error_code} - {exc.detail}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": exc.detail,
                "data": exc.data,
                "timestamp": datetime.now().isoformat(),
            },
        )

    # Add global exception handler
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle general exceptions"""
        logger.exception(f"Unhandled exception: {exc}")
        app_metrics.total_errors += 1
        return JSONResponse(
            status_code=500,
            content={
                "error": "INTERNAL_ERROR",
                "message": "An internal error occurred",
                "timestamp": datetime.now().isoformat(),
            },
        )

    # Include routers
    app.include_router(evaluate.router, prefix="/api/v1", tags=["Evaluation"])
    app.include_router(criteria.router, prefix="/api/v1", tags=["Criteria"])
    app.include_router(datasets.router, prefix="/api/v1", tags=["Datasets"])
    app.include_router(monitoring.router, prefix="/api/v1", tags=["Monitoring"])
    app.include_router(ai.router, tags=["AI Rule Builder"])
    app.include_router(auth.router, prefix="/api/v1", tags=["Authentication"])
    app.include_router(rule_sets.router, prefix="/api/v1", tags=["Rule Sets"])
    # app.include_router(batch_router, tags=["Batch Processing"])

    # Root endpoint
    # @app.get("/")
    # async def root():
    #     """Root endpoint"""
    #     return {
    #         "message": f"Welcome to {settings.app_name}",
    #         "version": settings.app_version,
    #         "phase": settings.phase,
    #         "documentation": "/docs",
    #     }

    return app


# Create app instance
app = create_app()
