"""
Investigation Mode

Provides detailed analysis of rule evaluation including execution trace,
confidence scores, and GenAI reasoning.

Enables debugging and understanding of why a particular classification
was made or not made.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from src.rule_engine.confidence import ConfidenceScorer


logger = logging.getLogger(__name__)


class ExecutionTrace:
    """Tracks the execution path of rule evaluation."""

    def __init__(self):
        """Initialize execution trace."""
        self.steps: List[Dict[str, Any]] = []
        self.start_time = datetime.now(timezone.utc)

    def record_step(
        self,
        rule_id: str,
        rule_type: str,
        decision: str,
        confidence: float,
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Record a step in rule evaluation.

        Args:
            rule_id: Identifier for the rule
            rule_type: Type of rule (keyword, regex, AND, OR, etc.)
            decision: "match" or "no_match"
            confidence: Confidence score
            details: Optional additional details
        """
        step = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "rule_id": rule_id,
            "rule_type": rule_type,
            "decision": decision,
            "confidence": ConfidenceScorer.normalize_score(confidence),
            "details": details or {},
        }
        self.steps.append(step)
        logger.debug(f"Trace step: {rule_id} ({rule_type}) -> {decision}")

    def get_duration_ms(self) -> float:
        """Get execution duration in milliseconds."""
        duration = datetime.now(timezone.utc) - self.start_time
        return duration.total_seconds() * 1000

    def to_dict(self) -> Dict[str, Any]:
        """Convert trace to dictionary."""
        return {
            "steps": self.steps,
            "duration_ms": self.get_duration_ms(),
            "step_count": len(self.steps),
        }


