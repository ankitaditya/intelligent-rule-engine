"""
Batch Evaluation Results Formatter

Processes raw engine output and formats it for batch API responses.
Provides:
- All class evaluation results (not just first match)
- Summary statistics (matched count, not-matched count, confidence scores)
- Expandable detail view support

Author: Ankit Aditya
Date: 2026-02-11
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class ClassEvaluationResult:
    """Single class evaluation result"""
    
    def __init__(self, class_name: str, rule_results: Dict[str, Any]):
        self.class_name = class_name
        self.matched = self._determine_match(rule_results)
        self.confidence = self._calculate_confidence(rule_results)
        self.rule_results = rule_results
    
    def _determine_match(self, rule_results: Dict[str, Any]) -> bool:
        """Check if any rule in this class matched"""
        for rule_id, result in rule_results.items():
            if result.get("final_decision") == "match":
                return True
        return False
    
    def _calculate_confidence(self, rule_results: Dict[str, Any]) -> float:
        """Calculate average confidence across all rules in this class"""
        confidences = []
        for rule_id, result in rule_results.items():
            conf = result.get("confidence_score", 0.0)
            if isinstance(conf, (int, float)):
                confidences.append(conf)
        
        if not confidences:
            return 0.0
        
        return sum(confidences) / len(confidences)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to API response format"""
        return {
            "class_name": self.class_name,
            "matched": self.matched,
            "confidence": round(self.confidence, 3),
            "rule_results": self.rule_results
        }


class BatchEvaluationSummary:
    """Summary statistics for batch evaluation"""
    
    def __init__(self, class_results: List[ClassEvaluationResult]):
        self.class_results = class_results
        self.total_classes = len(class_results)
        self.matched_count = sum(1 for r in class_results if r.matched)
        self.not_matched_count = self.total_classes - self.matched_count
        
        # Find top matches by confidence
        sorted_results = sorted(
            class_results, 
            key=lambda r: r.confidence, 
            reverse=True
        )
        self.top_matches = [
            {
                "class_name": r.class_name,
                "confidence": round(r.confidence, 3),
                "matched": r.matched
            }
            for r in sorted_results[:5]  # Top 5
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to API response format"""
        return {
            "total_classes_evaluated": self.total_classes,
            "matched_count": self.matched_count,
            "not_matched_count": self.not_matched_count,
            "match_rate": round(self.matched_count / self.total_classes, 2) if self.total_classes > 0 else 0,
            "top_matches": self.top_matches
        }


class BatchResultsFormatter:
    """Formats engine output into batch API response structure"""
    
    @staticmethod
    def format_evaluation_result(
        text: str,
        engine_output: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Format engine output for batch API.
        
        Args:
            text: Original input text
            engine_output: Output from engine.evaluate_rules()
        
        Returns:
            Formatted result with all classes, summary, and metadata
        """
        
        try:
            rule_results = engine_output.get("rule_results", {})
            
            # Evaluate each class
            class_results = []
            for class_name, class_rules in rule_results.items():
                class_eval = ClassEvaluationResult(class_name, class_rules)
                class_results.append(class_eval)
            
            # Calculate summary
            summary = BatchEvaluationSummary(class_results)
            
            # Find first matched category (original behavior)
            matched_category = engine_output.get("matched_category", None)
            
            # Format for API
            return {
                "text": text,
                "matched_category": matched_category,
                "final_decision": engine_output.get("final_decision", "no_match"),
                "classes_evaluated": [r.to_dict() for r in class_results],
                "evaluation_summary": summary.to_dict(),
                "rule_results": rule_results  # Keep raw results for advanced debugging
            }
        
        except Exception as e:
            logger.error(f"Error formatting batch result: {e}")
            return {
                "text": text,
                "matched_category": None,
                "final_decision": "error",
                "classes_evaluated": [],
                "evaluation_summary": {
                    "total_classes_evaluated": 0,
                    "matched_count": 0,
                    "not_matched_count": 0,
                    "match_rate": 0,
                    "top_matches": []
                },
                "rule_results": {},
                "error": str(e)
            }
