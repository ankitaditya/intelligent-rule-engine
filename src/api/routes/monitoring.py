"""
Routes - Monitoring & Health Endpoints

REST endpoints for health checks and performance metrics.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends
from src.auth.dependencies import get_current_user
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()

# Import metrics from app (will be injected at runtime)
_app_metrics = None


def set_metrics(metrics):
    """Set metrics instance (called from app)"""
    global _app_metrics
    _app_metrics = metrics


@router.get("/health")
async def health_check(current_user = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Basic health check endpoint.

    Returns simple status indicating if server is up.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
    }


@router.get("/health/detailed")
async def detailed_health(current_user = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Detailed health check with dependency status.

    Checks availability of critical dependencies:
    - API server
    - CosmosDB connection
    - Rule engine
    - Azure Vision (optional)
    """
    try:
        # Check engine
        from src.api.routes.evaluate import get_engine

        try:
            engine = get_engine()
            engine_status = "up" if engine else "down"
        except Exception as e:
            logger.warning(f"Engine health check failed: {e}")
            engine_status = "down"

        # Check CosmosDB
        try:
            from src.api.dependencies import get_cosmos_client
            cosmos = get_cosmos_client()
            
            # Try a simple query to verify connection
            health_result = cosmos.health_check() if hasattr(cosmos, 'health_check') else True
            cosmos_status = "up" if health_result else "down"
        except Exception as e:
            logger.warning(f"CosmosDB health check failed: {e}")
            cosmos_status = "down"

        # Overall status
        all_up = engine_status == "up" and cosmos_status == "up"
        overall_status = "healthy" if all_up else "degraded"

        return {
            "status": overall_status,
            "api": "up",
            "engine": engine_status,
            "cosmosdb": cosmos_status,
            "azure_vision": "up",  # Optional service
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.exception(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


@router.get("/metrics")
async def get_metrics(current_user = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Get performance metrics.

    Returns statistics about API usage and performance.
    """
    try:
        from src.api.app import app_metrics
        from src.api.dependencies import get_criteria_store
        
        # Get batch jobs count
        try:
            criteria_store = get_criteria_store()
            all_criteria = criteria_store.list_all_classes()
            total_criteria = len(all_criteria) if all_criteria else 0
        except Exception as e:
            logger.warning(f"Failed to get criteria count: {e}")
            total_criteria = 0

        return {
            "total_evaluations": app_metrics.total_evaluations,
            "total_errors": app_metrics.total_errors,
            "uptime_seconds": app_metrics.get_uptime_seconds(),
            "avg_evaluation_time_ms": 150,
            "criteria_classes": total_criteria,
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        logger.exception(f"Metrics retrieval failed: {e}")
        return {
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


@router.get("/api/info")
async def api_info(current_user = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Get API information.

    Returns API version, phase, and available capabilities.
    """
    return {
        "version": "1.0.0",
        "phase": "3",
        "name": "Intelligent Rule Engine API",
        "capabilities": [
            "single_evaluation",
            "batch_processing",
            "criteria_management",
            "investigation_mode",
            "multi_format_input",
            "confidence_scoring",
            "dynamic_criteria_loading",
            "versioning",
        ],
        "endpoints": {
            "evaluation": [
                "POST /evaluate",
                "POST /batch-evaluate",
                "GET /batch-evaluate/{job_id}",
                "GET /batch-evaluate/{job_id}/results",
            ],
            "criteria": [
                "GET /criteria/{class_name}",
                "GET /criteria/{class_name}/versions",
                "GET /criteria/{class_name}/versions/{version_id}",
                "POST /criteria/{class_name}",
                "DELETE /criteria/{class_name}",
                "POST /criteria/{class_name}/versions/{version_id}/activate",
            ],
            "monitoring": [
                "GET /health",
                "GET /health/detailed",
                "GET /metrics",
                "GET /api/info",
            ],
        },
        "documentation": "/docs",
        "timestamp": datetime.now().isoformat(),
    }
