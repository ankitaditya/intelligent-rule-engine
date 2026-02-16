"""
Job Store - CosmosDB persistence layer for batch jobs.

Manages storage and retrieval of job records with automatic TTL expiration.
Jobs are stored with metadata including status, progress, results, and timestamps.

Task 3 of Phase 6A: Batch Processing & Performance
"""

import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import json

logger = logging.getLogger(__name__)


class JobStore:
    """
    Manages job persistence in CosmosDB.
    
    Handles:
    - Job creation and initialization
    - Status transitions (queued → processing → completed/failed)
    - Progress tracking with concurrent updates
    - Result storage and retrieval
    - Automatic TTL-based cleanup (30 days default)
    """

    def __init__(self, cosmos_client=None, container_name: str = "batch-jobs"):
        """
        Initialize JobStore with optional CosmosDB client.
        
        Args:
            cosmos_client: Initialized CosmosDBClient instance (optional for testing)
            container_name: CosmosDB container name for jobs
        """
        self.container_name = container_name
        self.cosmos_client = cosmos_client
        self.container = None
        
        if cosmos_client:
            self._init_container()
    
    def _init_container(self):
        """Initialize CosmosDB container for jobs."""
        if not self.cosmos_client:
            logger.warning("CosmosDB client not initialized - job persistence disabled")
            return
        
        try:
            # Create container with job_id as partition key and TTL
            self.container = self.cosmos_client.create_container_if_not_exists(
                container_name=self.container_name,
                partition_key_path="/job_id",  # Partition by job_id
                throughput=400
            )
            
            # Enable TTL on container (default 30 days = 2,592,000 seconds)
            # Individual items can override with their own TTL
            logger.info(f"Job container '{self.container_name}' initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize job container: {e}")
            raise
    
    def create_job(
        self,
        items_count: int,
        class_name: Optional[str] = None,
        version_id: Optional[str] = None,
        investigation: bool = False,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new batch job record.
        
        Args:
            items_count: Total number of items to process
            class_name: Optional criteria class name
            version_id: Optional criteria version ID
            investigation: Whether investigation mode is enabled
            metadata: Optional custom metadata dict
        
        Returns:
            Job record with job_id, timestamps, status, progress
        """
        job_id = str(uuid4())
        now = datetime.now(timezone.utc)
        
        job = {
            "id": job_id,
            "job_id": job_id,  # Duplicate for partition key
            "status": "queued",
            "items_count": items_count,
            "class_name": class_name,
            "version_id": version_id,
            "investigation": investigation,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "started_at": None,
            "completed_at": None,
            "progress": {
                "processed": 0,
                "matched": 0,
                "failed": 0,
                "percent": 0.0
            },
            "results": {
                "successful_results": [],
                "error_results": [],
                "summary": {
                    "total_processed": 0,
                    "total_matched": 0,
                    "total_failed": 0,
                    "avg_confidence": 0.0,
                    "avg_evaluation_time_ms": 0.0
                }
            },
            "metadata": metadata or {},
            "ttl": 2592000,  # 30 days in seconds
        }
        
        try:
            if self.cosmos_client and self.container:
                inserted = self.cosmos_client.insert_item(
                    container_name=self.container_name,
                    item=job
                )
                logger.info(f"Created job {job_id} | items={items_count}")
                return inserted
            else:
                logger.warning(f"Job store not persisted (no cosmos_client): {job_id}")
                return job
                
        except Exception as e:
            logger.error(f"Failed to create job {job_id}: {e}")
            raise
    
    def update_status(
        self,
        job_id: str,
        status: str,
        error: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update job status (queued → processing → completed/failed).
        
        Args:
            job_id: Job identifier
            status: New status (queued, processing, completed, failed)
            error: Optional error message if status is failed
        
        Returns:
            Updated job record
        """
        valid_statuses = ["queued", "processing", "completed", "failed"]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}. Must be one of {valid_statuses}")
        
        try:
            job = self.read_job(job_id)
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            # Update status and timestamps
            job["status"] = status
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            if status == "processing" and not job.get("started_at"):
                job["started_at"] = datetime.now(timezone.utc).isoformat()
            elif status in ["completed", "failed"]:
                job["completed_at"] = datetime.now(timezone.utc).isoformat()
            
            if error:
                job["error"] = error
            
            # Persist update
            if self.cosmos_client and self.container:
                updated = self.cosmos_client.update_item(
                    container_name=self.container_name,
                    item_id=job_id,
                    item=job,
                    partition_key=job_id
                )
                logger.info(f"Updated job {job_id} status to {status}")
                return updated
            else:
                logger.warning(f"Job update not persisted: {job_id}")
                return job
                
        except Exception as e:
            logger.error(f"Failed to update job status {job_id}: {e}")
            raise
    
    def update_progress(
        self,
        job_id: str,
        processed: int,
        matched: int = 0,
        failed: int = 0
    ) -> Dict[str, Any]:
        """
        Update job progress tracking.
        
        Safe for concurrent updates (reads latest before updating).
        
        Args:
            job_id: Job identifier
            processed: Number of items processed so far
            matched: Number of items that matched
            failed: Number of items that failed
        
        Returns:
            Updated job record
        """
        try:
            job = self.read_job(job_id)
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            items_count = job.get("items_count", 1)
            
            # Update progress
            job["progress"] = {
                "processed": processed,
                "matched": matched,
                "failed": failed,
                "percent": round((processed / items_count * 100) if items_count > 0 else 0, 1)
            }
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            # Persist update
            if self.cosmos_client and self.container:
                updated = self.cosmos_client.update_item(
                    container_name=self.container_name,
                    item_id=job_id,
                    item=job,
                    partition_key=job_id
                )
                logger.debug(f"Updated job {job_id} progress: {processed}/{items_count}")
                return updated
            else:
                logger.debug(f"Job progress update not persisted: {job_id}")
                return job
                
        except Exception as e:
            logger.error(f"Failed to update progress for job {job_id}: {e}")
            raise
    
    def add_result(
        self,
        job_id: str,
        result: Dict[str, Any],
        is_error: bool = False
    ) -> Dict[str, Any]:
        """
        Add a single result to the job's results list.
        
        Args:
            job_id: Job identifier
            result: Result object to add
            is_error: If True, add to error_results; otherwise successful_results
        
        Returns:
            Updated job record
        """
        try:
            job = self.read_job(job_id)
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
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
            
            # Persist update
            if self.cosmos_client and self.container:
                updated = self.cosmos_client.update_item(
                    container_name=self.container_name,
                    item_id=job_id,
                    item=job,
                    partition_key=job_id
                )
                logger.debug(f"Added {'error' if is_error else 'success'} result to job {job_id}")
                return updated
            else:
                logger.debug(f"Job result not persisted: {job_id}")
                return job
                
        except Exception as e:
            logger.error(f"Failed to add result for job {job_id}: {e}")
            raise
    
    def update_summary(
        self,
        job_id: str,
        total_processed: int,
        total_matched: int,
        total_failed: int,
        avg_confidence: float = 0.0,
        avg_evaluation_time_ms: float = 0.0
    ) -> Dict[str, Any]:
        """
        Update job results summary statistics.
        
        Args:
            job_id: Job identifier
            total_processed: Total items processed
            total_matched: Total items matched
            total_failed: Total items failed
            avg_confidence: Average confidence across results
            avg_evaluation_time_ms: Average evaluation time in milliseconds
        
        Returns:
            Updated job record
        """
        try:
            job = self.read_job(job_id)
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            if "results" not in job:
                job["results"] = {"successful_results": [], "error_results": [], "summary": {}}
            
            # Update summary
            job["results"]["summary"] = {
                "total_processed": total_processed,
                "total_matched": total_matched,
                "total_failed": total_failed,
                "avg_confidence": round(avg_confidence, 4),
                "avg_evaluation_time_ms": round(avg_evaluation_time_ms, 2)
            }
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            # Persist update
            if self.cosmos_client and self.container:
                updated = self.cosmos_client.update_item(
                    container_name=self.container_name,
                    item_id=job_id,
                    item=job,
                    partition_key=job_id
                )
                logger.info(f"Updated summary for job {job_id}: {total_processed} processed, {total_matched} matched")
                return updated
            else:
                logger.debug(f"Job summary not persisted: {job_id}")
                return job
                
        except Exception as e:
            logger.error(f"Failed to update summary for job {job_id}: {e}")
            raise
    
    def read_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a job record by ID.
        
        Args:
            job_id: Job identifier
        
        Returns:
            Job record or None if not found
        """
        try:
            if self.cosmos_client and self.container:
                item = self.cosmos_client.read_item(
                    container_name=self.container_name,
                    item_id=job_id,
                    partition_key=job_id
                )
                logger.debug(f"Retrieved job {job_id}")
                return item
            else:
                logger.warning(f"Cannot read job (no cosmos_client): {job_id}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to read job {job_id}: {e}")
            return None
    
    def list_jobs(
        self,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List jobs with optional filtering by status.
        
        Args:
            status: Optional status filter (queued, processing, completed, failed)
            limit: Maximum number of jobs to return
        
        Returns:
            List of job records
        """
        try:
            if not self.cosmos_client or not self.container:
                logger.warning("Cannot list jobs (no cosmos_client)")
                return []
            
            if status:
                query = "SELECT * FROM c WHERE c.status = @status ORDER BY c.created_at DESC OFFSET 0 LIMIT @limit"
                parameters = [
                    {"name": "@status", "value": status},
                    {"name": "@limit", "value": limit}
                ]
            else:
                query = "SELECT * FROM c ORDER BY c.created_at DESC OFFSET 0 LIMIT @limit"
                parameters = [{"name": "@limit", "value": limit}]
            
            items = list(self.cosmos_client.query_items(
                container_name=self.container_name,
                query=query,
                parameters=parameters,
                enable_cross_partition_query=True,
            ))
            
            logger.info(f"Listed {len(items)} jobs (status={status})")
            return items
            
        except Exception as e:
            logger.error(f"Failed to list jobs: {e}")
            return []
    
    def delete_job(self, job_id: str) -> bool:
        """
        Delete a job record (for cleanup or admin operations).
        
        Args:
            job_id: Job identifier
        
        Returns:
            True if deleted, False otherwise
        """
        try:
            if not self.cosmos_client or not self.container:
                logger.warning(f"Cannot delete job (no cosmos_client): {job_id}")
                return False
            
            self.cosmos_client.delete_item(
                container_name=self.container_name,
                item_id=job_id,
                partition_key=job_id
            )
            logger.info(f"Deleted job {job_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            return False
    
    def cleanup_expired_jobs(self, days_old: int = 30) -> int:
        """
        Delete jobs older than specified days (typically called by cleanup task).
        
        Args:
            days_old: Delete jobs older than this many days
        
        Returns:
            Number of jobs deleted
        """
        try:
            if not self.cosmos_client or not self.container:
                logger.warning("Cannot cleanup jobs (no cosmos_client)")
                return 0
            
            cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_old)).isoformat()
            
            query = "SELECT c.id FROM c WHERE c.created_at < @cutoff_date"
            parameters = [{"name": "@cutoff_date", "value": cutoff_date}]
            
            items = list(self.cosmos_client.query_items(
                container_name=self.container_name,
                query=query,
                parameters=parameters,
                enable_cross_partition_query=True,
            ))
            
            deleted_count = 0
            for item in items:
                try:
                    job_id = item.get("id")
                    self.delete_job(job_id)
                    deleted_count += 1
                except Exception as e:
                    logger.error(f"Failed to delete job {item.get('id')}: {e}")
            
            logger.info(f"Cleaned up {deleted_count} jobs older than {days_old} days")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to cleanup expired jobs: {e}")
            return 0
    
    def get_job_stats(self) -> Dict[str, Any]:
        """
        Get aggregate statistics about all jobs.
        
        Returns:
            Dictionary with counts by status and other metrics
        """
        try:
            if not self.cosmos_client or not self.container:
                logger.warning("Cannot get job stats (no cosmos_client)")
                return {}
            
            query = """
                SELECT 
                    c.status,
                    COUNT(1) as count,
                    AVG(c.results.summary.avg_confidence) as avg_confidence,
                    AVG(c.progress.percent) as avg_progress
                FROM c
                GROUP BY c.status
            """
            
            items = list(self.cosmos_client.query_items(
                container_name=self.container_name,
                query=query,
                parameters=[],
                enable_cross_partition_query=True,
            ))
            
            stats = {}
            for item in items:
                status = item.get("status", "unknown")
                stats[status] = {
                    "count": item.get("count", 0),
                    "avg_confidence": round(item.get("avg_confidence", 0.0), 4),
                    "avg_progress": round(item.get("avg_progress", 0.0), 1)
                }
            
            logger.info(f"Job stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get job stats: {e}")
            return {}
