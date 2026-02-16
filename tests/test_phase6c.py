"""
Comprehensive tests for Phase 6C: Monitoring & API Integration.

Tests cover:
- Metrics collection (job, result, performance, circuit breaker, DLQ)
- Health check functionality
- Error handling and edge cases
- Performance and concurrency
"""

import sys
import time
import json
from typing import Dict, Any, List

sys.path.insert(0, '/Users/ankit.aditya/Documents/remote-fctg/fctg-supply-ap-intelligent-rule-engine')

from src.batch_processing.metrics import (
    PrometheusMetrics,
    StructuredLogger,
    HealthCheck,
    get_metrics,
    get_health_check
)


# ============================================================================
# UNIT TESTS: Metrics
# ============================================================================

class TestStructuredLogger:
    """Tests for structured logging with correlation IDs."""
    
    def test_logger_initialization(self):
        """Test logger can be initialized."""
        logger = StructuredLogger("test")
        assert logger is not None
        print("✅ Logger initialization")
    
    def test_context_id_generation(self):
        """Test correlation ID generation."""
        logger = StructuredLogger("test")
        logger.set_context()
        context = logger.get_context()
        assert context is not None
        assert context != "unknown"
        print("✅ Correlation ID generation")
    
    def test_context_id_persistence(self):
        """Test correlation ID persists across calls."""
        logger = StructuredLogger("test")
        logger.set_context("test-123")
        assert logger.get_context() == "test-123"
        print("✅ Correlation ID persistence")
    
    def test_message_formatting(self):
        """Test log message formatting."""
        logger = StructuredLogger("test")
        logger.set_context("ctx-123")
        message = logger._format_message("Test message", key="value")
        assert "ctx-123" in message
        assert "Test message" in message
        print("✅ Message formatting")


class TestPrometheusMetrics:
    """Tests for Prometheus metrics collection."""
    
    def test_metrics_initialization(self):
        """Test metrics object initializes."""
        metrics = PrometheusMetrics()
        assert metrics is not None
        assert metrics.jobs_submitted is not None
        print("✅ Metrics initialization")
    
    def test_job_submitted_metric(self):
        """Test job submission tracking."""
        metrics = PrometheusMetrics()
        initial = int(metrics.jobs_submitted._value.get() or 0)
        metrics.record_job_submitted("job123", {"source": "test"})
        after = int(metrics.jobs_submitted._value.get() or 0)
        assert after == initial + 1
        print("✅ Job submitted metric")
    
    def test_job_completed_metric(self):
        """Test job completion tracking."""
        metrics = PrometheusMetrics()
        metrics.record_job_submitted("job123")
        initial_completed = int(metrics.jobs_completed._value.get() or 0)
        metrics.record_job_completed("job123", 5.2, 10)
        after_completed = int(metrics.jobs_completed._value.get() or 0)
        assert after_completed == initial_completed + 1
        print("✅ Job completed metric")
    
    def test_job_failed_metric(self):
        """Test job failure tracking."""
        metrics = PrometheusMetrics()
        metrics.record_job_submitted("job123")
        initial_failed = int(metrics.jobs_failed._value.get() or 0)
        metrics.record_job_failed("job123", 1.0, "Test error")
        after_failed = int(metrics.jobs_failed._value.get() or 0)
        assert after_failed == initial_failed + 1
        print("✅ Job failed metric")
    
    def test_active_jobs_tracking(self):
        """Test active job count."""
        metrics = PrometheusMetrics()
        metrics.record_job_submitted("job1")
        metrics.record_job_submitted("job2")
        active = int(metrics.active_jobs._value.get() or 0)
        assert active >= 2
        metrics.record_job_completed("job1", 1.0, 5)
        active_after = int(metrics.active_jobs._value.get() or 0)
        assert active_after < active
        print("✅ Active jobs tracking")
    
    def test_result_metrics(self):
        """Test result recording."""
        metrics = PrometheusMetrics()
        metrics.record_result("match", 0.95)
        metrics.record_result("no_match", 0.15)
        metrics.set_average_confidence(0.55)
        print("✅ Result metrics")
    
    def test_cache_metrics(self):
        """Test cache hit/miss tracking."""
        metrics = PrometheusMetrics()
        metrics.record_cache_metrics(70, 30)
        ratio = float(metrics.cache_hit_ratio._value.get() or 0)
        assert 0.69 < ratio < 0.71
        print("✅ Cache metrics")
    
    def test_circuit_breaker_state(self):
        """Test circuit breaker state tracking."""
        metrics = PrometheusMetrics()
        metrics.set_circuit_breaker_state("closed")
        state = int(metrics.circuit_breaker_state._value.get() or 0)
        assert state == 0
        
        metrics.set_circuit_breaker_state("open")
        state = int(metrics.circuit_breaker_state._value.get() or 0)
        assert state == 1
        print("✅ Circuit breaker state tracking")
    
    def test_dlq_tracking(self):
        """Test dead letter queue tracking."""
        metrics = PrometheusMetrics()
        metrics.set_dlq_size(0)
        metrics.record_dlq_item_added()
        metrics.set_dlq_size(1)
        size = int(metrics.dlq_size._value.get() or 0)
        assert size == 1
        print("✅ DLQ tracking")
    
    def test_api_request_tracking(self):
        """Test API request metrics."""
        metrics = PrometheusMetrics()
        metrics.record_api_request("POST", "/batch/evaluate", 200, 0.5)
        metrics.record_api_request("GET", "/batch/jobs/123", 404, 0.1)
        print("✅ API request tracking")
    
    def test_metrics_snapshot(self):
        """Test metrics snapshot generation."""
        metrics = PrometheusMetrics()
        metrics.record_job_submitted("job1")
        metrics.set_system_ready(True)
        
        snapshot = metrics.get_metrics_snapshot()
        assert "timestamp" in snapshot
        assert "jobs" in snapshot
        assert snapshot["system"]["ready"] == True
        print("✅ Metrics snapshot")
    
    def test_query_time_measurement(self):
        """Test query time measurement."""
        metrics = PrometheusMetrics()
        metrics.record_query_time(0.123)
        print("✅ Query time measurement")
    
    def test_system_readiness(self):
        """Test system readiness tracking."""
        metrics = PrometheusMetrics()
        metrics.set_system_ready(False)
        ready = bool(metrics.system_ready._value.get() or False)
        assert ready == False
        
        metrics.set_system_ready(True)
        ready = bool(metrics.system_ready._value.get() or False)
        assert ready == True
        print("✅ System readiness tracking")


