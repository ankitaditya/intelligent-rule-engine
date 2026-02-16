"""
Dataset Management Schema Module

Defines Pydantic models for dataset CRUD, records, and evaluation.
Supports multiple dataset sources: CSV imports, manual creation, synthetic generation.

Author: Ankit Aditya
Date:   2026-02-13
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class DatasetSourceType(str, Enum):
    """Source types for datasets"""
    CSV = "csv"
    MANUAL = "manual"
    SYNTHETIC = "synthetic"


class DatasetStatusType(str, Enum):
    """Status of a dataset"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class DatasetRecord(BaseModel):
    """Individual record within a dataset"""
    id: str = Field(description="Unique record ID")
    text: str = Field(description="Email body or input text")
    category: Optional[str] = Field(None, description="Ground truth category (if labeled)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "rec-001",
                "text": "Invoice INV-001 payment status query...",
                "category": "payment_status_query",
                "metadata": {"source": "email", "vendor": "ABC Corp"}
            }
        }


class DatasetCreateRequest(BaseModel):
    """Request to create a new dataset"""
    name: str = Field(description="Dataset name")
    source: DatasetSourceType = Field(description="Source type of dataset")
    records: List[DatasetRecord] = Field(description="Dataset records")
    description: Optional[str] = Field(None, description="Dataset description")
    has_ground_truth: bool = Field(False, description="Whether records have labeled categories")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "AP Emails Q1 2024",
                "source": "csv",
                "records": [
                    {
                        "id": "rec-001",
                        "text": "Need to process invoice...",
                        "category": "invoice_processing"
                    }
                ],
                "has_ground_truth": True
            }
        }


class DatasetUpdateRequest(BaseModel):
    """Request to update a dataset"""
    name: Optional[str] = Field(None, description="Dataset name")
    description: Optional[str] = Field(None, description="Dataset description")
    status: Optional[DatasetStatusType] = Field(None, description="Dataset status")
    records: Optional[List[DatasetRecord]] = Field(None, description="Updated records")
    record_count: Optional[int] = Field(None, description="Number of records")


class Dataset(BaseModel):
    """Complete dataset model"""
    id: str = Field(description="Unique dataset ID")
    name: str = Field(description="Dataset name")
    description: Optional[str] = Field(None, description="Dataset description")
    source: DatasetSourceType = Field(description="Source type")
    status: DatasetStatusType = Field(default=DatasetStatusType.ACTIVE)
    record_count: int = Field(description="Number of records in dataset")
    has_ground_truth: bool = Field(False, description="Whether records have labeled categories")
    created: datetime = Field(alias="created_at", description="Creation timestamp")
    updated: datetime = Field(alias="updated_at", description="Last updated timestamp")
    records: Optional[List[DatasetRecord]] = Field(None, description="Dataset records (optional, only on detail fetch)")

    class Config:
        populate_by_name = True  # Allow both alias and field name
        json_schema_extra = {
            "example": {
                "id": "ds-001",
                "name": "AP Emails Q1 2024",
                "source": "csv",
                "status": "active",
                "record_count": 150,
                "has_ground_truth": True,
                "created": "2024-01-15T10:00:00Z",
                "updated": "2024-02-13T12:00:00Z"
            }
        }


class DatasetListResponse(BaseModel):
    """Response for dataset list endpoint"""
    datasets: List[Dataset] = Field(description="List of datasets")
    total_count: int = Field(description="Total number of datasets")
    active_count: int = Field(description="Number of active datasets")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SyntheticDatasetRequest(BaseModel):
    """Request to generate synthetic dataset"""
    example_count: int = Field(description="Number of examples to generate per class (5, 10, or 100)")
    categories: Optional[List[str]] = Field(
        default=None,
        description="Categories to generate examples for"
    )
    description: Optional[str] = Field(None, description="Optional description for the synthetic dataset")

    def validate_example_count(self):
        """Validate example count is within allowed values"""
        if self.example_count not in [5, 10, 100]:
            raise ValueError("example_count must be 5, 10, or 100")
        return self.example_count

    class Config:
        json_schema_extra = {
            "example": {
                "example_count": 10,
                "categories": ["payment_status_query", "invoice_processing"],
                "description": "Test dataset for Q1 validation"
            }
        }


