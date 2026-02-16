"""
FastAPI batch processing endpoints for asynchronous rule evaluation.

Provides RESTful API endpoints for:
- Submitting batch evaluation jobs
- Tracking job status and progress
- Retrieving paginated results
- Health checks and metrics

Integrates with:
- JobManager (job lifecycle)
- ResultManager (result pagination)
- PrometheusMetrics (request tracking)
- ResilientBatchProcessor (fault tolerance)
"""

import time
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel

from src.batch_processing.job_manager import JobManager, JobStatus
from src.batch_processing.result_manager import ResultManager, PaginationParams, ResultFilter
from src.batch_processing.metrics import get_metrics, get_health_check, StructuredLogger
from src.batch_processing.resilience import ResilientBatchProcessor


# Request/Response models
class BatchEvaluateRequest(BaseModel):
    """Request to submit texts for batch evaluation."""
    texts: List[str]
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "texts": ["Invoice from vendor ABC", "PO overcharge by 15%"],
                "metadata": {"source": "email", "user_id": "user123"}
            }
        }


class JobResponse(BaseModel):
    """Response containing job status."""
    job_id: str
    status: str
    progress: int
    total_items: int
    completed_items: int
    failed_items: int
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None


class ClassEvaluationResult(BaseModel):
    """Single class evaluation result"""
    class_name: str
    matched: bool
    confidence: float
    rule_results: Dict[str, Any]


class EvaluationSummary(BaseModel):
    """Summary statistics for batch evaluation"""
    total_classes_evaluated: int
    matched_count: int
    not_matched_count: int
    match_rate: float
    top_matches: List[Dict[str, Any]]


class ResultItem(BaseModel):
    """Single result from batch evaluation with all class results."""
    item_id: str
    text: str
    matched_category: Optional[str] = None
    final_decision: str
    confidence: float = 0.0
    classes_evaluated: List[ClassEvaluationResult]
    evaluation_summary: EvaluationSummary
    rule_results: Dict[str, Any]
    processing_time_ms: float


class PaginatedResults(BaseModel):
    """Paginated result response."""
    job_id: str
    results: List[ResultItem]
    total: int
    skip: int
    take: int
    has_more: bool


