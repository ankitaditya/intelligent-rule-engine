"""
Resilience - Circuit breaker, retry logic, and graceful degradation.

Implements:
- Circuit breaker pattern (fail-fast)
- Configurable retry strategies
- Dead letter queue concept
- Fallback mechanisms
- Graceful degradation

Task 7 of Phase 6B: Performance Optimization
"""

import logging
import time
from typing import Dict, Any, Optional, Callable, Type, List
from enum import Enum
from datetime import datetime, timedelta, timezone
import threading

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failed, rejecting requests
    HALF_OPEN = "half_open"  # Testing if recovered


class CircuitBreaker:
    """
    Circuit breaker pattern for fault tolerance.
    
    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, requests rejected immediately
    - HALF_OPEN: Testing recovery, allowing limited requests
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout_seconds: int = 60,
        expected_exceptions: tuple = (Exception,)
    ):
        """
        Initialize circuit breaker.
        
        Args:
            failure_threshold: Number of failures before opening
            recovery_timeout_seconds: Time before attempting recovery
            expected_exceptions: Exceptions to catch and count
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self.expected_exceptions = expected_exceptions
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.opened_at = None
        self.lock = threading.RLock()
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function through circuit breaker.
        
        Args:
            func: Function to call
            *args: Function arguments
            **kwargs: Function keyword arguments
        
        Returns:
            Function result or raises CircuitBreakerOpen
        """
        with self.lock:
            if self.state == CircuitState.OPEN:
                # Check if recovery timeout passed
                if self._should_attempt_reset():
                    self.state = CircuitState.HALF_OPEN
                    self.success_count = 0
                    logger.info("Circuit breaker transitioning to HALF_OPEN")
                else:
                    raise CircuitBreakerOpen(
                        f"Circuit breaker is OPEN. Retry in {self._time_until_retry()}s"
                    )
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exceptions as e:
            self._on_failure()
            raise
    
    def _on_success(self) -> None:
        """Handle successful call."""
        with self.lock:
            self.failure_count = 0
            self.last_failure_time = None
            
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= 2:  # 2 successes to close
                    self.state = CircuitState.CLOSED
                    logger.info("Circuit breaker CLOSED after recovery")
    
    def _on_failure(self) -> None:
        """Handle failed call."""
        with self.lock:
            self.failure_count += 1
            self.last_failure_time = datetime.now(timezone.utc)
            
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                self.opened_at = self.last_failure_time
                logger.warning(f"Circuit breaker OPEN after {self.failure_count} failures")
    
    def _should_attempt_reset(self) -> bool:
        """Check if recovery timeout has passed."""
        if not self.last_failure_time:
            return True
        
        elapsed = (datetime.now(timezone.utc) - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout_seconds
    
    def _time_until_retry(self) -> int:
        """Get seconds until retry allowed."""
        if not self.last_failure_time:
            return 0
        
        elapsed = (datetime.now(timezone.utc) - self.last_failure_time).total_seconds()
        remaining = self.recovery_timeout_seconds - elapsed
        return max(0, int(remaining))
    
    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state."""
        with self.lock:
            return {
                "state": self.state.value,
                "failure_count": self.failure_count,
                "success_count": self.success_count,
                "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
                "opened_at": self.opened_at.isoformat() if self.opened_at else None
            }


class CircuitBreakerOpen(Exception):
    """Raised when circuit breaker is open."""
    pass


