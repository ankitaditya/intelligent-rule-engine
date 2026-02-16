"""
Confidence Scoring Module

Calculates and aggregates confidence scores for rule evaluation.
Supports different rule types with normalized 0.0-1.0 scoring.

Scoring strategy:
- Leaf nodes (keyword, regex, genai, semantic): Direct 0.0-1.0 scores
- AND operator: Average of child scores
- OR operator: Maximum of child scores

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, List, Any, Optional, Union


logger = logging.getLogger(__name__)


class ConfidenceScorer:
    """Handles confidence score calculation and aggregation."""

    @staticmethod
    def normalize_score(value: Union[int, float, bool]) -> float:
        """
        Normalize any value to 0.0-1.0 range.

        Args:
            value: Value to normalize (bool, int, float)

        Returns:
            Normalized confidence score (0.0-1.0)
        """
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        elif isinstance(value, (int, float)):
            # Clamp to 0.0-1.0
            return max(0.0, min(1.0, float(value)))
        else:
            return 0.0

    @staticmethod
    def score_keyword_match(matched: bool) -> float:
        """
        Score a keyword match result.

        Args:
            matched: Whether keyword was found

        Returns:
            Confidence: 1.0 if matched, 0.0 otherwise
        """
        return 1.0 if matched else 0.0

    @staticmethod
    def score_regex_match(matched: bool) -> float:
        """
        Score a regex match result.

        Args:
            matched: Whether pattern matched

        Returns:
            Confidence: 1.0 if matched, 0.0 otherwise
        """
        return 1.0 if matched else 0.0

    @staticmethod
    def score_genai_response(response_text: str) -> float:
        """
        Extract confidence score from GenAI response.

        Looks for common patterns:
        - "confidence: 0.85"
        - "score: 0.85"
        - "probability: 0.85"
        - Or returns 1.0 for "yes/true", 0.0 for "no/false"

        Args:
            response_text: GenAI model response

        Returns:
            Extracted confidence (0.0-1.0)
        """
        if not response_text:
            return 0.0

        response_lower = response_text.lower().strip()

        # Try to extract numeric score
        import re

        patterns = [
            r"confidence[:\s]+([0-9.]+)",
            r"score[:\s]+([0-9.]+)",
            r"probability[:\s]+([0-9.]+)",
            r"confidence\s*=\s*([0-9.]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, response_lower)
            if match:
                try:
                    score = float(match.group(1))
                    return ConfidenceScorer.normalize_score(score)
                except (ValueError, IndexError):
                    pass

        # Fallback to yes/no detection
        if any(word in response_lower for word in ["yes", "true", "match", "positive"]):
            return 1.0
        elif any(word in response_lower for word in ["no", "false", "no match", "negative"]):
            return 0.0
        else:
            # Unable to determine, return 0.5 (neutral)
            return 0.5

    @staticmethod
    def score_semantic_response(response_dict: Dict[str, Any]) -> float:
        """
        Extract confidence score from Semantic Kernel response.

        Args:
            response_dict: Response dictionary from SK API

        Returns:
            Confidence score (0.0-1.0)
        """
        if not response_dict:
            return 0.0

        # Look for confidence/score in response
        for key in ["confidence", "score", "confidence_score", "probability"]:
            if key in response_dict:
                return ConfidenceScorer.normalize_score(response_dict[key])

        # Check final_decision
        if "final_decision" in response_dict:
            decision = str(response_dict["final_decision"]).lower()
            if decision == "match":
                return 1.0
            elif decision == "no_match":
                return 0.0

        return 0.5

    @staticmethod
    def aggregate_and(
        left_score: float, right_score: float,
        left_weight: float = 1.0, right_weight: float = 1.0
    ) -> float:
        """
        Aggregate scores for AND operator using weighted average.

        Args:
            left_score: Left child confidence
            right_score: Right child confidence
            left_weight: Weight for left child (default 1.0)
            right_weight: Weight for right child (default 1.0)

        Returns:
            Aggregated confidence
        """
        left = ConfidenceScorer.normalize_score(left_score)
        right = ConfidenceScorer.normalize_score(right_score)

        total_weight = left_weight + right_weight
        if total_weight == 0:
            return 0.0
        aggregate = (left * left_weight + right * right_weight) / total_weight
        logger.debug(f"AND aggregation: ({left}*{left_weight} + {right}*{right_weight}) / {total_weight} = {aggregate}")
        return aggregate

    @staticmethod
    def aggregate_or(
        left_score: float, right_score: float,
        left_weight: float = 1.0, right_weight: float = 1.0
    ) -> float:
        """
        Aggregate scores for OR operator using weighted max.

        Args:
            left_score: Left child confidence
            right_score: Right child confidence
            left_weight: Weight for left child (default 1.0)
            right_weight: Weight for right child (default 1.0)

        Returns:
            Aggregated confidence
        """
        left = ConfidenceScorer.normalize_score(left_score) * left_weight
        right = ConfidenceScorer.normalize_score(right_score) * right_weight

        aggregate = max(left, right)
        # Clamp to 1.0
        aggregate = min(1.0, aggregate)
        logger.debug(f"OR aggregation: max({left}, {right}) = {aggregate}")
        return aggregate

    @staticmethod
    def aggregate_not(score: float) -> float:
        """
        Aggregate score for NOT operator.

        Strategy: Invert (1.0 - score)

        Args:
            score: Child confidence

        Returns:
            Aggregated confidence
        """
        normalized = ConfidenceScorer.normalize_score(score)
        inverted = 1.0 - normalized
        logger.debug(f"NOT aggregation: 1.0 - {normalized} = {inverted}")
        return inverted

    @staticmethod
    def aggregate_multiple_or(scores: List[float]) -> float:
        """
        Aggregate multiple scores with OR logic.

        Args:
            scores: List of confidence scores

        Returns:
            Aggregated confidence
        """
        if not scores:
            return 0.0

        normalized = [ConfidenceScorer.normalize_score(s) for s in scores]
        aggregate = max(normalized)
        logger.debug(f"Multiple OR aggregation: max({normalized}) = {aggregate}")
        return aggregate

    @staticmethod
    def aggregate_multiple_and(scores: List[float]) -> float:
        """
        Aggregate multiple scores with AND logic.

        Args:
            scores: List of confidence scores

        Returns:
            Aggregated confidence
        """
        if not scores:
            return 0.0

        normalized = [ConfidenceScorer.normalize_score(s) for s in scores]
        aggregate = sum(normalized) / len(normalized)
        logger.debug(f"Multiple AND aggregation: avg({normalized}) = {aggregate}")
        return aggregate

    @staticmethod
    def format_score(score: float, precision: int = 3) -> str:
        """
        Format confidence score for display.

        Args:
            score: Confidence score
            precision: Decimal precision

        Returns:
            Formatted score string
        """
        normalized = ConfidenceScorer.normalize_score(score)
        return f"{normalized:.{precision}f}"

    @staticmethod
    def gelu(x: float) -> float:
        """
        GeLU (Gaussian Error Linear Unit) activation.
        GeLU(x) = x * Φ(x) where Φ is the standard normal CDF.

        Used for final class disambiguation when multiple classes match.

        Args:
            x: Input value (typically a weighted confidence score)

        Returns:
            GeLU-activated value
        """
        import math
        return 0.5 * x * (1.0 + math.erf(x / math.sqrt(2.0)))

    @staticmethod
    def disambiguate_classes(class_scores: Dict[str, float]) -> Optional[str]:
        """
        Apply GeLU activation to disambiguate when multiple classes match.
        Returns the class with the highest GeLU-activated score.

        Args:
            class_scores: Dict of {class_name: raw_confidence_score}

        Returns:
            Best matching class name, or None if no matches
        """
        if not class_scores:
            return None

        # Apply GeLU to each class score
        activated = {}
        for cls, score in class_scores.items():
            activated[cls] = ConfidenceScorer.gelu(score)

        # Pick highest
        best_class = max(activated, key=activated.get)
        best_score = activated[best_class]

        logger.debug(f"GeLU disambiguation: {activated} -> winner: {best_class} ({best_score:.4f})")

        # Only return if score > threshold (GeLU(0.5) ≈ 0.346)
        if best_score > 0.1:
            return best_class
        return None


class ConfidenceResult:
    """Encapsulates a rule evaluation result with confidence."""

    def __init__(
        self,
        final_decision: str,
        confidence_score: float,
        rule_type: str,
        details: Optional[Dict[str, Any]] = None,
        children_results: Optional[List["ConfidenceResult"]] = None,
    ):
        """
        Initialize confidence result.

        Args:
            final_decision: "match" or "no_match"
            confidence_score: 0.0-1.0 confidence
            rule_type: Type of rule (keyword, regex, AND, OR, etc.)
            details: Optional additional details
            children_results: Optional child results (for operators)
        """
        self.final_decision = final_decision
        self.confidence_score = ConfidenceScorer.normalize_score(confidence_score)
        self.rule_type = rule_type
        self.details = details or {}
        self.children_results = children_results or []

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "final_decision": self.final_decision,
            "confidence_score": self.confidence_score,
            "rule_type": self.rule_type,
            "details": self.details,
            "children_results": [
                child.to_dict() for child in self.children_results
            ],
        }

    def __repr__(self) -> str:
        return (
            f"ConfidenceResult("
            f"decision={self.final_decision}, "
            f"confidence={self.confidence_score:.3f}, "
            f"type={self.rule_type}"
            f")"
        )