class InvestigationMode:
    """Generates detailed investigation output for rule evaluation."""

    @staticmethod
    def create_investigation_output(
        evaluation_result: Dict[str, Any],
        trace: Optional[ExecutionTrace] = None,
        reasoning: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create detailed investigation output.

        Args:
            evaluation_result: Result from Engine.evaluate_rules()
            trace: Optional execution trace
            reasoning: Optional GenAI reasoning

        Returns:
            Detailed investigation dictionary
        """
        investigation = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "matched_category": evaluation_result.get("matched_category"),
            "final_decision": evaluation_result.get("final_decision"),
            "overall_confidence": InvestigationMode._calculate_overall_confidence(
                evaluation_result
            ),
        }

        # Add rule results with confidence breakdown
        investigation["rule_results"] = (
            InvestigationMode._extract_rule_details(
                evaluation_result.get("rule_results", {})
            )
        )

        # Add execution trace if available
        if trace:
            investigation["execution_trace"] = trace.to_dict()

        # Add reasoning if available
        if reasoning:
            investigation["genai_reasoning"] = reasoning

        # Add confidence breakdown (trimmed — omit per-rule lists from by_rule_type, cap unmatched)
        breakdown = InvestigationMode._build_confidence_breakdown(
            evaluation_result.get("rule_results", {})
        )
        # Cap unmatched_rules to top 10 by confidence (desc)
        if len(breakdown.get("unmatched_rules", [])) > 10:
            breakdown["unmatched_rules"] = sorted(
                breakdown["unmatched_rules"],
                key=lambda r: r.get("confidence", 0),
                reverse=True,
            )[:10]
        # Remove verbose per-rule lists from by_rule_type
        for rule_type_info in breakdown.get("by_rule_type", {}).values():
            rule_type_info.pop("rules", None)
        investigation["confidence_breakdown"] = breakdown

        return investigation

    @staticmethod
    def _calculate_overall_confidence(
        evaluation_result: Dict[str, Any],
    ) -> float:
        """
        Calculate overall confidence from evaluation result.

        Args:
            evaluation_result: Result from Engine.evaluate_rules()

        Returns:
            Overall confidence score (0.0-1.0)
        """
        rule_results = evaluation_result.get("rule_results", {})

        confidences = []
        for category_rules in rule_results.values():
            for rule_result in category_rules.values():
                if "confidence_score" in rule_result:
                    confidences.append(rule_result["confidence_score"])

        if not confidences:
            # Fallback: if matched, return 1.0, else 0.0
            return 1.0 if evaluation_result.get("final_decision") == "match" else 0.0

        # Return average confidence
        avg = sum(confidences) / len(confidences)
        return ConfidenceScorer.normalize_score(avg)

    @staticmethod
    def _extract_rule_details(rule_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract detailed rule information.

        Args:
            rule_results: Rule results from Engine

        Returns:
            Structured rule details
        """
        details = {}

        for category_name, category_results in rule_results.items():
            category_detail = {
                "matched": False,
                "rules": {},
            }

            for rule_id, rule_result in category_results.items():
                rule_detail = {
                    "type": rule_result.get("type"),
                    "decision": rule_result.get("final_decision"),
                    "confidence": rule_result.get("confidence_score", 0.0),
                    "success": rule_result.get("success", False),
                }

                # Add details if available
                if "details" in rule_result:
                    rule_detail["details"] = rule_result["details"]

                category_detail["rules"][rule_id] = rule_detail

                # Mark category as matched if any rule matched
                if rule_result.get("final_decision") == "match":
                    category_detail["matched"] = True

            details[category_name] = category_detail

        return details

    @staticmethod
    def _build_confidence_breakdown(rule_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build confidence breakdown per rule/category.

        Args:
            rule_results: Rule results from Engine

        Returns:
            Confidence breakdown structure
        """
        breakdown = {
            "by_category": {},
            "by_rule_type": {},
            "matched_rules": [],
            "unmatched_rules": [],
        }

        # By category
        for category_name, category_results in rule_results.items():
            confidences = []

            for rule_id, rule_result in category_results.items():
                confidence = rule_result.get("confidence_score", 0.0)
                rule_type = rule_result.get("type", "unknown")
                decision = rule_result.get("final_decision")

                confidences.append(confidence)

                # Track by rule type
                if rule_type not in breakdown["by_rule_type"]:
                    breakdown["by_rule_type"][rule_type] = {
                        "count": 0,
                        "avg_confidence": 0.0,
                        "rules": [],
                    }

                breakdown["by_rule_type"][rule_type]["count"] += 1
                breakdown["by_rule_type"][rule_type]["rules"].append(
                    {
                        "rule_id": rule_id,
                        "confidence": confidence,
                        "decision": decision,
                    }
                )

                # Track matched/unmatched
                if decision == "match":
                    breakdown["matched_rules"].append(
                        {
                            "category": category_name,
                            "rule_id": rule_id,
                            "confidence": confidence,
                        }
                    )
                else:
                    breakdown["unmatched_rules"].append(
                        {
                            "category": category_name,
                            "rule_id": rule_id,
                            "confidence": confidence,
                        }
                    )

            if confidences:
                breakdown["by_category"][category_name] = {
                    "avg_confidence": sum(confidences) / len(confidences),
                    "min_confidence": min(confidences),
                    "max_confidence": max(confidences),
                    "rule_count": len(confidences),
                }

        # Calculate by_rule_type averages
        for rule_type in breakdown["by_rule_type"]:
            rules = breakdown["by_rule_type"][rule_type]["rules"]
            confidences = [r["confidence"] for r in rules]
            if confidences:
                breakdown["by_rule_type"][rule_type]["avg_confidence"] = (
                    sum(confidences) / len(confidences)
                )

        return breakdown

    @staticmethod
    def format_for_display(investigation: Dict[str, Any]) -> str:
        """
        Format investigation output for human-readable display.

        Args:
            investigation: Investigation dictionary

        Returns:
            Formatted string
        """
        lines = []

        lines.append("=" * 80)
        lines.append("INVESTIGATION MODE - DETAILED RULE EVALUATION")
        lines.append("=" * 80)

        lines.append(f"\nTimestamp: {investigation.get('timestamp')}")
        lines.append(f"Matched Category: {investigation.get('matched_category', 'None')}")
        lines.append(f"Final Decision: {investigation.get('final_decision')}")
        lines.append(f"Overall Confidence: {investigation.get('overall_confidence', 0.0):.3f}")

        # Execution trace
        if "execution_trace" in investigation:
            trace = investigation["execution_trace"]
            lines.append(f"\nExecution Trace ({trace.get('step_count')} steps):")
            lines.append(f"  Duration: {trace.get('duration_ms', 0):.2f}ms")
            for step in trace.get("steps", []):
                lines.append(
                    f"  - {step['rule_id']}: {step['decision']} "
                    f"(confidence: {step['confidence']:.3f})"
                )

        # Confidence breakdown
        if "confidence_breakdown" in investigation:
            breakdown = investigation["confidence_breakdown"]
            lines.append("\nMatched Rules:")
            if breakdown.get("matched_rules"):
                for rule in breakdown["matched_rules"]:
                    lines.append(
                        f"  ✓ {rule['rule_id']}: {rule['confidence']:.3f}"
                    )
            else:
                lines.append("  (none)")

            lines.append("\nUnmatched Rules:")
            if breakdown.get("unmatched_rules"):
                for rule in breakdown["unmatched_rules"][:5]:  # Limit to 5
                    lines.append(
                        f"  ✗ {rule['rule_id']}: {rule['confidence']:.3f}"
                    )
                if len(breakdown.get("unmatched_rules", [])) > 5:
                    lines.append(
                        f"  ... and {len(breakdown['unmatched_rules']) - 5} more"
                    )
            else:
                lines.append("  (none)")

        # GenAI reasoning
        if "genai_reasoning" in investigation:
            lines.append(f"\nGenAI Reasoning:")
            lines.append(f"  {investigation['genai_reasoning']}")

        lines.append("\n" + "=" * 80)

        return "\n".join(lines)