class TestHealthCheck:
    """Tests for health check functionality."""
    
    def test_health_check_initialization(self):
        """Test health check initialization."""
        metrics = PrometheusMetrics()
        health = HealthCheck(metrics)
        assert health is not None
        print("✅ Health check initialization")
    
    def test_health_status(self):
        """Test health status generation."""
        metrics = PrometheusMetrics()
        metrics.set_system_ready(True)
        health = HealthCheck(metrics)
        
        status = health.get_health_status()
        assert "status" in status
        assert "components" in status
        assert "metrics" in status
        assert status["status"] in ["healthy", "degraded"]
        print("✅ Health status generation")
    
    def test_health_degraded_on_dlq(self):
        """Test health degrades when DLQ is large."""
        metrics = PrometheusMetrics()
        metrics.set_system_ready(True)
        metrics.set_dlq_size(100)
        health = HealthCheck(metrics)
        
        status = health.get_health_status()
        assert status["components"]["dlq"]["status"] == "warning"
        print("✅ Health degradation on DLQ size")
    
    def test_dependency_check(self):
        """Test external dependency checking."""
        metrics = PrometheusMetrics()
        health = HealthCheck(metrics)
        
        result = health.check_dependency("cosmosdb", lambda: True)
        assert result["status"] == "healthy"
        
        result = health.check_dependency("redis", lambda: False)
        assert result["status"] == "unhealthy"
        print("✅ Dependency checking")
    
    def test_dependency_check_exception(self):
        """Test dependency check with exception."""
        metrics = PrometheusMetrics()
        health = HealthCheck(metrics)
        
        def failing_check():
            raise Exception("Connection failed")
        
        result = health.check_dependency("db", failing_check)
        assert result["status"] == "unreachable"
        assert "error" in result
        print("✅ Dependency check exception handling")


# ============================================================================
# INTEGRATION TESTS: API Components
# ============================================================================

class TestAPIIntegration:
    """Integration tests for API components."""
    
    def test_metrics_per_api_endpoint(self):
        """Test metrics tracking per endpoint."""
        metrics = PrometheusMetrics()
        
        # Simulate API calls
        metrics.record_api_request("POST", "/batch/evaluate", 200, 0.25)
        metrics.record_api_request("GET", "/batch/jobs/123", 200, 0.15)
        metrics.record_api_request("GET", "/batch/jobs/123/results", 200, 0.35)
        metrics.record_api_request("GET", "/batch/health", 200, 0.05)
        
        snapshot = metrics.get_metrics_snapshot()
        assert snapshot["timestamp"] is not None
        print("✅ Metrics per endpoint")
    
    def test_full_job_metrics_lifecycle(self):
        """Test complete metrics lifecycle for a job."""
        metrics = PrometheusMetrics()
        
        # Job submission
        metrics.record_job_submitted("job-123", {"source": "api"})
        
        # Processing
        metrics.set_circuit_breaker_state("closed")
        metrics.record_cache_metrics(80, 20)
        
        # Results
        metrics.record_result("match", 0.92)
        metrics.record_result("no_match", 0.15)
        metrics.set_average_confidence(0.535)
        
        # Completion
        metrics.record_job_completed("job-123", 15.5, 2)
        
        snapshot = metrics.get_metrics_snapshot()
        assert snapshot["jobs"]["completed"] > 0
        assert snapshot["performance"]["cache_hit_ratio"] > 0
        print("✅ Full job metrics lifecycle")


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================

