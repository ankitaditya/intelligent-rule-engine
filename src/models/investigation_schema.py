"""
Investigation Schema Module

Pydantic models for detailed investigation output from rule evaluation.
Used for FastAPI validation and structured investigation responses.

Author: Ankit Aditya
Date:   2024-11-20
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class ExecutionStep(BaseModel):
    """Single step in rule evaluation execution trace."""
    
    step_number: int = Field(..., description="Sequence number of this step")
    timestamp: datetime = Field(..., description="When this step executed")
    rule_id: str = Field(..., description="ID of the rule being evaluated")
    rule_type: str = Field(..., description="Type of rule (AND, OR, keyword, regex, genai, semantic, similarity)")
    decision: str = Field(..., description="Evaluation decision (match, no_match)")
    confidence: float = Field(
        ..., 
        ge=0.0, 
        le=1.0,
        description="Confidence score for this step (0.0-1.0)"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional details (pattern, response, etc.)"
    )


class ConfidenceBreakdown(BaseModel):
    """Breakdown of confidence scoring by rule type."""
    
    rule_type: str = Field(..., description="Type of rule (keyword, regex, genai, semantic, similarity, AND, OR)")
    matched_count: int = Field(default=0, description="Number of rules of this type that matched")
    average_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average confidence for rules of this type"
    )
    examples: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Example rules with their confidence scores"
    )


class RuleResultSummary(BaseModel):
    """Summary of a single rule evaluation."""
    
    rule_id: str = Field(..., description="Rule identifier")
    rule_type: str = Field(..., description="Type of rule")
    decision: str = Field(..., description="Final decision (match, no_match)")
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score for this rule"
    )
    matched: bool = Field(..., description="Whether rule matched")


class InvestigationOutput(BaseModel):
    """Complete investigation output with detailed analysis."""
    
    # Basic information
    evaluated_at: datetime = Field(..., description="Timestamp of evaluation")
    total_rules_evaluated: int = Field(..., description="Total number of rules evaluated")
    total_rules_matched: int = Field(..., description="Number of rules that matched")
    
    # Execution trace
    execution_trace: List[ExecutionStep] = Field(
        ...,
        description="Complete execution trace of rule evaluation"
    )
    
    # Confidence analysis
    average_confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Average confidence across all rules"
    )
    confidence_breakdown: List[ConfidenceBreakdown] = Field(
        default_factory=list,
        description="Confidence breakdown by rule type"
    )
    
    # Rule summaries
    matched_rules: List[RuleResultSummary] = Field(
        default_factory=list,
        description="Summary of all matched rules"
    )
    unmatched_rules: List[RuleResultSummary] = Field(
        default_factory=list,
        description="Summary of all unmatched rules"
    )
    
    # Overall result
    final_decision: str = Field(..., description="Overall evaluation decision")
    matched_category: Optional[str] = Field(
        default=None,
        description="Classification category that matched (if any)"
    )
    
    # Optional reasoning
    reasoning: Optional[str] = Field(
        default=None,
        description="Human-readable explanation of the evaluation"
    )


class InvestigationRequest(BaseModel):
    """Request payload for investigation mode evaluation."""
    
    text: str = Field(..., description="Input text to evaluate")
    class_name: Optional[str] = Field(
        default=None,
        description="Classification class name for CriteriaStore lookup"
    )
    version_id: Optional[str] = Field(
        default=None,
        description="Specific criteria version to use"
    )
    investigation: bool = Field(
        default=True,
        description="Enable detailed investigation output"
    )


class EvaluationResult(BaseModel):
    """Standard evaluation result (with optional investigation)."""
    
    matched_category: Optional[str] = Field(..., description="Matched classification category")
    final_decision: str = Field(..., description="Final decision (match, no_match)")
    rule_results: Dict[str, Any] = Field(..., description="Raw rule results")
    investigation: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Detailed investigation output (if requested)"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if evaluation failed"
    )
    used_version: Optional[str] = Field(
        default=None,
        description="Version ID of criteria used for evaluation"
    )
