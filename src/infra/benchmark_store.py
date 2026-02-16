"""
Benchmark Store

Tracks and analyzes evaluation results for benchmarking and metrics.
Stores evaluation results with accuracy, performance, and confidence data.

Schema:
{
    "id": "uuid",
    "class_name": "disputes_chargebacks.vcc_overcharge",
    "version_id": 2,
    "input_hash": "sha256",
    "ground_truth": "expected_class",
    "predicted_class": "actual_class",
    "confidence_score": 0.87,
    "processing_time_ms": 145,
    "rule_matches": {"rule_id": 0.92, ...},
    "is_correct": true,
    "feedback": "manual_review|unmarked",
    "created_at": "2024-02-06T09:00:00Z"
}

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone, timedelta
import uuid
import hashlib

from src.infra.cosmos_client import CosmosDBClient


logger = logging.getLogger(__name__)

BENCHMARK_CONTAINER = "benchmark-results"


class BenchmarkStore:
    """
    Manages benchmark and evaluation results.
    Tracks accuracy, performance metrics, and user feedback.
    """

    def __init__(self, cosmos_client: CosmosDBClient):
        """
        Initialize benchmark store.

        Args:
            cosmos_client: CosmosDBClient instance
        """
        self.cosmos = cosmos_client
        self._setup_container()

    def _setup_container(self):
        """Setup benchmark container with proper schema."""
        self.cosmos.create_container_if_not_exists(
            container_name=BENCHMARK_CONTAINER,
            partition_key_path="/class_name",
            throughput=400,
        )
        logger.info("Benchmark container ready")

    def record_evaluation(
        self,
        class_name: str,
        version_id: int,
        input_text: str,
        predicted_class: str,
        confidence_score: float,
        processing_time_ms: float,
        rule_matches: Optional[Dict[str, float]] = None,
        ground_truth: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Record an evaluation result for benchmarking.

        Args:
            class_name: Evaluated class name
            version_id: Criteria version used
            input_text: Original input text
            predicted_class: Predicted classification
            confidence_score: Overall confidence (0.0-1.0)
            processing_time_ms: Time taken to evaluate in milliseconds
            rule_matches: Dict of rule_id -> confidence scores
            ground_truth: Optional ground truth classification for accuracy tracking

        Returns:
            Tuple of (success: bool, result_id: str)
        """
        try:
            result_id = str(uuid.uuid4())
            input_hash = hashlib.sha256(input_text.encode()).hexdigest()

            result = {
                "id": result_id,
                "class_name": class_name,
                "version_id": version_id,
                "input_hash": input_hash,
                "predicted_class": predicted_class,
                "confidence_score": confidence_score,
                "processing_time_ms": processing_time_ms,
                "rule_matches": rule_matches or {},
                "ground_truth": ground_truth,
                "is_correct": (
                    predicted_class == ground_truth if ground_truth else None
                ),
                "feedback": "unmarked",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }

            self.cosmos.insert_item(
                container_name=BENCHMARK_CONTAINER, item=result
            )

            logger.info(f"Recorded evaluation {result_id} for {class_name}")
            return True, result_id

        except Exception as e:
            logger.error(f"Failed to record evaluation: {e}")
            return False, str(e)

    def get_evaluation(self, result_id: str, class_name: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific evaluation result.

        Args:
            result_id: Result ID
            class_name: Class name (partition key)

        Returns:
            Result dict or None if not found
        """
        try:
            result = self.cosmos.read_item(
                container_name=BENCHMARK_CONTAINER,
                item_id=result_id,
                partition_key=class_name,
            )
            return result
        except Exception as e:
            logger.error(f"Failed to get evaluation: {e}")
            return None

    def update_feedback(
        self, result_id: str, class_name: str, feedback: str, ground_truth: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Update user feedback and ground truth for an evaluation.

        Args:
            result_id: Result ID
            class_name: Class name (partition key)
            feedback: Feedback type ('correct', 'incorrect', 'needs_review', etc.)
            ground_truth: Optional corrected ground truth

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            result = self.get_evaluation(result_id, class_name)
            if not result:
                return False, f"Result {result_id} not found"

            result["feedback"] = feedback
            if ground_truth:
                result["ground_truth"] = ground_truth
                result["is_correct"] = result.get("predicted_class") == ground_truth

            self.cosmos.update_item(
                container_name=BENCHMARK_CONTAINER,
                item=result,
                partition_key=class_name,
            )

            logger.info(f"Updated feedback for {result_id}")
            return True, "Feedback updated"

        except Exception as e:
            logger.error(f"Failed to update feedback: {e}")
            return False, str(e)

    def get_class_metrics(self, class_name: str, version_id: Optional[int] = None, days: int = 30) -> Dict[str, Any]:
        """
        Get aggregated metrics for a class.

        Args:
            class_name: Class name to get metrics for
            version_id: Optional specific version
            days: Look back days (default 30)

        Returns:
            Metrics dict with accuracy, precision, recall, etc.
        """
        try:
            cutoff_date = (
                datetime.now(timezone.utc) - timedelta(days=days)
            ).isoformat()

            query = "SELECT * FROM c WHERE c.class_name = @class_name AND c.created_at >= @cutoff_date"
            params = [
                {"name": "@class_name", "value": class_name},
                {"name": "@cutoff_date", "value": cutoff_date},
            ]

            if version_id is not None:
                query += " AND c.version_id = @version_id"
                params.append({"name": "@version_id", "value": version_id})

            results = self.cosmos.query_items(
                container_name=BENCHMARK_CONTAINER,
                query=query,
                parameters=params,
            )

            if not results:
                return {
                    "class_name": class_name,
                    "version_id": version_id,
                    "total_evaluations": 0,
                    "accuracy": 0.0,
                    "precision": 0.0,
                    "recall": 0.0,
                    "avg_confidence": 0.0,
                    "avg_processing_time_ms": 0.0,
                }

            # Calculate metrics
            total = len(results)
            correct = sum(1 for r in results if r.get("is_correct") is True)
            has_feedback = sum(1 for r in results if r.get("feedback") != "unmarked")
            avg_confidence = sum(r.get("confidence_score", 0) for r in results) / total
            avg_time = sum(r.get("processing_time_ms", 0) for r in results) / total

            accuracy = correct / total if total > 0 else 0.0

            return {
                "class_name": class_name,
                "version_id": version_id,
                "total_evaluations": total,
                "evaluations_with_feedback": has_feedback,
                "accuracy": round(accuracy, 3),
                "avg_confidence": round(avg_confidence, 3),
                "avg_processing_time_ms": round(avg_time, 2),
                "date_range_days": days,
            }

        except Exception as e:
            logger.error(f"Failed to get metrics: {e}")
            return {}

    def get_all_class_metrics(self, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get metrics for all classes.

        Args:
            days: Look back days

        Returns:
            List of metrics dicts per class
        """
        try:
            cutoff_date = (
                datetime.now(timezone.utc) - timedelta(days=days)
            ).isoformat()

            # Get all classes and their metrics
            query = f"""
            SELECT DISTINCT c.class_name, c.version_id FROM c 
            WHERE c.created_at >= @cutoff_date
            """
            params = [{"name": "@cutoff_date", "value": cutoff_date}]

            results = self.cosmos.query_items(
                container_name=BENCHMARK_CONTAINER,
                query=query,
                parameters=params,
            )

            metrics_list = []
            seen = set()

            for r in results:
                class_name = r.get("class_name")
                version_id = r.get("version_id")
                key = (class_name, version_id)

                if key not in seen:
                    seen.add(key)
                    metrics = self.get_class_metrics(class_name, version_id, days)
                    metrics_list.append(metrics)

            return metrics_list

        except Exception as e:
            logger.error(f"Failed to get all metrics: {e}")
            return []

    def export_results(
        self,
        class_name: Optional[str] = None,
        version_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        feedback_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Export evaluation results with optional filters.

        Args:
            class_name: Filter by class
            version_id: Filter by version
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)
            feedback_type: Filter by feedback type

        Returns:
            List of result records
        """
        try:
            query = "SELECT * FROM c WHERE 1=1"
            params = []

            if class_name:
                query += " AND c.class_name = @class_name"
                params.append({"name": "@class_name", "value": class_name})

            if version_id:
                query += " AND c.version_id = @version_id"
                params.append({"name": "@version_id", "value": version_id})

            if start_date:
                query += " AND c.created_at >= @start_date"
                params.append({"name": "@start_date", "value": start_date})

            if end_date:
                query += " AND c.created_at <= @end_date"
                params.append({"name": "@end_date", "value": end_date})

            if feedback_type:
                query += " AND c.feedback = @feedback_type"
                params.append({"name": "@feedback_type", "value": feedback_type})

            query += " ORDER BY c.created_at DESC"

            results = self.cosmos.query_items(
                container_name=BENCHMARK_CONTAINER,
                query=query,
                parameters=params if params else None,
            )

            logger.info(f"Exported {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            return []

    def get_rule_performance(self, class_name: str, days: int = 30) -> Dict[str, Any]:
        """
        Analyze which rules perform best for a class.

        Args:
            class_name: Class to analyze
            days: Look back period

        Returns:
            Dict with rule performance metrics
        """
        try:
            cutoff_date = (
                datetime.now(timezone.utc) - timedelta(days=days)
            ).isoformat()

            query = """
            SELECT c.rule_matches, c.is_correct FROM c 
            WHERE c.class_name = @class_name AND c.created_at >= @cutoff_date
            """
            params = [
                {"name": "@class_name", "value": class_name},
                {"name": "@cutoff_date", "value": cutoff_date},
            ]

            results = self.cosmos.query_items(
                container_name=BENCHMARK_CONTAINER,
                query=query,
                parameters=params,
            )

            rule_stats: Dict[str, Dict[str, int]] = {}

            for result in results:
                rule_matches = result.get("rule_matches", {})
                is_correct = result.get("is_correct")

                for rule_id, confidence in rule_matches.items():
                    if rule_id not in rule_stats:
                        rule_stats[rule_id] = {"fires": 0, "correct": 0}

                    rule_stats[rule_id]["fires"] += 1
                    if is_correct:
                        rule_stats[rule_id]["correct"] += 1

            # Calculate accuracy per rule
            rule_performance = {}
            for rule_id, stats in rule_stats.items():
                accuracy = (
                    stats["correct"] / stats["fires"]
                    if stats["fires"] > 0
                    else 0.0
                )
                rule_performance[rule_id] = {
                    "fires": stats["fires"],
                    "accuracy": round(accuracy, 3),
                }

            return {
                "class_name": class_name,
                "period_days": days,
                "rules": rule_performance,
            }

        except Exception as e:
            logger.error(f"Failed to get rule performance: {e}")
            return {}