class RetryStrategy:
    """Configurable retry strategy with backoff."""
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay_ms: int = 100,
        max_delay_ms: int = 30000,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        """
        Initialize retry strategy.
        
        Args:
            max_retries: Maximum retry attempts
            initial_delay_ms: Initial delay in milliseconds
            max_delay_ms: Maximum delay between retries
            exponential_base: Base for exponential backoff
            jitter: Add randomness to delays
        """
        self.max_retries = max_retries
        self.initial_delay_ms = initial_delay_ms
        self.max_delay_ms = max_delay_ms
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.attempts = 0
    
    def call(
        self,
        func: Callable,
        retryable_exceptions: tuple = (Exception,),
        *args,
        **kwargs
    ) -> Any:
        """
        Call function with retries.
        
        Args:
            func: Function to call
            retryable_exceptions: Exceptions to retry on
            *args: Function arguments
            **kwargs: Function keyword arguments
        
        Returns:
            Function result
        
        Raises:
            Last exception if all retries exhausted
        """
        self.attempts = 0
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                self.attempts = attempt + 1
                result = func(*args, **kwargs)
                return result
            except retryable_exceptions as e:
                last_exception = e
                
                if attempt < self.max_retries:
                    delay_ms = self._calculate_delay(attempt)
                    logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {delay_ms}ms..."
                    )
                    time.sleep(delay_ms / 1000.0)
                else:
                    logger.error(f"All {self.max_retries + 1} attempts failed")
        
        raise last_exception
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        # Exponential backoff
        delay = self.initial_delay_ms * (self.exponential_base ** attempt)
        delay = min(delay, self.max_delay_ms)  # Cap at max
        
        # Add jitter
        if self.jitter:
            import random
            delay = delay * (0.5 + random.random())  # 50-150% of delay
        
        return delay
    
    def get_stats(self) -> Dict[str, Any]:
        """Get retry statistics."""
        return {
            "attempts": self.attempts,
            "max_retries": self.max_retries,
            "success": self.attempts <= 1,  # Success if no retries needed
            "retried": self.attempts > 1
        }


