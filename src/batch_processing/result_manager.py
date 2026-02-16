"""
Result Manager - Pagination and retrieval of batch job results.

Handles efficient result retrieval with pagination, filtering, and aggregation.
Optimized for large result sets with minimal memory usage.

Task 5 of Phase 6B: Performance Optimization
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
import json

logger = logging.getLogger(__name__)


class PaginationParams:
    """Pagination parameters for result queries."""
    
    def __init__(self, skip: int = 0, take: int = 100, sort_by: str = "index", sort_desc: bool = False):
        """
        Initialize pagination parameters.
        
        Args:
            skip: Number of results to skip (offset)
            take: Number of results to take (limit)
            sort_by: Field to sort by (index, confidence, time, category)
            sort_desc: Sort in descending order (default ascending)
        """
        self.skip = max(0, skip)  # Never negative
        self.take = min(max(1, take), 1000)  # Between 1 and 1000
        self.sort_by = sort_by
        self.sort_desc = sort_desc
    
    def __repr__(self) -> str:
        return f"Pagination(skip={self.skip}, take={self.take}, sort={self.sort_by}, desc={self.sort_desc})"


class ResultFilter:
    """Filter criteria for result queries."""
    
    def __init__(
        self,
        status: Optional[str] = None,
        category: Optional[str] = None,
        min_confidence: Optional[float] = None,
        max_confidence: Optional[float] = None,
        has_error: Optional[bool] = None
    ):
        """
        Initialize result filter.
        
        Args:
            status: Filter by status (match/no_match/error)
            category: Filter by matched category
            min_confidence: Minimum confidence threshold
            max_confidence: Maximum confidence threshold
            has_error: Filter by presence of errors
        """
        self.status = status
        self.category = category
        self.min_confidence = min_confidence
        self.max_confidence = max_confidence
        self.has_error = has_error
    
    def matches(self, result: Dict[str, Any]) -> bool:
        """Check if result matches filter criteria."""
        # Status filter
        if self.status:
            result_status = "match" if result.get("matched") else "no_match"
            if "error" in result:
                result_status = "error"
            if result_status != self.status:
                return False
        
        # Category filter
        if self.category and result.get("category") != self.category:
            return False
        
        # Confidence range filter
        confidence = result.get("confidence", 0.0)
        if self.min_confidence is not None and confidence < self.min_confidence:
            return False
        if self.max_confidence is not None and confidence > self.max_confidence:
            return False
        
        # Error presence filter
        if self.has_error is not None:
            has_error = "error" in result
            if has_error != self.has_error:
                return False
        
        return True


class ResultManager:
    """
    Manages efficient result retrieval and pagination.
    
    Optimized for:
    - Large result sets (100K+ items)
    - Memory efficiency (streaming)
    - Fast pagination
    - Complex filtering
    - Result aggregation
    """
    
    def __init__(self, job_store=None):
        """
        Initialize ResultManager.
        
        Args:
            job_store: JobStore instance for accessing results
        """
        self.job_store = job_store
    
    def get_results_page(
        self,
        job_id: str,
        pagination: Optional[PaginationParams] = None,
        filter_criteria: Optional[ResultFilter] = None,
        include_errors: bool = True
    ) -> Dict[str, Any]:
        """
        Get paginated results for a job.
        
        Args:
            job_id: Job identifier
            pagination: Pagination parameters (default: skip=0, take=100)
            filter_criteria: Result filter criteria (optional)
            include_errors: Include error results in response
        
        Returns:
            Dictionary with paginated results, metadata, and page info
        """
        if not pagination:
            pagination = PaginationParams()
        if not filter_criteria:
            filter_criteria = ResultFilter()
        
        try:
            # Get job from store
            if not self.job_store:
                logger.error("ResultManager not initialized with JobStore")
                return {"error": "ResultManager not initialized", "results": []}
            
            job = self.job_store.read_job(job_id)
            if not job:
                logger.warning(f"Job not found: {job_id}")
                return {"error": f"Job not found: {job_id}", "results": []}
            
            # Extract results
            results_data = job.get("results", {})
            all_results = []
            
            # Collect all results
            if results_data.get("successful_results"):
                all_results.extend(results_data["successful_results"])
            
            if include_errors and results_data.get("error_results"):
                all_results.extend(results_data["error_results"])
            
            # Apply filters
            filtered_results = [r for r in all_results if filter_criteria.matches(r)]
            
            # Sort results
            filtered_results = self._sort_results(filtered_results, pagination)
            
            # Calculate pagination
            total_count = len(filtered_results)
            start_idx = pagination.skip
            end_idx = min(pagination.skip + pagination.take, total_count)
            
            # Extract page
            page_results = filtered_results[start_idx:end_idx]
            
            # Build response
            response = {
                "job_id": job_id,
                "pagination": {
                    "skip": pagination.skip,
                    "take": pagination.take,
                    "total_count": total_count,
                    "page_count": len(page_results),
                    "has_more": end_idx < total_count,
                    "next_skip": end_idx if end_idx < total_count else None
                },
                "filter": {
                    "status": filter_criteria.status,
                    "category": filter_criteria.category,
                    "min_confidence": filter_criteria.min_confidence,
                    "max_confidence": filter_criteria.max_confidence
                },
                "results": page_results,
                "retrieved_at": datetime.now(timezone.utc).isoformat()
            }
            
            logger.debug(
                f"Retrieved results for {job_id}: "
                f"total={total_count}, page={len(page_results)}, "
                f"skip={pagination.skip}, take={pagination.take}"
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to get results page for job {job_id}: {e}")
            return {"error": str(e), "results": []}
    
    def get_results_by_category(
        self,
        job_id: str,
        pagination: Optional[PaginationParams] = None
    ) -> Dict[str, Any]:
        """
        Get results grouped by category with pagination per category.
        
        Args:
            job_id: Job identifier
            pagination: Pagination parameters
        
        Returns:
            Dictionary with results grouped by category
        """
        if not pagination:
            pagination = PaginationParams()
        
        try:
            # Get job
            if not self.job_store:
                return {"error": "ResultManager not initialized"}
            
            job = self.job_store.read_job(job_id)
            if not job:
                return {"error": f"Job not found: {job_id}"}
            
            # Group results by category
            results_data = job.get("results", {})
            all_results = results_data.get("successful_results", [])
            
            grouped = {}
            for result in all_results:
                category = result.get("category", "no_match")
                if category not in grouped:
                    grouped[category] = []
                grouped[category].append(result)
            
            # Apply pagination to each group
            paginated_groups = {}
            for category, results in grouped.items():
                paginated_groups[category] = {
                    "total": len(results),
                    "results": results[pagination.skip:pagination.skip + pagination.take]
                }
            
            response = {
                "job_id": job_id,
                "grouped_results": paginated_groups,
                "total_categories": len(grouped),
                "pagination": pagination.__dict__
            }
            
            logger.debug(f"Retrieved grouped results for {job_id}: {len(grouped)} categories")
            return response
            
        except Exception as e:
            logger.error(f"Failed to get grouped results for job {job_id}: {e}")
            return {"error": str(e)}
    
    def get_result_statistics(
        self,
        job_id: str,
        filter_criteria: Optional[ResultFilter] = None
    ) -> Dict[str, Any]:
        """
        Get detailed statistics about results.
        
        Args:
            job_id: Job identifier
            filter_criteria: Optional filter to apply before stats
        
        Returns:
            Dictionary with detailed statistics
        """
        if not filter_criteria:
            filter_criteria = ResultFilter()
        
        try:
            # Get job
            if not self.job_store:
                return {"error": "ResultManager not initialized"}
            
            job = self.job_store.read_job(job_id)
            if not job:
                return {"error": f"Job not found: {job_id}"}
            
            # Get summary
            summary = job.get("results", {}).get("summary", {})
            
            # Calculate additional stats
            all_results = []
            results_data = job.get("results", {})
            if results_data.get("successful_results"):
                all_results.extend(results_data["successful_results"])
            if results_data.get("error_results"):
                all_results.extend(results_data["error_results"])
            
            filtered_results = [r for r in all_results if filter_criteria.matches(r)]
            
            # Calculate percentiles
            confidences = [r.get("confidence", 0.0) for r in filtered_results if "confidence" in r]
            times = [r.get("evaluation_time_ms", 0.0) for r in filtered_results if "evaluation_time_ms" in r]
            
            stats = {
                "job_id": job_id,
                "counts": {
                    "total": summary.get("total_processed", 0),
                    "matched": summary.get("total_matched", 0),
                    "failed": summary.get("total_failed", 0),
                    "unmatched": summary.get("total_processed", 0) - summary.get("total_matched", 0)
                },
                "confidence": {
                    "average": round(summary.get("avg_confidence", 0.0), 4),
                    "min": round(min(confidences) if confidences else 0.0, 4),
                    "max": round(max(confidences) if confidences else 0.0, 4),
                    "p50": round(sorted(confidences)[len(confidences)//2] if confidences else 0.0, 4),
                    "p95": round(sorted(confidences)[int(len(confidences)*0.95)] if len(confidences) > 20 else 0.0, 4)
                },
                "timing": {
                    "average_ms": round(summary.get("avg_evaluation_time_ms", 0.0), 2),
                    "min_ms": round(min(times) if times else 0.0, 2),
                    "max_ms": round(max(times) if times else 0.0, 2)
                },
                "throughput_items_per_sec": round(
                    summary.get("total_processed", 0) / (summary.get("total_time_ms", 1) / 1000) 
                    if summary.get("total_time_ms", 0) > 0 else 0, 2
                )
            }
            
            logger.debug(f"Calculated statistics for job {job_id}")
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get statistics for job {job_id}: {e}")
            return {"error": str(e)}
    
    def export_results_to_json(
        self,
        job_id: str,
        include_errors: bool = True,
        filter_criteria: Optional[ResultFilter] = None
    ) -> Dict[str, Any]:
        """
        Export all results as JSON for download.
        
        Args:
            job_id: Job identifier
            include_errors: Include error results
            filter_criteria: Optional filter
        
        Returns:
            Dictionary suitable for JSON serialization
        """
        if not filter_criteria:
            filter_criteria = ResultFilter()
        
        try:
            # Get job
            if not self.job_store:
                return {"error": "ResultManager not initialized"}
            
            job = self.job_store.read_job(job_id)
            if not job:
                return {"error": f"Job not found: {job_id}"}
            
            # Collect results
            results_data = job.get("results", {})
            all_results = []
            
            if results_data.get("successful_results"):
                all_results.extend(results_data["successful_results"])
            if include_errors and results_data.get("error_results"):
                all_results.extend(results_data["error_results"])
            
            # Apply filter
            filtered = [r for r in all_results if filter_criteria.matches(r)]
            
            # Build export
            export = {
                "metadata": {
                    "job_id": job_id,
                    "status": job.get("status"),
                    "created_at": job.get("created_at"),
                    "completed_at": job.get("completed_at"),
                    "class_name": job.get("class_name"),
                    "version_id": job.get("version_id"),
                    "total_items": job.get("items_count"),
                    "exported_at": datetime.now(timezone.utc).isoformat()
                },
                "summary": results_data.get("summary", {}),
                "results": filtered
            }
            
            logger.info(f"Exported {len(filtered)} results from job {job_id}")
            return export
            
        except Exception as e:
            logger.error(f"Failed to export results for job {job_id}: {e}")
            return {"error": str(e)}
    
    def get_results_stream(
        self,
        job_id: str,
        batch_size: int = 100,
        filter_criteria: Optional[ResultFilter] = None
    ):
        """
        Stream results in batches (generator pattern for memory efficiency).
        
        Args:
            job_id: Job identifier
            batch_size: Size of each batch
            filter_criteria: Optional filter
        
        Yields:
            Tuples of (batch_index, results_batch)
        """
        if not filter_criteria:
            filter_criteria = ResultFilter()
        
        try:
            # Get job
            if not self.job_store:
                logger.error("ResultManager not initialized")
                return
            
            job = self.job_store.read_job(job_id)
            if not job:
                logger.warning(f"Job not found: {job_id}")
                return
            
            # Collect results
            results_data = job.get("results", {})
            all_results = []
            
            if results_data.get("successful_results"):
                all_results.extend(results_data["successful_results"])
            if results_data.get("error_results"):
                all_results.extend(results_data["error_results"])
            
            # Apply filter
            filtered = [r for r in all_results if filter_criteria.matches(r)]
            
            # Stream in batches
            batch_index = 0
            for i in range(0, len(filtered), batch_size):
                batch = filtered[i:i + batch_size]
                yield (batch_index, batch)
                batch_index += 1
            
            logger.debug(f"Streamed {batch_index} batches from job {job_id}")
            
        except Exception as e:
            logger.error(f"Failed to stream results for job {job_id}: {e}")
    
    def _sort_results(self, results: List[Dict[str, Any]], pagination: PaginationParams) -> List[Dict[str, Any]]:
        """Sort results according to pagination parameters."""
        if not results:
            return results
        
        # Determine sort key
        sort_key = None
        if pagination.sort_by == "confidence":
            sort_key = lambda r: r.get("confidence", 0.0)
        elif pagination.sort_by == "time":
            sort_key = lambda r: r.get("evaluation_time_ms", 0.0)
        elif pagination.sort_by == "category":
            sort_key = lambda r: r.get("category", "") or "zzz_no_match"
        else:  # "index" or default
            sort_key = lambda r: r.get("index", 0)
        
        # Sort and return
        return sorted(results, key=sort_key, reverse=pagination.sort_desc)
