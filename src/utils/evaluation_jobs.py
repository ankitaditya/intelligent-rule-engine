"""
Evaluation Job Manager

In-memory store for tracking background evaluation jobs with SSE streaming support.

Author: Ankit Aditya
Date:   2026-02-14
"""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class RowResult:
    index: int
    record_id: str
    matched: bool
    matched_category: Optional[str]
    rules_fired: List[str]
    duration_ms: float
    error: Optional[str] = None
    retries: int = 0


@dataclass
class EvaluationJob:
    job_id: str
    dataset_id: str
    dataset_name: str
    status: JobStatus = JobStatus.PENDING
    total_records: int = 0
    evaluated_count: int = 0
    matched_count: int = 0
    failed_count: int = 0
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    error: Optional[str] = None
    row_results: List[RowResult] = field(default_factory=list)
    metrics: Optional[Dict[str, Any]] = None
    # SSE subscribers (asyncio.Queue per listener)
    _subscribers: List[asyncio.Queue] = field(default_factory=list)
    _event_history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def elapsed_seconds(self) -> float:
        if not self.started_at:
            return 0
        end = self.completed_at or time.time()
        return round(end - self.started_at, 2)

    @property
    def progress_pct(self) -> float:
        if self.total_records == 0:
            return 0
        return round(self.evaluated_count / self.total_records * 100, 1)

    async def publish(self, event: Dict[str, Any]):
        """Send event to all SSE subscribers."""
        # Store a copy in event_history for late subscribers
        self._event_history.append(event)
        dead = []
        for q in self._subscribers:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subscribers.remove(q)

    def subscribe(self) -> asyncio.Queue:
        """Create a new SSE subscriber queue, replaying missed events."""
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        # Replay any events already published (late joiner catches up)
        for event in self._event_history:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                break
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self._subscribers:
            self._subscribers.remove(q)


class EvaluationJobManager:
    """In-memory store for evaluation jobs."""

    def __init__(self):
        self._jobs: Dict[str, EvaluationJob] = {}

    def create_job(self, dataset_id: str, dataset_name: str, total_records: int) -> EvaluationJob:
        job_id = f"eval-{uuid.uuid4().hex[:12]}"
        job = EvaluationJob(
            job_id=job_id,
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            total_records=total_records,
        )
        self._jobs[job_id] = job
        # Also index by dataset_id for easy lookup
        self._jobs[f"ds:{dataset_id}"] = job
        logger.info(f"Created evaluation job {job_id} for dataset {dataset_id} ({total_records} records)")
        return job

    def get_job(self, job_id: str) -> Optional[EvaluationJob]:
        return self._jobs.get(job_id)

    def get_by_dataset(self, dataset_id: str) -> Optional[EvaluationJob]:
        return self._jobs.get(f"ds:{dataset_id}")

    def cleanup_old_jobs(self, max_age_seconds: int = 3600):
        """Remove completed jobs older than max_age_seconds."""
        now = time.time()
        to_remove = []
        for key, job in self._jobs.items():
            if job.completed_at and (now - job.completed_at) > max_age_seconds:
                to_remove.append(key)
        for key in to_remove:
            del self._jobs[key]


# Singleton
_job_manager: Optional[EvaluationJobManager] = None


def get_job_manager() -> EvaluationJobManager:
    global _job_manager
    if _job_manager is None:
        _job_manager = EvaluationJobManager()
    return _job_manager
