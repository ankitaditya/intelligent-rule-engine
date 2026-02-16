"""
Metrics Calculator

Calculates accuracy, efficiency, and performance metrics for datasets.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
from typing import Dict, Any, List, Tuple, Optional
from collections import Counter, defaultdict

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """Calculates evaluation metrics for datasets"""

    @staticmethod
    def calculate_metrics(
        dataset_records: List[Dict[str, Any]],
        evaluation_results: List[Dict[str, Any]],
        evaluation_duration_seconds: float
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive metrics from evaluation results.
        
        Args:
            dataset_records: Original dataset records
            evaluation_results: Results from rule evaluation engine
            evaluation_duration_seconds: Time taken to evaluate
        
        Returns:
            Complete metrics dictionary
        """
        if not dataset_records:
            raise ValueError("No dataset records provided")
        
        if not evaluation_results:
            raise ValueError("No evaluation results provided")
        
        if len(dataset_records) != len(evaluation_results):
            raise ValueError("Record and result counts mismatch")
        
        # Basic counts
        total_records = len(dataset_records)
        matched_records = sum(1 for r in evaluation_results if r.get("matched", False))
        no_match_records = total_records - matched_records
        match_percentage = (matched_records / total_records * 100) if total_records > 0 else 0
        
        # Check for ground truth
        has_ground_truth = any(r.get("category") for r in dataset_records)
        
        # Calculate accuracy metrics if ground truth available
        accuracy_metrics = {}
        if has_ground_truth:
            accuracy_metrics = MetricsCalculator._calculate_accuracy_metrics(
                dataset_records, evaluation_results
            )
        
        # Category breakdown
        category_breakdown = MetricsCalculator._calculate_category_metrics(
            dataset_records, evaluation_results, has_ground_truth
        )
        
        # Rule metrics
        rules_used = MetricsCalculator._calculate_rule_metrics(evaluation_results)
        
        return {
            "total_records": total_records,
            "matched_count": matched_records,
            "no_match_count": no_match_records,
            "match_percentage": round(match_percentage, 2),
            "accuracy": round(accuracy_metrics.get("accuracy", 0), 4) if accuracy_metrics else None,
            "precision": round(accuracy_metrics.get("precision", 0), 4) if accuracy_metrics else None,
            "recall": round(accuracy_metrics.get("recall", 0), 4) if accuracy_metrics else None,
            "false_positive_rate": round(accuracy_metrics.get("fp_rate", 0), 4) if accuracy_metrics else None,
            "false_negative_rate": round(accuracy_metrics.get("fn_rate", 0), 4) if accuracy_metrics else None,
            "category_breakdown": category_breakdown,
            "rules_used": rules_used,
            "evaluation_duration_seconds": round(evaluation_duration_seconds, 2)
        }

    @staticmethod
    def _matches_root_category(ground_truth: str, predicted: str) -> bool:
        """
        Check if predicted category matches ground truth at root level.
        e.g. predicted='ati_ressup.criteria_1' matches ground_truth='ati_ressup'
        Also handles exact matches and reverse (ground truth more specific).
        """
        if not ground_truth or not predicted:
            return False
        gt = ground_truth.strip().lower()
        pred = predicted.strip().lower()
        if gt == pred:
            return True
        # predicted is a subclass of ground truth (e.g. 'ati_ressup.criteria_1' starts with 'ati_ressup.')
        if pred.startswith(gt + "."):
            return True
        # ground truth is a subclass of predicted
        if gt.startswith(pred + "."):
            return True
        return False

    @staticmethod
    def _calculate_accuracy_metrics(
        dataset_records: List[Dict[str, Any]],
        evaluation_results: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Calculate accuracy, precision, recall, and error rates.
        Uses root-level category matching: 'ati_ressup.criteria_1' matches 'ati_ressup'.
        """
        correct = 0
        true_positives = 0
        false_positives = 0
        false_negatives = 0
        
        for record, result in zip(dataset_records, evaluation_results):
            ground_truth = record.get("category")
            predicted = result.get("matched_category") or result.get("category")
            
            if not ground_truth:
                continue
            
            if MetricsCalculator._matches_root_category(ground_truth, predicted):
                correct += 1
                true_positives += 1
            else:
                if result.get("matched", False):
                    false_positives += 1
                else:
                    false_negatives += 1
        
        total = len(dataset_records)
        
        accuracy = (correct / total) if total > 0 else 0
        precision = (true_positives / (true_positives + false_positives)) if (true_positives + false_positives) > 0 else 0
        recall = (true_positives / (true_positives + false_negatives)) if (true_positives + false_negatives) > 0 else 0
        fp_rate = (false_positives / total) if total > 0 else 0
        fn_rate = (false_negatives / total) if total > 0 else 0
        
        return {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "fp_rate": fp_rate,
            "fn_rate": fn_rate
        }

    @staticmethod
    def _calculate_category_metrics(
        dataset_records: List[Dict[str, Any]],
        evaluation_results: List[Dict[str, Any]],
        has_ground_truth: bool
    ) -> List[Dict[str, Any]]:
        """Calculate metrics grouped by category"""
        category_stats = defaultdict(lambda: {
            "count": 0,
            "matched": 0,
            "correct": 0,
            "tp": 0,
            "fp": 0,
            "fn": 0
        })
        
        for record, result in zip(dataset_records, evaluation_results):
            category = record.get("category", "unknown")
            category_stats[category]["count"] += 1
            
            if result.get("matched", False):
                category_stats[category]["matched"] += 1
            
            if has_ground_truth:
                predicted = result.get("matched_category") or result.get("category")
                if MetricsCalculator._matches_root_category(category, predicted):
                    category_stats[category]["correct"] += 1
                    category_stats[category]["tp"] += 1
                else:
                    if result.get("matched", False):
                        category_stats[category]["fp"] += 1
                    else:
                        category_stats[category]["fn"] += 1
        
        # Build metrics list
        breakdown = []
        total_records = len(dataset_records)
        
        for category, stats in sorted(category_stats.items()):
            count = stats["count"]
            percentage = (count / total_records * 100) if total_records > 0 else 0
            
            category_accuracy = None
            if has_ground_truth and count > 0:
                category_accuracy = (stats["correct"] / count)
            
            breakdown.append({
                "category": category,
                "count": count,
                "percentage": round(percentage, 2),
                "accuracy": round(category_accuracy, 4) if category_accuracy is not None else None,
                "precision": MetricsCalculator._calculate_precision(stats),
                "recall": MetricsCalculator._calculate_recall(stats)
            })
        
        return breakdown

    @staticmethod
    def _calculate_rule_metrics(evaluation_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate metrics for each rule used"""
        rule_stats = defaultdict(lambda: {
            "fire_count": 0,
            "tp": 0,
            "fp": 0
        })
        
        total_records = len(evaluation_results)
        
        for result in evaluation_results:
            rules_fired = result.get("rules_fired", [])
            
            for rule in rules_fired:
                rule_name = rule if isinstance(rule, str) else rule.get("name", "unknown")
                rule_stats[rule_name]["fire_count"] += 1
        
        # Build metrics list
        rules_used = []
        for rule_name, stats in sorted(rule_stats.items(), key=lambda x: x[1]["fire_count"], reverse=True):
            fire_count = stats["fire_count"]
            match_percentage = (fire_count / total_records * 100) if total_records > 0 else 0
            
            rules_used.append({
                "rule_name": rule_name,
                "fire_count": fire_count,
                "match_percentage": round(match_percentage, 2),
                "true_positive": stats.get("tp"),
                "false_positive": stats.get("fp")
            })
        
        return rules_used

    @staticmethod
    def _calculate_precision(stats: Dict[str, int]) -> Optional[float]:
        """Calculate precision from stats dict"""
        tp = stats.get("tp", 0)
        fp = stats.get("fp", 0)
        total = tp + fp
        
        if total == 0:
            return None
        
        return round(tp / total, 4)

    @staticmethod
    def _calculate_recall(stats: Dict[str, int]) -> Optional[float]:
        """Calculate recall from stats dict"""
        tp = stats.get("tp", 0)
        fn = stats.get("fn", 0)
        total = tp + fn
        
        if total == 0:
            return None
        
        return round(tp / total, 4)
