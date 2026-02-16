"""
Task models and data structures for Celery tasks.

Defines:
- Task state models
- Result models
- Job models (basic - expanded in batch_processing module)
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Celery task status enum."""
    PENDING = "PENDING"
    RECEIVED = "RECEIVED"
    STARTED = "STARTED"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    RETRY = "RETRY"
    REVOKED = "REVOKED"


class JobStatus(str, Enum):
    """Batch job status enum."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class EvaluationResultModel(BaseModel):
    """Model for a single evaluation result."""
    text: str
    matched: bool
    category: Optional[str] = None
    confidence: float = 0.0
    evaluation_time_ms: int
    error: Optional[str] = None
    rules_matched: List[str] = Field(default_factory=list)

    class Config:
        json_schema_extra = {
            "example": {
                "text": "Invoice rejected due to system error",
                "matched": True,
                "category": "disputes.system_error",
                "confidence": 0.87,
                "evaluation_time_ms": 234,
                "error": None,
                "rules_matched": ["keyword_invoice", "regex_error_pattern"],
            }
        }


class BatchJobModel(BaseModel):
    """Model for batch job metadata."""
    job_id: str
    status: JobStatus
    total_items: int
    processed_items: int
    failed_items: int
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    errors: List[Dict[str, Any]] = Field(default_factory=list)

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "batch-123456",
                "status": "processing",
                "total_items": 1000,
                "processed_items": 456,
                "failed_items": 2,
                "created_at": "2026-02-06T15:30:00Z",
                "started_at": "2026-02-06T15:30:10Z",
                "completed_at": None,
                "errors": [],
            }
        }


class TaskProgressModel(BaseModel):
    """Model for task progress tracking."""
    task_id: str
    task_name: str
    status: TaskStatus
    progress: Optional[float] = None  # 0.0 to 1.0
    current: int = 0
    total: int = 0
    started_at: Optional[datetime] = None
    updated_at: datetime
    errors: List[str] = Field(default_factory=list)

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "abc123def456",
                "task_name": "evaluate_batch",
                "status": "STARTED",
                "progress": 0.45,
                "current": 450,
                "total": 1000,
                "started_at": "2026-02-06T15:30:10Z",
                "updated_at": "2026-02-06T15:30:45Z",
                "errors": [],
            }
        }


@dataclass
class TaskContext:
    """Context for task execution."""
    task_id: str
    task_name: str
    job_id: Optional[str] = None
    class_name: Optional[str] = None
    user_id: Optional[str] = None
    request_id: Optional[str] = None
    created_at: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    def to_json(self) -> Dict[str, str]:
        """Convert to JSON-serializable dict."""
        result = self.to_dict()
        if self.created_at:
            result["created_at"] = self.created_at.isoformat()
        return result


class ResultBatch(BaseModel):
    """Model for batch result set."""
    results: List[EvaluationResultModel]
    total_count: int
    skip: int
    take: int
    next_cursor: Optional[int] = None
    summary: Optional[Dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "results": [
                    {
                        "text": "Invoice 123 needs review",
                        "matched": True,
                        "category": "disputes",
                        "confidence": 0.92,
                        "evaluation_time_ms": 150,
                        "error": None,
                        "rules_matched": ["keyword"],
                    }
                ],
                "total_count": 1000,
                "skip": 0,
                "take": 100,
                "next_cursor": 100,
                "summary": {
                    "total": 1000,
                    "matched": 756,
                    "unmatched": 244,
                    "avg_confidence": 0.85,
                    "avg_time_ms": 185,
                },
            }
        }