class HealthStatus(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    components: Dict[str, Any]
    metrics: Optional[Dict[str, Any]] = None


class MetricsSnapshot(BaseModel):
    """Metrics snapshot response."""
    timestamp: str
    jobs: Dict[str, int]
    results: Dict[str, Any]
    performance: Dict[str, Any]
    circuit_breaker: Dict[str, Any]
    dlq: Dict[str, Any]
    system: Dict[str, Any]


# Create router
router = APIRouter(prefix="/api/batch", tags=["batch"])

# Initialize components
job_manager = JobManager()
result_manager = ResultManager()
metrics = get_metrics()
health_check = get_health_check()
resilient_processor = ResilientBatchProcessor()
logger = StructuredLogger("api.batch")


@router.post("/evaluate")
async def submit_batch_evaluation(
    request: BatchEvaluateRequest
) -> Dict[str, Any]:
    """
    Submit texts for batch evaluation.
    
    This endpoint accepts a list of texts and submits them for asynchronous
    rule-based evaluation. Returns a job ID that can be used to track progress
    and retrieve results.
    
    Args:
        request: Batch evaluation request with texts and optional metadata
    
    Returns:
        Job ID and initial status
    
    Raises:
        HTTPException: 400 if texts list is empty, 500 on system error
    """
    request_start = time.time()
    correlation_id = request.metadata.get("correlation_id") if request.metadata else None
    metrics.logger.set_context(correlation_id)
    
    try:
        # Validate request
        if not request.texts:
            logger.warning("Empty texts list in batch evaluate request")
            raise HTTPException(
                status_code=400,
                detail="texts list cannot be empty"
            )
        
        if len(request.texts) > 10000:
            logger.warning(f"Batch size too large: {len(request.texts)}")
            raise HTTPException(
                status_code=400,
                detail="texts list cannot exceed 10,000 items"
            )
        
        # Create job
        job = job_manager.create_job(
            texts=request.texts,
            metadata=request.metadata or {}
        )
        
        # Record metrics
        metrics.record_job_submitted(job["job_id"], request.metadata)
        
        # Record API metrics
        duration = time.time() - request_start
        metrics.record_api_request("POST", "/evaluate", 200, duration)
        
        logger.info(
            f"Batch evaluation submitted: {job['job_id']}",
            text_count=len(request.texts),
            duration_ms=round(duration * 1000)
        )
        
        return {
            "job_id": job["job_id"],
            "status": job["status"],
            "total_items": len(request.texts),
            "created_at": job["created_at"]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting batch evaluation: {str(e)}")
        duration = time.time() - request_start
        metrics.record_api_request("POST", "/evaluate", 500, duration)
        raise HTTPException(
            status_code=500,
            detail=f"Error submitting batch evaluation: {str(e)}"
        )


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str) -> JobResponse:
    """
    Get the status of a batch evaluation job.
    
    Retrieves current job status including progress, number of items processed,
    and any errors encountered.
    
    Args:
        job_id: The job ID returned from submit_batch_evaluation
    
    Returns:
        Job status and progress information
    
    Raises:
        HTTPException: 404 if job not found, 500 on system error
    """
    request_start = time.time()
    
    try:
        # Retrieve job with resilience
        result = resilient_processor.process_item_safely(
            job_id=job_id,
            item_id="status_check",
            process_func=lambda: job_manager.get_job(job_id),
            timeout_seconds=5
        )
        
        if not result["success"] or result.get("result") is None:
            logger.warning(f"Job not found: {job_id}")
            raise HTTPException(
                status_code=404,
                detail=f"Job {job_id} not found"
            )
        
        job = result["result"]
        
        # Record API metrics
        duration = time.time() - request_start
        metrics.record_api_request("GET", f"/jobs/{job_id}", 200, duration)
        
        logger.info(f"Job status retrieved: {job_id}", status=job.get("status"))
        
        return JobResponse(
            job_id=job["job_id"],
            status=job["status"],
            progress=job.get("progress", 0),
            total_items=job.get("total_items", 0),
            completed_items=job.get("completed_items", 0),
            failed_items=job.get("failed_items", 0),
            created_at=job.get("created_at", ""),
            started_at=job.get("started_at"),
            completed_at=job.get("completed_at"),
            error=job.get("error")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving job status: {str(e)}")
        duration = time.time() - request_start
        metrics.record_api_request("GET", f"/jobs/{job_id}", 500, duration)
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving job: {str(e)}"
        )


@router.get("/jobs/{job_id}/results")
async def get_job_results(
    job_id: str,
    skip: int = Query(0, ge=0, description="Number of results to skip"),
    take: int = Query(50, ge=1, le=1000, description="Number of results to return"),
    sort_by: str = Query("time", description="Field to sort by"),
    sort_desc: bool = Query(True, description="Sort in descending order"),
    status_filter: Optional[str] = Query(None, description="Filter by result status"),
    category_filter: Optional[str] = Query(None, description="Filter by category"),
    min_confidence: float = Query(0.0, ge=0.0, le=1.0),
    max_confidence: float = Query(1.0, ge=0.0, le=1.0)
) -> PaginatedResults:
    """
    Get paginated results from a completed batch evaluation job.
    
    Retrieves results with pagination, filtering, and sorting options.
    
    Args:
        job_id: The job ID
        skip: Number of results to skip
        take: Number of results to return (max 1000)
        sort_by: Field to sort by (confidence, time, category)
        sort_desc: Sort descending if True
        status_filter: Filter by result status (match, no_match, error)
        category_filter: Filter by matched category
        min_confidence: Minimum confidence score
        max_confidence: Maximum confidence score
    
    Returns:
        Paginated results with metadata
    
    Raises:
        HTTPException: 404 if job not found, 400 for invalid parameters
    """
    request_start = time.time()
    
    try:
        # Validate parameters
        if skip < 0 or take < 1 or take > 1000:
            raise HTTPException(
                status_code=400,
                detail="Invalid pagination parameters"
            )
        
        if min_confidence > max_confidence:
            raise HTTPException(
                status_code=400,
                detail="min_confidence cannot be greater than max_confidence"
            )
        
        # Retrieve job
        job = job_manager.get_job(job_id)
        if not job:
            raise HTTPException(
                status_code=404,
                detail=f"Job {job_id} not found"
            )
        
        # Check if job is complete
        if job["status"] not in [JobStatus.COMPLETED.value, JobStatus.FAILED.value]:
            raise HTTPException(
                status_code=400,
                detail=f"Job is still {job['status']}, results not yet available"
            )
        
        # Create pagination params
        pagination = PaginationParams(
            skip=skip,
            take=take,
            sort_by=sort_by,
            sort_desc=sort_desc
        )
        
        # Create filter
        result_filter = ResultFilter(
            status=status_filter,
            category=category_filter,
            min_confidence=min_confidence,
            max_confidence=max_confidence
        )
        
        # Get results with resilience
        result = resilient_processor.process_item_safely(
            job_id=job_id,
            item_id="results_retrieval",
            process_func=lambda: result_manager.get_results_page(
                job.get("results", []),
                pagination,
                result_filter
            ),
            timeout_seconds=10
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail="Error retrieving results"
            )
        
        results_data = result["result"]
        
        # Convert results to response format
        result_items = [
            ResultItem(
                item_id=r.get("item_id", ""),
                text=r.get("text", ""),
                matched_category=r.get("matched_category"),
                final_decision=r.get("final_decision", ""),
                confidence=float(r.get("confidence", 0.0)),
                classes_evaluated=[
                    ClassEvaluationResult(
                        class_name=c.get("class_name", ""),
                        matched=c.get("matched", False),
                        confidence=float(c.get("confidence", 0.0)),
                        rule_results=c.get("rule_results", {})
                    )
                    for c in r.get("classes_evaluated", [])
                ],
                evaluation_summary=EvaluationSummary(
                    total_classes_evaluated=r.get("evaluation_summary", {}).get("total_classes_evaluated", 0),
                    matched_count=r.get("evaluation_summary", {}).get("matched_count", 0),
                    not_matched_count=r.get("evaluation_summary", {}).get("not_matched_count", 0),
                    match_rate=float(r.get("evaluation_summary", {}).get("match_rate", 0.0)),
                    top_matches=r.get("evaluation_summary", {}).get("top_matches", [])
                ),
                rule_results=r.get("rule_results", {}),
                processing_time_ms=float(r.get("processing_time_ms", 0.0))
            )
            for r in results_data.get("items", [])
        ]
        
        # Record API metrics
        duration = time.time() - request_start
        metrics.record_api_request("GET", f"/jobs/{job_id}/results", 200, duration)
        
        logger.info(
            f"Job results retrieved: {job_id}",
            result_count=len(result_items),
            total=results_data.get("total", 0),
            duration_ms=round(duration * 1000)
        )
        
        return PaginatedResults(
            job_id=job_id,
            results=result_items,
            total=results_data.get("total", 0),
            skip=skip,
            take=take,
            has_more=results_data.get("has_more", False)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving results: {str(e)}")
        duration = time.time() - request_start
        metrics.record_api_request("GET", f"/jobs/{job_id}/results", 500, duration)
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving results: {str(e)}"
        )


@router.get("/health")
async def health_check_endpoint() -> HealthStatus:
    """
    Get system health status.
    
    Returns comprehensive health information including component status,
    metrics, and circuit breaker state.
    
    Returns:
        Health status and detailed metrics
    """
    request_start = time.time()
    
    try:
        health_status = health_check.get_health_status()
        
        # Record API metrics
        duration = time.time() - request_start
        status_code = 200 if health_status["status"] == "healthy" else 503
        metrics.record_api_request("GET", "/health", status_code, duration)
        
        logger.info(
            f"Health check: {health_status['status']}",
            duration_ms=round(duration * 1000)
        )
        
        return HealthStatus(
            status=health_status["status"],
            timestamp=health_status["timestamp"],
            components=health_status["components"],
            metrics=health_status["metrics"]
        )
    
    except Exception as e:
        logger.error(f"Error performing health check: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error performing health check: {str(e)}"
        )


@router.get("/metrics")
async def get_metrics_snapshot() -> MetricsSnapshot:
    """
    Get current metrics snapshot.
    
    Returns current values of all tracked metrics including job counts,
    cache performance, circuit breaker state, and DLQ size.
    
    Returns:
        Current metrics snapshot
    """
    request_start = time.time()
    
    try:
        snapshot = metrics.get_metrics_snapshot()
        
        # Record API metrics
        duration = time.time() - request_start
        metrics.record_api_request("GET", "/metrics", 200, duration)
        
        logger.info("Metrics snapshot retrieved")
        
        return MetricsSnapshot(
            timestamp=snapshot["timestamp"],
            jobs=snapshot["jobs"],
            results=snapshot["results"],
            performance=snapshot["performance"],
            circuit_breaker=snapshot["circuit_breaker"],
            dlq=snapshot["dlq"],
            system=snapshot["system"]
        )
    
    except Exception as e:
        logger.error(f"Error retrieving metrics: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving metrics: {str(e)}"
        )


@router.get("/readiness")
async def readiness_probe() -> Dict[str, Any]:
    """
    Kubernetes readiness probe endpoint.
    
    Returns:
        Ready status for Kubernetes readiness checks
    """
    health_status = health_check.get_health_status()
    is_ready = health_status["status"] == "healthy"
    
    return {
        "ready": is_ready,
        "timestamp": health_status["timestamp"]
    }


@router.get("/liveness")
async def liveness_probe() -> Dict[str, Any]:
    """
    Kubernetes liveness probe endpoint.
    
    Returns:
        Alive status for Kubernetes liveness checks
    """
    return {
        "alive": True,
        "timestamp": time.time()
    }