class SyntheticDatasetResponse(BaseModel):
    """Response from synthetic dataset generation"""
    dataset_id: str = Field(description="ID of created synthetic dataset")
    example_count: int = Field(description="Number of generated examples")
    created_records: int = Field(description="Number of successfully created records")
    failed_records: int = Field(description="Number of failed records")
    generation_time_seconds: float = Field(description="Time taken to generate")
    message: str = Field(description="Status message")


class CategoryMetric(BaseModel):
    """Metrics for a single category"""
    category: str = Field(description="Category name")
    count: int = Field(description="Number of records in category")
    percentage: float = Field(description="Percentage of total")
    accuracy: Optional[float] = Field(None, description="Accuracy for this category (if ground truth available)")
    precision: Optional[float] = Field(None, description="Precision for this category")
    recall: Optional[float] = Field(None, description="Recall for this category")


class RuleMetric(BaseModel):
    """Metrics for a single rule"""
    rule_name: str = Field(description="Name of the rule")
    fire_count: int = Field(description="Number of times rule fired")
    match_percentage: float = Field(description="Percentage of records matched by rule")
    true_positive: Optional[int] = Field(None, description="True positives (if ground truth available)")
    false_positive: Optional[int] = Field(None, description="False positives")


class EvaluationMetrics(BaseModel):
    """Complete evaluation metrics for a dataset"""
    dataset_id: str = Field(description="Dataset ID")
    dataset_name: str = Field(description="Dataset name")
    total_records: int = Field(description="Total records evaluated")
    matched_count: int = Field(description="Records with rule matches")
    no_match_count: int = Field(description="Records with no matches")
    match_percentage: float = Field(description="Percentage of matched records")
    
    # Accuracy metrics (if ground truth available)
    accuracy: Optional[float] = Field(None, description="Overall accuracy (if ground truth available)")
    precision: Optional[float] = Field(None, description="Overall precision")
    recall: Optional[float] = Field(None, description="Overall recall")
    false_positive_rate: Optional[float] = Field(None, description="False positive rate")
    false_negative_rate: Optional[float] = Field(None, description="False negative rate")
    
    # Breakdowns
    category_breakdown: List[CategoryMetric] = Field(description="Metrics by category")
    rules_used: List[RuleMetric] = Field(description="Metrics by rule")
    
    # Metadata
    evaluation_timestamp: datetime = Field(default_factory=datetime.utcnow)
    evaluation_duration_seconds: float = Field(description="Time taken to evaluate")

    class Config:
        json_schema_extra = {
            "example": {
                "dataset_id": "ds-001",
                "dataset_name": "AP Emails Q1 2024",
                "total_records": 100,
                "matched_count": 75,
                "no_match_count": 25,
                "match_percentage": 75.0,
                "accuracy": 0.856,
                "precision": 0.92,
                "recall": 0.78,
                "false_positive_rate": 0.08,
                "false_negative_rate": 0.22,
                "category_breakdown": [
                    {
                        "category": "payment_status_query",
                        "count": 30,
                        "percentage": 30.0,
                        "accuracy": 0.87
                    }
                ],
                "rules_used": [
                    {
                        "rule_name": "vcc_overcharge",
                        "fire_count": 45,
                        "match_percentage": 45.0,
                        "true_positive": 42
                    }
                ],
                "evaluation_duration_seconds": 2.5
            }
        }


class CSVImportRequest(BaseModel):
    """Request to import CSV data"""
    name: str = Field(description="Name for the imported dataset")
    description: Optional[str] = Field(None, description="Dataset description")
    # CSV data will be sent as multipart/form-data, handled separately in endpoint


class DatasetEvaluationRequest(BaseModel):
    """Request to evaluate a dataset against rules"""
    dataset_id: str = Field(description="Dataset ID to evaluate")
    re_evaluate: bool = Field(False, description="Force re-evaluation (ignore cache)")
