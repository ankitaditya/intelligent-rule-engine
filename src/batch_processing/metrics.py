"""
Prometheus metrics and structured logging for batch processing.

This module provides comprehensive metrics collection for monitoring:
- Job lifecycle (submitted, processing, completed, failed)
- Result statistics (processed items, errors, confidence scores)
- Performance metrics (cache hit/miss, query times, processing duration)
- Circuit breaker state
- Dead letter queue size

Metrics are exposed in Prometheus format and can be scraped by monitoring systems.
Structured logging with correlation IDs enables request tracing across the stack.
"""

import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import contextmanager
from threading import RLock

try:
    from prometheus_client import Counter, Gauge, Histogram, Summary
except ImportError:
    # Graceful fallback if prometheus_client not installed
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def inc(self, amount=1): pass
        def labels(self, **kwargs): return self

    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def inc(self, amount=1): pass
        def dec(self, amount=1): pass
        def set(self, value): pass
        def labels(self, **kwargs): return self

    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def observe(self, value): pass
        def labels(self, **kwargs): return self

    class Summary:
        def __init__(self, *args, **kwargs): pass
        def observe(self, value): pass
        def labels(self, **kwargs): return self


class StructuredLogger:
    """Structured logging with correlation IDs for request tracing."""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.context_id = None
    
    def set_context(self, context_id: Optional[str] = None):
        """Set correlation ID for this request context."""
        self.context_id = context_id or str(uuid.uuid4())
    
    def get_context(self) -> str:
        """Get current correlation ID."""
        return self.context_id or "unknown"
    
    def _format_message(self, message: str, **extra) -> str:
        """Format log message with context ID and extra fields."""
        context = self.get_context()
        extra_str = " ".join(f"{k}={v}" for k, v in extra.items()) if extra else ""
        return f"[{context}] {message} {extra_str}".strip()
    
    def debug(self, message: str, **extra):
        """Log debug message with context."""
        self.logger.debug(self._format_message(message, **extra))
    
    def info(self, message: str, **extra):
        """Log info message with context."""
        self.logger.info(self._format_message(message, **extra))
    
    def warning(self, message: str, **extra):
        """Log warning message with context."""
        self.logger.warning(self._format_message(message, **extra))
    
    def error(self, message: str, **extra):
        """Log error message with context."""
        self.logger.error(self._format_message(message, **extra))