class DeadLetterQueue:
    """
    Concept: Captures failed operations for later analysis.
    
    In production, would integrate with a queue system.
    For now, stores in-memory with optional file logging.
    """
    
    def __init__(self, max_items: int = 1000, log_file: Optional[str] = None):
        """
        Initialize dead letter queue.
        
        Args:
            max_items: Maximum items to keep
            log_file: Optional file to persist DLQ entries
        """
        self.max_items = max_items
        self.log_file = log_file
        self.queue = []
        self.lock = threading.RLock()
    
    def add_failed_item(
        self,
        job_id: str,
        item_id: str,
        error: str,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add failed item to DLQ.
        
        Args:
            job_id: Job identifier
            item_id: Item identifier
            error: Error message
            context: Optional context data
        """
        with self.lock:
            entry = {
                "job_id": job_id,
                "item_id": item_id,
                "error": error,
                "context": context or {},
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "retry_count": 0
            }
            
            self.queue.append(entry)
            
            # Keep only recent items
            if len(self.queue) > self.max_items:
                self.queue.pop(0)
            
            # Log to file if configured
            if self.log_file:
                self._log_to_file(entry)
            
            logger.warning(f"Added to DLQ: job={job_id}, item={item_id}, error={error}")
    
    def get_pending_items(self) -> List[Dict[str, Any]]:
        """Get all pending DLQ items."""
        with self.lock:
            return self.queue.copy()
    
    def retry_item(self, item_id: str) -> bool:
        """
        Mark item for retry.
        
        Args:
            item_id: Item identifier
        
        Returns:
            True if found and updated
        """
        with self.lock:
            for entry in self.queue:
                if entry["item_id"] == item_id:
                    entry["retry_count"] += 1
                    logger.info(f"Marked for retry: {item_id} (attempt {entry['retry_count']})")
                    return True
            
            return False
    
    def clear_item(self, item_id: str) -> bool:
        """
        Remove item from DLQ.
        
        Args:
            item_id: Item identifier
        
        Returns:
            True if found and removed
        """
        with self.lock:
            for i, entry in enumerate(self.queue):
                if entry["item_id"] == item_id:
                    self.queue.pop(i)
                    logger.info(f"Cleared from DLQ: {item_id}")
                    return True
            
            return False
    
    def _log_to_file(self, entry: Dict[str, Any]) -> None:
        """Log entry to file."""
        try:
            import json
            with open(self.log_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            logger.error(f"Failed to log DLQ entry to file: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get DLQ statistics."""
        with self.lock:
            return {
                "pending_items": len(self.queue),
                "max_capacity": self.max_items,
                "utilization_percent": round(len(self.queue) / self.max_items * 100, 1)
            }


class FallbackStrategy:
    """Provides fallback responses when operations fail."""
    
    @staticmethod
    def fallback_job_response(job_id: str, error: str) -> Dict[str, Any]:
        """
        Fallback response when job retrieval fails.
        
        Args:
            job_id: Job identifier
            error: Error message
        
        Returns:
            Safe fallback response
        """
        return {
            "job_id": job_id,
            "status": "unknown",
            "progress": {
                "percent": 0.0,
                "message": f"Cannot retrieve status: {error}"
            },
            "error": error,
            "fallback": True
        }
    
    @staticmethod
    def fallback_results_response(job_id: str, error: str) -> Dict[str, Any]:
        """
        Fallback response when results retrieval fails.
        
        Args:
            job_id: Job identifier
            error: Error message
        
        Returns:
            Safe fallback response
        """
        return {
            "job_id": job_id,
            "results": [],
            "error": error,
            "message": "Results temporarily unavailable",
            "fallback": True
        }
    
    @staticmethod
    def fallback_pagination_response(error: str) -> Dict[str, Any]:
        """Fallback response for pagination errors."""
        return {
            "results": [],
            "pagination": {
                "skip": 0,
                "take": 0,
                "total_count": 0,
                "page_count": 0,
                "has_more": False
            },
            "error": error,
            "fallback": True
        }


class ResilientBatchProcessor:
    """
    Combines all resilience patterns for robust batch processing.
    """
    
    def __init__(
        self,
        circuit_breaker: Optional[CircuitBreaker] = None,
        retry_strategy: Optional[RetryStrategy] = None,
        dlq: Optional[DeadLetterQueue] = None
    ):
        """
        Initialize resilient processor.
        
        Args:
            circuit_breaker: Circuit breaker (auto-create if None)
            retry_strategy: Retry strategy (auto-create if None)
            dlq: Dead letter queue (auto-create if None)
        """
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
        self.retry_strategy = retry_strategy or RetryStrategy()
        self.dlq = dlq or DeadLetterQueue()
    
    def process_item_safely(
        self,
        job_id: str,
        item_id: str,
        process_func: Callable,
        *args,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Process item with full resilience (CB + retry + DLQ).
        
        Args:
            job_id: Job identifier
            item_id: Item identifier
            process_func: Processing function
            *args: Function arguments
            **kwargs: Function keyword arguments
        
        Returns:
            Result or error entry
        """
        try:
            # Try through circuit breaker
            result = self.circuit_breaker.call(
                self.retry_strategy.call,
                process_func,
                (Exception,),
                *args,
                **kwargs
            )
            return {"success": True, "result": result}
        
        except CircuitBreakerOpen as e:
            logger.error(f"Circuit breaker open for item {item_id}")
            self.dlq.add_failed_item(job_id, item_id, str(e), {"reason": "circuit_breaker_open"})
            return {"success": False, "error": str(e), "reason": "circuit_breaker"}
        
        except Exception as e:
            logger.error(f"Failed to process item {item_id}: {e}")
            self.dlq.add_failed_item(job_id, item_id, str(e), {"reason": "processing_error"})
            return {"success": False, "error": str(e), "reason": "processing"}
    
    def get_resilience_report(self) -> Dict[str, Any]:
        """Get comprehensive resilience status report."""
        return {
            "circuit_breaker": self.circuit_breaker.get_state(),
            "dlq": self.dlq.get_stats(),
            "retry_strategy": self.retry_strategy.get_stats()
        }