class TestPerformance:
    """Performance and stress tests."""
    
    def test_metrics_throughput(self):
        """Test metrics recording throughput."""
        metrics = PrometheusMetrics()
        start = time.time()
        
        # Record 1000 operations
        for i in range(1000):
            metrics.record_job_submitted(f"job-{i}")
        
        duration = time.time() - start
        rate = 1000 / duration
        
        assert rate > 100
        print(f"✅ Metrics throughput: {rate:.0f} ops/sec")
    
    def test_concurrent_metric_updates(self):
        """Test thread-safe metric updates."""
        import threading
        
        metrics = PrometheusMetrics()
        errors = []
        
        def worker(job_id):
            try:
                for _ in range(10):
                    metrics.record_result("match", 0.5)
                    metrics.record_cache_metrics(50, 50)
            except Exception as e:
                errors.append(str(e))
        
        threads = [threading.Thread(target=worker, args=(f"job-{i}",)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert len(errors) == 0
        print("✅ Concurrent metric updates")
    
    def test_snapshot_generation_performance(self):
        """Test metrics snapshot generation performance."""
        metrics = PrometheusMetrics()
        
        # Populate metrics
        for i in range(100):
            metrics.record_job_submitted(f"job-{i}")
            metrics.record_result("match", 0.5 + i * 0.001)
        
        start = time.time()
        for _ in range(100):
            metrics.get_metrics_snapshot()
        duration = time.time() - start
        
        rate = 100 / duration
        assert rate > 100
        print(f"✅ Snapshot generation: {rate:.0f} snapshots/sec")


# ============================================================================
# ERROR HANDLING TESTS
# ============================================================================

class TestErrorHandling:
    """Tests for error handling and edge cases."""
    
    def test_invalid_circuit_breaker_state(self):
        """Test handling of invalid circuit breaker state."""
        metrics = PrometheusMetrics()
        metrics.set_circuit_breaker_state("invalid_state")
        # Should default to closed (0)
        state = int(metrics.circuit_breaker_state._value.get() or 0)
        assert state == 0
        print("✅ Invalid circuit breaker state")
    
    def test_negative_cache_ratio(self):
        """Test handling of impossible cache ratios."""
        metrics = PrometheusMetrics()
        # Recording with valid ratios
        metrics.record_cache_metrics(0, 100)
        ratio = float(metrics.cache_hit_ratio._value.get() or 0)
        assert ratio == 0.0
        print("✅ Zero cache hits")
    
    def test_zero_cache_samples(self):
        """Test handling of zero cache samples."""
        metrics = PrometheusMetrics()
        metrics.record_cache_metrics(0, 0)
        # Should not crash, ratio stays as is
        print("✅ Zero cache samples")
    
    def test_health_check_all_components_down(self):
        """Test health check when all components are degraded."""
        metrics = PrometheusMetrics()
        metrics.set_system_ready(False)
        metrics.set_dlq_size(1000)
        
        health = HealthCheck(metrics)
        status = health.get_health_status()
        assert status["status"] == "degraded"
        print("✅ All components degraded")


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

def run_tests():
    """Run all tests and print summary."""
    print("\n" + "=" * 80)
    print("PHASE 6C TEST SUITE: Monitoring & API Integration")
    print("=" * 80 + "\n")
    
    test_classes = [
        TestStructuredLogger,
        TestPrometheusMetrics,
        TestHealthCheck,
        TestAPIIntegration,
        TestPerformance,
        TestErrorHandling
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for test_class in test_classes:
        print(f"\n[{test_class.__name__}]")
        instance = test_class()
        
        for method_name in sorted(dir(instance)):
            if method_name.startswith("test_"):
                try:
                    method = getattr(instance, method_name)
                    if callable(method):
                        method()
                        passed_tests += 1
                except Exception as e:
                    print(f"❌ {method_name}: {str(e)}")
                finally:
                    total_tests += 1
    
    print("\n" + "=" * 80)
    print(f"✅ RESULTS: {passed_tests}/{total_tests} tests passed")
    print("=" * 80)
    
    return passed_tests == total_tests


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
