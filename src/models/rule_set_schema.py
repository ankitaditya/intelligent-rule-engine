"""
Rule Set Schema

Pydantic models for rule set management.
Rule sets are collections of criteria classes published for evaluation.

Schema:
{
    "id": "UUID",
    "name": "VCC & Payment Checks",
    "class_names": ["disputes_chargebacks.vcc_overcharge", ...],
    "created_by": "user@example.com",
    "created_at": "2026-02-13T11:22:36Z",
    "description": "Optional description"
}

Author: Ankit Aditya
Date:   2026-02-13
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class RuleSetCreate(BaseModel):
    """Request body for creating a rule set"""
    name: str = Field(..., min_length=1, max_length=255, description="Name of the rule set")
    class_names: List[str] = Field(..., min_items=1, description="List of class names to include")
    description: Optional[str] = Field(None, max_length=1000, description="Optional description")

    class Config:
        example = {
            "name": "VCC & Payment Checks",
            "class_names": [
                "disputes_chargebacks.vcc_overcharge",
                "invoice_payment_processing.payment_status_query"
            ],
            "description": "Rules for checking VCC overcharges and payment status queries"
        }


class RuleSetResponse(BaseModel):
    """Response body for rule set operations"""
    rule_id: str = Field(..., description="Unique identifier for the rule set")
    name: str = Field(..., description="Name of the rule set")
    class_names: List[str] = Field(..., description="List of class names in the rule set")
    created_by: str = Field(..., description="Email of user who created the rule set")
    created_at: str = Field(..., description="ISO 8601 timestamp when created")
    description: Optional[str] = Field(None, description="Optional description")
    class_count: int = Field(..., description="Number of classes in the rule set")

    class Config:
        example = {
            "rule_id": "550e8400-e29b-41d4-a716-446655440000",
            "name": "VCC & Payment Checks",
            "class_names": [
                "disputes_chargebacks.vcc_overcharge",
                "invoice_payment_processing.payment_status_query"
            ],
            "created_by": "user@example.com",
            "created_at": "2026-02-13T11:22:36Z",
            "description": "Rules for checking VCC overcharges and payment status queries",
            "class_count": 2
        }


class RuleSetEvaluationRequest(BaseModel):
    """Request body for evaluating with a rule set"""
    text: Optional[str] = Field(None, description="Text to evaluate (if not using JSON conversion)")
    # Additional fields treated as JSON to convert to text

    class Config:
        example = {
            "text": "We have a VCC overcharge on this invoice"
        }


class ClassEvaluationResult(BaseModel):
    """Result for a single class evaluation"""
    class_name: str = Field(..., description="Name of the class")
    matched: bool = Field(..., description="Whether the text matched this class")
    rule_results: Optional[dict] = Field(default=None, description="Detailed rule evaluation results")
    investigation: Optional[dict] = Field(default=None, description="Investigation details if available")


class RuleSetEvaluationResponse(BaseModel):
    """Response body for rule set evaluation"""
    rule_set_id: str = Field(..., description="ID of the rule set that was used")
    text_preview: str = Field(..., description="Preview of the evaluated text")
    text_converted: bool = Field(default=False, description="Whether text was converted from JSON")
    results: List[ClassEvaluationResult] = Field(..., description="Evaluation results for each class")
    evaluated_at: str = Field(..., description="ISO 8601 timestamp when evaluated")
    matched_count: int = Field(..., description="Number of classes that matched")
    total_count: int = Field(..., description="Total number of classes evaluated")

    class Config:
        example = {
            "rule_set_id": "550e8400-e29b-41d4-a716-446655440000",
            "text_preview": "We have a VCC overcharge on this invoice",
            "text_converted": False,
            "results": [
                {
                    "class_name": "disputes_chargebacks.vcc_overcharge",
                    "matched": True,
                    "rule_results": {"op": "OR", "result": True}
                },
                {
                    "class_name": "invoice_payment_processing.payment_status_query",
                    "matched": False,
                    "rule_results": {"op": "OR", "result": False}
                }
            ],
            "evaluated_at": "2026-02-13T11:23:00Z",
            "matched_count": 1,
            "total_count": 2
        }


class RuleSetListResponse(BaseModel):
    """Response body for listing rule sets"""
    rule_sets: List[RuleSetResponse] = Field(..., description="List of rule sets")
    total: int = Field(..., description="Total number of rule sets")


class RuleSetDatabase(BaseModel):
    """Database representation of a rule set"""
    id: str = Field(..., description="UUID for the rule set")
    partition_key: str = Field(default="rule_set", description="CosmosDB partition key")
    name: str = Field(..., description="Name of the rule set")
    class_names: List[str] = Field(..., description="List of class names")
    created_by: str = Field(..., description="User who created the rule set")
    created_at: datetime = Field(..., description="Creation timestamp")
    description: Optional[str] = Field(None, description="Optional description")
    is_active: bool = Field(default=True, description="Whether the rule set is active")
    ts: Optional[int] = Field(None, alias="_ts", description="CosmosDB timestamp")

    class Config:
        populate_by_name = True  # Allow both 'ts' and '_ts' for compatibility
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }
