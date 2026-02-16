"""
Metrics Schema Module

Defines Pydantic models for performance and accuracy metrics.

Author: Ankit Aditya
Date:   2026-02-13
"""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class MetricsCache(BaseModel):
    """Cache entry for evaluation metrics"""
    dataset_id: str = Field(description="Dataset ID")
    metrics_data: Dict[str, Any] = Field(description="Cached metrics")
    cached_timestamp: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(description="Cache expiration time")


class MetricsQuery(BaseModel):
    """Query parameters for metrics"""
    dataset_id: str = Field(description="Dataset ID to fetch metrics for")
    include_rules: bool = Field(True, description="Include rule-level metrics")
    include_categories: bool = Field(True, description="Include category-level metrics")
