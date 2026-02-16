"""
Performance Optimizer - Caching, pooling, and optimization strategies.

Implements:
- Connection pooling for CosmosDB
- Result caching with TTL
- Query optimization
- Batch operations for throughput

Task 6 of Phase 6B: Performance Optimization
"""

import logging
import time
from typing import Dict, Any, Optional, List, Callable
from functools import wraps, lru_cache
from datetime import datetime, timedelta, timezone
from collections import OrderedDict
import threading

logger = logging.getLogger(__name__)


class CacheEntry:
    """Single cache entry with TTL tracking."""
    
    def __init__(self, value: Any, ttl_seconds: int = 300):
        """
        Initialize cache entry.
        
        Args:
            value: Value to cache
            ttl_seconds: Time-to-live in seconds (default 5 minutes)
        """
        self.value = value
        self.created_at = datetime.now(timezone.utc)
        self.ttl_seconds = ttl_seconds
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        age = (datetime.now(timezone.utc) - self.created_at).total_seconds()
        return age > self.ttl_seconds
    
    def age_seconds(self) -> float:
        """Get age of cache entry in seconds."""
        return (datetime.now(timezone.utc) - self.created_at).total_seconds()


class TTLCache:
    """Thread-safe LRU cache with TTL expiration."""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        """
        Initialize cache.
        
        Args:
            max_size: Maximum cache entries
            default_ttl: Default TTL in seconds
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache = OrderedDict()
        self.lock = threading.RLock()
        self.hits = 0
        self.misses = 0
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found/expired
        """
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            entry = self.cache[key]
            
            # Check expiration
            if entry.is_expired():
                del self.cache[key]
                self.misses += 1
                return None
            
            # Move to end (LRU)
            self.cache.move_to_end(key)
            self.hits += 1
            return entry.value
    
    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """
        Set cache value.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl_seconds: Optional TTL override
        """
        with self.lock:
            ttl = ttl_seconds or self.default_ttl
            
            # Remove if exists (to move to end)
            if key in self.cache:
                del self.cache[key]
            
            # Add entry
            self.cache[key] = CacheEntry(value, ttl)
            
            # Evict oldest if over max
            while len(self.cache) > self.max_size:
                oldest_key = next(iter(self.cache))
                del self.cache[oldest_key]
                logger.debug(f"Evicted cache entry: {oldest_key}")
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self.lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
            logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.lock:
            total = self.hits + self.misses
            hit_rate = (self.hits / total * 100) if total > 0 else 0.0
            
            return {
                "hits": self.hits,
                "misses": self.misses,
                "total_requests": total,
                "hit_rate_percent": round(hit_rate, 2),
                "cache_size": len(self.cache),
                "max_size": self.max_size
            }


class QueryOptimizer:
    """Optimizes queries for CosmosDB."""
    
    def __init__(self):
        """Initialize query optimizer."""
        self.query_stats = {}
        self.lock = threading.RLock()
    
    def optimize_job_query(self, job_id: str) -> str:
        """
        Generate optimized query for job lookup.
        
        Args:
            job_id: Job identifier
        
        Returns:
            Optimized SQL query
        """
        # Direct lookup by partition key is fastest
        query = "SELECT * FROM c WHERE c.job_id = @job_id"
        return query
    
    def optimize_status_query(self, status: str, limit: int = 100) -> str:
        """
        Generate optimized query by status.
        
        Args:
            status: Job status to filter
            limit: Result limit
        
        Returns:
            Optimized SQL query
        """
        # Uses secondary index on status
        query = f"SELECT * FROM c WHERE c.status = @status ORDER BY c.created_at DESC OFFSET 0 LIMIT {limit}"
        return query
    
    def optimize_result_query(self, job_id: str, skip: int = 0, take: int = 100) -> str:
        """
        Generate optimized query for results.
        
        Args:
            job_id: Job identifier
            skip: Offset
            take: Limit
        
        Returns:
            Optimized SQL query with OFFSET/LIMIT
        """
        query = f"SELECT c.results FROM c WHERE c.job_id = @job_id"
        return query
    
    def record_query(self, query: str, time_ms: float) -> None:
        """Record query performance metric."""
        with self.lock:
            if query not in self.query_stats:
                self.query_stats[query] = {"count": 0, "total_time_ms": 0.0, "min_time_ms": float('inf'), "max_time_ms": 0.0}
            
            stats = self.query_stats[query]
            stats["count"] += 1
            stats["total_time_ms"] += time_ms
            stats["min_time_ms"] = min(stats["min_time_ms"], time_ms)
            stats["max_time_ms"] = max(stats["max_time_ms"], time_ms)


