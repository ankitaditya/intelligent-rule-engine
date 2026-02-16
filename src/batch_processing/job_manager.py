"""
Job Manager - Manages batch job lifecycle and orchestration.

Handles job state transitions, progress tracking, result accumulation,
and coordination between Celery tasks and the JobStore.

Task 4 of Phase 6A: Batch Processing & Performance
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from enum import Enum

from .job_store import JobStore

logger = logging.getLogger(__name__)


class JobStatus(Enum):
    """Job lifecycle states."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobManager:
    """
    Manages complete job lifecycle from creation to completion.
    
    Responsibilities:
    - Create and initialize jobs
    - Track status transitions
    - Monitor progress
    - Accumulate results
    - Handle retries and errors
    """
    
    def __init__(self, job_store: Optional[JobStore] = None):
        """
        Initialize JobManager with optional JobStore.
        
        Args:
            job_store: JobStore instance (None for testing)
        """
        self.job_store = job_store or JobStore()
        self._job_cache = {}  # In-memory cache for faster access during batch processing
    
    def create_job(
        self,
        items_count: int,
        class_name: Optional[str] = None,
        version_id: Optional[str] = None,
        investigation: bool = False,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new batch job.
        
        Args:
            items_count: Total items to process
            class_name: Optional criteria class
            version_id: Optional criteria version
            investigation: Enable investigation mode
            metadata: Custom metadata dict
        
        Returns:
            Job record with job_id and initial state
        """
        try:
            job = self.job_store.create_job(
                items_count=items_count,
                class_name=class_name,
                version_id=version_id,
                investigation=investigation,
                metadata=metadata
            )
            
            # Cache job locally
            self._job_cache[job["job_id"]] = job
            
            logger.info(f"Created job {job['job_id']} with {items_count} items")
            return job
            
        except Exception as e:
            logger.error(f"Failed to create job: {e}")
            raise
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get job by ID (uses cache first, then queries store).
        
        Args:
            job_id: Job identifier
        
        Returns:
            Job record or None
        """
        # Try cache first (always check cache, even if store not available)
        if job_id in self._job_cache:
            return self._job_cache[job_id]
        
        # Query store (if available)
        try:
            job = self.job_store.read_job(job_id)
            if job:
                self._job_cache[job_id] = job
                return job
        except Exception as e:
            logger.debug(f"Could not read from store for {job_id}: {e}")
        
        # Return None if not in cache and not in store
        return None
    
    def start_processing(self, job_id: str) -> bool:
        """
        Mark job as processing (transition from queued).
        
        Args:
            job_id: Job identifier
        
        Returns:
            True if successful
        """
        try:
            job = self.get_job(job_id)
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            if job.get("status") != JobStatus.QUEUED.value:
                logger.warning(f"Cannot start processing - job {job_id} status is {job.get('status')}")
                return False
            
            # Use update_job_status which handles both cache and persistence
            return self.update_job_status(
                job_id=job_id,
                status=JobStatus.PROCESSING.value
            )
            
        except Exception as e:
            logger.error(f"Failed to start processing job {job_id}: {e}")
            return False
    
    def update_job_status(
        self,
        job_id: str,
        status: str,
        error: Optional[str] = None
    ) -> bool:
        """
        Update job status with optional error message.
        
        Args:
            job_id: Job identifier
            status: New status (queued, processing, completed, failed)
            error: Optional error message
        
        Returns:
            True if successful
        """
        try:
            valid_statuses = [s.value for s in JobStatus]
            if status not in valid_statuses:
                logger.error(f"Invalid status: {status}")
                return False
            
            # Check cache first (for in-memory operation)
            job = self._job_cache.get(job_id)
            if not job:
                # Try to load from store
                job = self.job_store.read_job(job_id)
            
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            # Update status locally
            job["status"] = status
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            if status == "processing" and not job.get("started_at"):
                job["started_at"] = datetime.now(timezone.utc).isoformat()
            elif status in ["completed", "failed"]:
                job["completed_at"] = datetime.now(timezone.utc).isoformat()
            
            if error:
                job["error"] = error
            
            # Update in cache
            self._job_cache[job_id] = job
            
            # Try to persist to store
            try:
                self.job_store.update_status(
                    job_id=job_id,
                    status=status,
                    error=error
                )
            except Exception as e:
                logger.debug(f"Could not persist to store: {e}")
            
            logger.info(f"Updated job {job_id} status to {status}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update job {job_id} status: {e}")
            return False
    
    def update_progress(
        self,
        job_id: str,
        processed: int,
        matched: int = 0,
        failed: int = 0
    ) -> bool:
        """
        Update job progress tracking.
        
        Safe for concurrent calls - reads latest before updating.
        
        Args:
            job_id: Job identifier
            processed: Items processed
            matched: Items matched
            failed: Items failed
        
        Returns:
            True if successful
        """
        try:
            # Check cache first (for in-memory operation)
            job = self._job_cache.get(job_id)
            if not job:
                job = self.job_store.read_job(job_id)
            
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            items_count = job.get("items_count", 1)
            
            # Update progress
            job["progress"] = {
                "processed": processed,
                "matched": matched,
                "failed": failed,
                "percent": round((processed / items_count * 100) if items_count > 0 else 0, 1)
            }
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            # Update in cache
            self._job_cache[job_id] = job
            
            # Try to persist to store
            try:
                self.job_store.update_progress(
                    job_id=job_id,
                    processed=processed,
                    matched=matched,
                    failed=failed
                )
            except Exception as e:
                logger.debug(f"Could not persist progress to store: {e}")
            
            progress = job.get("progress", {})
            logger.debug(
                f"Job {job_id} progress: {processed}/{items_count} "
                f"({progress.get('percent')}%) - matched={matched}, failed={failed}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to update progress for job {job_id}: {e}")
            return False
    
    def add_result(
        self,
        job_id: str,
        result: Dict[str, Any],
        is_error: bool = False
    ) -> bool:
        """
        Add a single result to job results collection.
        
        Args:
            job_id: Job identifier
            result: Result object
            is_error: If True, add to errors; else successes
        
        Returns:
            True if successful
        """
        try:
            # Check cache first
            job = self._job_cache.get(job_id)
            if not job:
                job = self.job_store.read_job(job_id)
            
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            # Initialize results if needed
            if "results" not in job:
                job["results"] = {
                    "successful_results": [],
                    "error_results": [],
                    "summary": {
                        "total_processed": 0,
                        "total_matched": 0,
                        "total_failed": 0,
                        "avg_confidence": 0.0,
                        "avg_evaluation_time_ms": 0.0
                    }
                }
            
            # Add result to appropriate list
            if is_error:
                job["results"]["error_results"].append(result)
            else:
                job["results"]["successful_results"].append(result)
            
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            # Update in cache
            self._job_cache[job_id] = job
            
            # Try to persist
            try:
                self.job_store.add_result(
                    job_id=job_id,
                    result=result,
                    is_error=is_error
                )
            except Exception as e:
                logger.debug(f"Could not persist result to store: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to add result for job {job_id}: {e}")
            return False
    
    def finalize_job(
        self,
        job_id: str,
        final_status: str,
        total_matched: int = 0,
        total_processed: int = 0,
        total_failed: int = 0,
        avg_confidence: float = 0.0,
        avg_evaluation_time_ms: float = 0.0
    ) -> bool:
        """
        Finalize job with completion summary.
        
        Args:
            job_id: Job identifier
            final_status: Final status (completed or failed)
            total_matched: Total matched items
            total_processed: Total processed items
            total_failed: Total failed items
            avg_confidence: Average confidence
            avg_evaluation_time_ms: Average evaluation time
        
        Returns:
            True if successful
        """
        try:
            # Check cache first
            job = self._job_cache.get(job_id)
            if not job:
                job = self.job_store.read_job(job_id)
            
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            # Update summary in memory
            if "results" not in job:
                job["results"] = {"successful_results": [], "error_results": [], "summary": {}}
            
            job["results"]["summary"] = {
                "total_processed": total_processed,
                "total_matched": total_matched,
                "total_failed": total_failed,
                "avg_confidence": round(avg_confidence, 4),
                "avg_evaluation_time_ms": round(avg_evaluation_time_ms, 2)
            }
            
            # Update final status
            job["status"] = final_status
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            if final_status in ["completed", "failed"]:
                job["completed_at"] = datetime.now(timezone.utc).isoformat()
            
            # Update cache
            self._job_cache[job_id] = job
            
            # Try to persist to store
            try:
                self.job_store.update_summary(
                    job_id=job_id,
                    total_processed=total_processed,
                    total_matched=total_matched,
                    total_failed=total_failed,
                    avg_confidence=avg_confidence,
                    avg_evaluation_time_ms=avg_evaluation_time_ms
                )
                self.job_store.update_status(
                    job_id=job_id,
                    status=final_status
                )
            except Exception as e:
                logger.debug(f"Could not persist finalization to store: {e}")
            
            logger.info(
                f"Finalized job {job_id}: status={final_status}, "
                f"processed={total_processed}, matched={total_matched}, "
                f"failed={total_failed}, avg_confidence={avg_confidence:.2f}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to finalize job {job_id}: {e}")
            return False
    
    def handle_job_error(
        self,
        job_id: str,
        error_message: str,
        retry_count: int = 0,
        max_retries: int = 3
    ) -> bool:
        """
        Handle job errors with retry logic.
        
        Args:
            job_id: Job identifier
            error_message: Error description
            retry_count: Current retry attempt
            max_retries: Maximum retries allowed
        
        Returns:
            True if retrying, False if giving up
        """
        try:
            job = self.get_job(job_id)
            if not job:
                logger.error(f"Job not found: {job_id}")
                return False
            
            if retry_count < max_retries:
                # Retry
                logger.warning(
                    f"Job {job_id} error (attempt {retry_count + 1}/{max_retries}): "
                    f"{error_message}. Retrying..."
                )
                
                # Record error in metadata
                if "errors" not in job:
                    job["errors"] = []
                job["errors"].append({
                    "attempt": retry_count + 1,
                    "error": error_message,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                # Keep processing
                return True
            else:
                # Give up
                logger.error(
                    f"Job {job_id} failed after {max_retries} retries: {error_message}"
                )
                
                # Mark as failed
                self.job_store.update_status(
                    job_id=job_id,
                    status=JobStatus.FAILED.value,
                    error=error_message
                )
                
                return False
                
        except Exception as e:
            logger.error(f"Failed to handle job error for {job_id}: {e}")
            return False
    
    def list_jobs(
        self,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List jobs with optional status filter.
        
        Args:
            status: Filter by status (queued, processing, completed, failed)
            limit: Max results
        
        Returns:
            List of job records
        """
        try:
            return self.job_store.list_jobs(status=status, limit=limit)
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}")
            return []
    
    def get_job_summary(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get job summary for display/reporting.
        
        Args:
            job_id: Job identifier
        
        Returns:
            Job summary dict or None
        """
        try:
            job = self.get_job(job_id)
            if not job:
                return None
            
            return {
                "job_id": job["job_id"],
                "status": job.get("status"),
                "items_count": job.get("items_count"),
                "progress": job.get("progress"),
                "summary": job.get("results", {}).get("summary"),
                "created_at": job.get("created_at"),
                "started_at": job.get("started_at"),
                "completed_at": job.get("completed_at"),
                "class_name": job.get("class_name"),
                "investigation": job.get("investigation")
            }
            
        except Exception as e:
            logger.error(f"Failed to get job summary for {job_id}: {e}")
            return None
    
    def clear_cache(self, job_id: Optional[str] = None):
        """
        Clear in-memory job cache.
        
        Args:
            job_id: If provided, clear only this job; else clear all
        """
        if job_id:
            self._job_cache.pop(job_id, None)
            logger.debug(f"Cleared cache for job {job_id}")
        else:
            self._job_cache.clear()
            logger.debug("Cleared all job cache")