class PrometheusMetrics:
    """Prometheus metrics for batch processing system.
    
    Tracks:
    - Job lifecycle events (submitted, completed, failed)
    - Result statistics (items processed, errors, confidence)
    - Performance metrics (cache hit/miss, query times)
    - Circuit breaker states
    - DLQ size
    - API endpoint metrics
    """
    
    # Class-level cache to prevent duplicate registration
    _metrics_cache = {}
    
    def __init__(self):
        """Initialize all Prometheus metrics."""
        self.lock = RLock()
        self.logger = StructuredLogger("metrics")
        
        # Job lifecycle metrics - reuse or create
        if 'jobs_submitted' in self._metrics_cache:
            self.jobs_submitted = self._metrics_cache['jobs_submitted']
        else:
            self.jobs_submitted = Counter(
                'batch_jobs_submitted_total',
                'Total number of jobs submitted for evaluation'
            )
            self._metrics_cache['jobs_submitted'] = self.jobs_submitted
        self.jobs_completed = Counter(
            'batch_jobs_completed_total',
            'Total number of jobs completed successfully'
        )
        self.jobs_failed = Counter(
            'batch_jobs_failed_total',
            'Total number of jobs that failed'
        )
        
        # Active job tracking
        self.active_jobs = Gauge(
            'batch_active_jobs',
            'Currently active batch evaluation jobs'
        )
        
        # Result metrics
        self.results_processed = Counter(
            'batch_results_processed_total',
            'Total number of results processed',
            ['status']  # match, no_match, error
        )
        self.results_average_confidence = Gauge(
            'batch_results_average_confidence',
            'Average confidence score of results'
        )
        
        # Performance metrics
        self.job_duration = Histogram(
            'batch_job_duration_seconds',
            'Time taken to complete a job in seconds',
            buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60, 300)
        )
        self.result_confidence = Histogram(
            'batch_result_confidence_score',
            'Confidence score distribution of results',
            buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
        )
        self.cache_hit_ratio = Gauge(
            'batch_cache_hit_ratio',
            'Cache hit ratio (0.0 to 1.0)'
        )
        self.query_duration = Histogram(
            'batch_query_duration_seconds',
            'Time taken for database queries',
            buckets=(0.01, 0.05, 0.1, 0.5, 1, 5)
        )
        
        # Circuit breaker state
        self.circuit_breaker_state = Gauge(
            'batch_circuit_breaker_state',
            'Circuit breaker state (0=CLOSED, 1=OPEN, 2=HALF_OPEN)'
        )
        self.circuit_breaker_failures = Counter(
            'batch_circuit_breaker_failures_total',
            'Total failures recorded by circuit breaker'
        )
        
        # Dead letter queue
        self.dlq_size = Gauge(
            'batch_dlq_size',
            'Current size of dead letter queue'
        )
        self.dlq_added = Counter(
            'batch_dlq_added_total',
            'Total items added to DLQ'
        )
        
        # API metrics
        self.api_requests = Counter(
            'batch_api_requests_total',
            'Total API requests',
            ['method', 'endpoint', 'status']
        )
        self.api_duration = Histogram(
            'batch_api_duration_seconds',
            'API request duration in seconds',
            ['method', 'endpoint'],
            buckets=(0.01, 0.05, 0.1, 0.5, 1, 5, 10)
        )
        
        # System health metrics
        self.system_ready = Gauge(
            'batch_system_ready',
            'System readiness (1=ready, 0=not ready)'
        )
        
        self.logger.info("Prometheus metrics initialized")
    
    # Job lifecycle methods
    
    def record_job_submitted(self, job_id: str, metadata: Optional[Dict[str, Any]] = None):
        """Record job submission."""
        with self.lock:
            self.jobs_submitted.inc()
            self.active_jobs.inc()
            self.logger.info(
                f"Job submitted: {job_id}",
                count=int(self.active_jobs._value.get() or 0),
                metadata=metadata
            )
    
    def record_job_completed(self, job_id: str, duration_seconds: float, result_count: int):
        """Record successful job completion."""
        with self.lock:
            self.jobs_completed.inc()
            self.active_jobs.dec()
            self.job_duration.observe(duration_seconds)
            self.logger.info(
                f"Job completed: {job_id}",
                duration_s=round(duration_seconds, 2),
                result_count=result_count
            )
    
    def record_job_failed(self, job_id: str, duration_seconds: float, error: str):
        """Record job failure."""
        with self.lock:
            self.jobs_failed.inc()
            self.active_jobs.dec()
            self.job_duration.observe(duration_seconds)
            self.logger.error(
                f"Job failed: {job_id}",
                duration_s=round(duration_seconds, 2),
                error=error
            )
    
    # Result metrics methods
    
    def record_result(self, status: str, confidence: Optional[float] = None):
        """Record result evaluation.
        
        Args:
            status: Result status ('match', 'no_match', or 'error')
            confidence: Confidence score (0.0-1.0)
        """
        with self.lock:
            self.results_processed.labels(status=status).inc()
            if confidence is not None:
                self.result_confidence.observe(confidence)
            self.logger.debug(
                f"Result recorded: {status}",
                confidence=confidence
            )
    
    def set_average_confidence(self, average: float):
        """Set average confidence score."""
        with self.lock:
            self.results_average_confidence.set(average)
    
    # Performance metrics methods
    
    def record_cache_metrics(self, hit_count: int, miss_count: int):
        """Record cache hit/miss statistics."""
        with self.lock:
            total = hit_count + miss_count
            if total > 0:
                ratio = hit_count / total
                self.cache_hit_ratio.set(ratio)
                self.logger.debug(
                    "Cache metrics recorded",
                    hits=hit_count,
                    misses=miss_count,
                    ratio=round(ratio, 3)
                )
    
    def record_query_time(self, duration_seconds: float):
        """Record database query execution time."""
        with self.lock:
            self.query_duration.observe(duration_seconds)
    
    @contextmanager
    def measure_query(self):
        """Context manager for measuring query time."""
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            self.record_query_time(duration)
    
    # Circuit breaker methods
    
    def set_circuit_breaker_state(self, state: str):
        """Update circuit breaker state.
        
        Args:
            state: One of 'closed', 'open', or 'half_open'
        """
        state_map = {'closed': 0, 'open': 1, 'half_open': 2}
        state_value = state_map.get(state.lower(), 0)
        with self.lock:
            self.circuit_breaker_state.set(state_value)
            self.logger.info(
                f"Circuit breaker state changed to {state}",
                state_value=state_value
            )
    
    def record_circuit_breaker_failure(self):
        """Record circuit breaker failure."""
        with self.lock:
            self.circuit_breaker_failures.inc()
    
    # Dead letter queue methods
    
    def set_dlq_size(self, size: int):
        """Update DLQ size."""
        with self.lock:
            self.dlq_size.set(size)
            if size > 0:
                self.logger.warning(f"DLQ size: {size}")
    
    def record_dlq_item_added(self):
        """Record item added to DLQ."""
        with self.lock:
            self.dlq_added.inc()
    
    # API metrics methods
    
    def record_api_request(self, method: str, endpoint: str, status_code: int, duration_seconds: float):
        """Record API request metrics."""
        with self.lock:
            status = "success" if 200 <= status_code < 300 else "error"
            self.api_requests.labels(method=method, endpoint=endpoint, status=status).inc()
            self.api_duration.labels(method=method, endpoint=endpoint).observe(duration_seconds)
            self.logger.info(
                f"API request: {method} {endpoint}",
                status_code=status_code,
                duration_s=round(duration_seconds, 3)
            )
    
    @contextmanager
    def measure_api_request(self, method: str, endpoint: str):
        """Context manager for measuring API request time."""
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            # Status code will be recorded separately by caller
            self.api_duration.labels(method=method, endpoint=endpoint).observe(duration)
    
    # System health methods
    
    def set_system_ready(self, ready: bool):
        """Set system readiness state."""
        with self.lock:
            self.system_ready.set(1 if ready else 0)
            self.logger.info(
                "System readiness",
                ready=ready
            )
    
    # Comprehensive reporting methods
    
    def get_metrics_snapshot(self) -> Dict[str, Any]:
        """Get current metrics snapshot for reporting."""
        with self.lock:
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'jobs': {
                    'submitted': int(self.jobs_submitted._value.get() or 0),
                    'completed': int(self.jobs_completed._value.get() or 0),
                    'failed': int(self.jobs_failed._value.get() or 0),
                    'active': int(self.active_jobs._value.get() or 0)
                },
                'results': {
                    'average_confidence': float(self.results_average_confidence._value.get() or 0)
                },
                'performance': {
                    'cache_hit_ratio': float(self.cache_hit_ratio._value.get() or 0)
                },
                'circuit_breaker': {
                    'state': int(self.circuit_breaker_state._value.get() or 0),
                    'failures': int(self.circuit_breaker_failures._value.get() or 0)
                },
                'dlq': {
                    'size': int(self.dlq_size._value.get() or 0),
                    'total_added': int(self.dlq_added._value.get() or 0)
                },
                'system': {
                    'ready': bool(self.system_ready._value.get() or False)
                }
            }
    
    def reset_metrics(self):
        """Reset all metrics (for testing)."""
        with self.lock:
            # Reset gauges and counters
            self.active_jobs.set(0)
            self.dlq_size.set(0)
            self.cache_hit_ratio.set(0)
            self.results_average_confidence.set(0)
            self.circuit_breaker_state.set(0)
            self.circuit_breaker_failures = Counter(
                'batch_circuit_breaker_failures_reset',
                'Total failures recorded by circuit breaker'
            )
            self.system_ready.set(0)
            self.logger.info("Metrics reset")