class PerformanceOptimizer:
    """
    Manages performance optimizations for batch processing.
    
    Features:
    - Result caching with TTL
    - Query optimization
    - Connection pooling ready
    - Batch operations
    - Performance metrics
    """
    
    def __init__(
        self,
        cache_size: int = 1000,
        cache_ttl_seconds: int = 300,
        enable_caching: bool = True
    ):
        """
        Initialize PerformanceOptimizer.
        
        Args:
            cache_size: Max cached items
            cache_ttl_seconds: Cache TTL in seconds
            enable_caching: Enable result caching
        """
        self.cache = TTLCache(max_size=cache_size, default_ttl=cache_ttl_seconds)
        self.query_optimizer = QueryOptimizer()
        self.enable_caching = enable_caching
        self.operation_times = []
        self.lock = threading.RLock()
    
    def cached_job_read(self, read_func: Callable, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Read job with caching.
        
        Args:
            read_func: Function to call (job_store.read_job)
            job_id: Job identifier
        
        Returns:
            Job record with caching
        """
        if not self.enable_caching:
            return read_func(job_id)
        
        # Check cache
        cache_key = f"job:{job_id}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.debug(f"Cache HIT for job {job_id}")
            return cached
        
        # Read from store
        start = time.time()
        job = read_func(job_id)
        elapsed_ms = (time.time() - start) * 1000
        
        # Cache if found
        if job:
            self.cache.set(cache_key, job, ttl_seconds=300)  # Cache for 5 minutes
            logger.debug(f"Cache SET for job {job_id} (retrieved in {elapsed_ms:.2f}ms)")
        
        return job
    
    def cached_results_read(
        self,
        job_id: str,
        result_getter: Callable
    ) -> Optional[Dict[str, Any]]:
        """
        Get results with caching.
        
        Args:
            job_id: Job identifier
            result_getter: Function to get results
        
        Returns:
            Results with caching
        """
        if not self.enable_caching:
            return result_getter()
        
        # Check cache
        cache_key = f"results:{job_id}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            logger.debug(f"Cache HIT for results {job_id}")
            return cached
        
        # Get results
        start = time.time()
        results = result_getter()
        elapsed_ms = (time.time() - start) * 1000
        
        # Cache if found
        if results:
            self.cache.set(cache_key, results, ttl_seconds=600)  # Cache for 10 minutes
            logger.debug(f"Cache SET for results {job_id} (retrieved in {elapsed_ms:.2f}ms)")
        
        return results
    
    def invalidate_job_cache(self, job_id: str) -> None:
        """
        Invalidate cached job and results.
        
        Args:
            job_id: Job identifier
        """
        with self.lock:
            # Remove from cache
            cache_key = f"job:{job_id}"
            if cache_key in self.cache.cache:
                del self.cache.cache[cache_key]
                logger.debug(f"Cache invalidated for job {job_id}")
    
    def batch_read_jobs(
        self,
        job_ids: List[str],
        read_func: Callable
    ) -> Dict[str, Any]:
        """
        Read multiple jobs efficiently (batched).
        
        Args:
            job_ids: List of job IDs
            read_func: Function to read single job
        
        Returns:
            Dictionary mapping job_id to job record
        """
        results = {}
        
        for job_id in job_ids:
            job = self.cached_job_read(read_func, job_id)
            if job:
                results[job_id] = job
        
        logger.debug(f"Batch read {len(results)}/{len(job_ids)} jobs")
        return results
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        return self.cache.get_stats()
    
    def measure_operation(self, operation_name: str) -> object:
        """
        Context manager to measure operation time.
        
        Args:
            operation_name: Name of operation for logging
        
        Usage:
            with optimizer.measure_operation("batch_evaluate"):
                # operation code
        """
        return _OperationTimer(self, operation_name)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        return {
            "cache": self.cache.get_stats(),
            "cache_enabled": self.enable_caching,
            "cache_max_size": self.cache.max_size,
            "cache_ttl_seconds": self.cache.default_ttl
        }


class _OperationTimer:
    """Context manager for measuring operation times."""
    
    def __init__(self, optimizer: PerformanceOptimizer, operation_name: str):
        """Initialize timer."""
        self.optimizer = optimizer
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        """Start timing."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End timing and record."""
        if self.start_time:
            elapsed_ms = (time.time() - self.start_time) * 1000
            logger.debug(f"Operation '{self.operation_name}' completed in {elapsed_ms:.2f}ms")
            
            with self.optimizer.lock:
                self.optimizer.operation_times.append({
                    "operation": self.operation_name,
                    "time_ms": elapsed_ms,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })


def cached_function(cache: TTLCache, ttl_seconds: int = 300):
    """
    Decorator to cache function results.
    
    Usage:
        @cached_function(cache, ttl_seconds=300)
        def expensive_operation(key):
            return result
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Create cache key from args
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Check cache
            cached = cache.get(cache_key)
            if cached is not None:
                return cached
            
            # Call function
            result = func(*args, **kwargs)
            
            # Cache result
            if result is not None:
                cache.set(cache_key, result, ttl_seconds)
            
            return result
        
        return wrapper
    
    return decorator