class HealthCheck:
    """Health check status for the batch processing system."""
    
    def __init__(self, metrics: PrometheusMetrics):
        """Initialize health check with metrics reference."""
        self.metrics = metrics
        self.logger = StructuredLogger("health")
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive health check status.
        
        Returns:
            Dict with overall status and component details
        """
        snapshot = self.metrics.get_metrics_snapshot()
        
        # Determine overall status
        is_healthy = (
            snapshot['system']['ready'] and
            snapshot['dlq']['size'] < 100 and  # DLQ not overflowing
            snapshot['jobs']['active'] >= 0  # Sanity check
        )
        
        return {
            'status': 'healthy' if is_healthy else 'degraded',
            'timestamp': datetime.utcnow().isoformat(),
            'components': {
                'jobs': {
                    'status': 'ok',
                    'metrics': snapshot['jobs']
                },
                'cache': {
                    'status': 'ok',
                    'hit_ratio': snapshot['performance']['cache_hit_ratio']
                },
                'circuit_breaker': {
                    'status': 'ok',
                    'state': ['closed', 'open', 'half_open'][snapshot['circuit_breaker']['state']],
                    'failures': snapshot['circuit_breaker']['failures']
                },
                'dlq': {
                    'status': 'warning' if snapshot['dlq']['size'] > 10 else 'ok',
                    'size': snapshot['dlq']['size']
                },
                'system': {
                    'status': 'ok' if snapshot['system']['ready'] else 'not_ready'
                }
            },
            'metrics': snapshot
        }
    
    def check_dependency(self, name: str, check_fn) -> Dict[str, Any]:
        """Check external dependency health.
        
        Args:
            name: Dependency name (e.g., 'cosmosdb', 'redis')
            check_fn: Function that returns True if dependency is healthy
        
        Returns:
            Health status for the dependency
        """
        try:
            is_healthy = check_fn()
            self.logger.info(f"{name} check: {'healthy' if is_healthy else 'unhealthy'}")
            return {
                'name': name,
                'status': 'healthy' if is_healthy else 'unhealthy',
                'checked_at': datetime.utcnow().isoformat()
            }
        except Exception as e:
            self.logger.error(f"{name} check failed: {str(e)}")
            return {
                'name': name,
                'status': 'unreachable',
                'error': str(e),
                'checked_at': datetime.utcnow().isoformat()
            }


# Global metrics instance
_metrics_instance = None


def get_metrics() -> PrometheusMetrics:
    """Get or create global metrics instance."""
    global _metrics_instance
    if _metrics_instance is None:
        _metrics_instance = PrometheusMetrics()
    return _metrics_instance


def get_health_check() -> HealthCheck:
    """Get health check instance."""
    return HealthCheck(get_metrics())
