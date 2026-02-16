"""
Celery task definitions for batch evaluation and processing.

Task types:
- evaluate_single: Single item evaluation
- evaluate_batch: Batch of multiple items
- evaluate_stream: Large streaming datasets
- cleanup_job: Delete old job data
- benchmark_evaluation: Performance analysis

Tasks integrate with Engine for rule evaluation and support investigation mode
for detailed execution traces.
"""

from .celery_app import app
from .task_models import EvaluationResultModel, TaskStatus
from datetime import datetime, timedelta
import logging
import time
from typing import List, Dict, Any, Optional
import json

logger = logging.getLogger(__name__)


@app.task(
    name="src.celery.celery_tasks.evaluate_single",
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 60},
    time_limit=300,  # 5 minutes
    soft_time_limit=250,  # 4:10 minutes
)
def evaluate_single(
    self,
    text: str,
    class_name: Optional[str] = None,
    version_id: Optional[str] = None,
    criteria_id: Optional[str] = None,
    investigation: bool = False
) -> Dict[str, Any]:
    """
    Evaluate a single text item against criteria.

    Args:
        text: Input text to evaluate
        class_name: Optional specific class to evaluate against (None = all classes)
        version_id: Optional version ID of criteria to use
        criteria_id: Optional criteria ID (for API compatibility)
        investigation: Return detailed investigation data with execution trace

    Returns:
        Evaluation result with matched category, confidence, and optional investigation trace
    """
    task_id = self.request.id
    request_id = getattr(self.request, "headers", {}).get("x-request-id", task_id)
    
    try:
        logger.info(
            f"[TASK: {task_id}][REQUEST: {request_id}] Starting single evaluation | "
            f"class={class_name} | criteria={criteria_id or version_id} | investigation={investigation}"
        )
        
        from src.rule_engine.engine import Engine
        
        engine = Engine()
        start_time = datetime.utcnow()
        
        # Use criteria_id if provided, fallback to version_id
        eval_version_id = criteria_id or version_id
        
        # Call evaluate_rules with all parameters
        result = engine.evaluate_rules(
            text=text,
            investigation=investigation,
            class_name=class_name,
            version_id=eval_version_id
        )
        
        evaluation_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Extract meaningful fields from result
        matched_category = result.get("matched_category")
        matched = matched_category is not None
        final_decision = result.get("final_decision", "no_match")
        
        # Calculate aggregate confidence from rule results
        confidence = 0.0
        if matched and result.get("rule_results"):
            rule_results = result["rule_results"]
            if matched_category in rule_results:
                rule_set = rule_results[matched_category]
                confidences = [
                    r.get("confidence_score", 0.0)
                    for r in rule_set.values()
                    if isinstance(r, dict)
                ]
                confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        response = {
            "task_id": task_id,
            "request_id": request_id,
            "text": text[:200],  # Truncate for storage
            "matched": matched,
            "category": matched_category,
            "confidence": round(confidence, 4),
            "evaluation_time_ms": int(evaluation_time_ms),
            "final_decision": final_decision,
            "class_name": class_name,
            "criteria_id": eval_version_id,
        }
        
        # Include investigation data if requested and available
        if investigation and "investigation" in result:
            response["investigation"] = result["investigation"]
        
        logger.info(
            f"[TASK: {task_id}][REQUEST: {request_id}] Single evaluation complete | "
            f"category={matched_category} | confidence={confidence:.2f} | time={evaluation_time_ms:.0f}ms"
        )
        return response
        
    except Exception as exc:
        logger.error(
            f"[TASK: {task_id}][REQUEST: {request_id}] Single evaluation failed: {exc}", 
            exc_info=True
        )
        return {
            "task_id": task_id,
            "request_id": request_id,
            "error": str(exc),
            "matched": False,
            "confidence": 0.0,
            "evaluation_time_ms": 0,
            "status": "failed"
        }



@app.task(
    name="evaluate_batch",
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 120},
    time_limit=1800,  # 30 minutes
    soft_time_limit=1700,  # 28:20 minutes
    rate_limit="100/m",  # 100 tasks per minute
)
def evaluate_batch(
    self,
    job_id: str,
    items: List[str],
    class_name: Optional[str] = None,
    version_id: Optional[str] = None,
    investigation: bool = False,
) -> Dict[str, Any]:
    """
    Evaluate a batch of text items with progress tracking.

    Args:
        job_id: Batch job identifier
        items: List of text items to evaluate
        class_name: Optional specific class to evaluate (None = all classes)
        version_id: Optional version ID of criteria to use
        investigation: Return detailed investigation data

    Returns:
        Summary of batch results with success/failure counts
    """
    task_id = self.request.id
    total_items = len(items)
    
    try:
        logger.info(f"[{task_id}] Starting batch evaluation | job_id={job_id} | items={total_items} | class={class_name}")
        
        from src.rule_engine.engine import Engine
        
        engine = Engine()
        results = []
        errors = []
        batch_start = datetime.utcnow()
        
        # Evaluate each item and track progress
        for idx, item in enumerate(items):
            try:
                item_start = datetime.utcnow()
                
                # Evaluate single item
                result = engine.evaluate_rules(
                    text=item,
                    investigation=investigation,
                    class_name=class_name,
                    version_id=version_id
                )
                
                item_time_ms = (datetime.utcnow() - item_start).total_seconds() * 1000
                
                # Extract result
                matched_category = result.get("matched_category")
                matched = matched_category is not None
                final_decision = result.get("final_decision", "no_match")
                
                # Calculate confidence
                confidence = 0.0
                if matched and result.get("rule_results"):
                    rule_results = result["rule_results"]
                    if matched_category in rule_results:
                        rule_set = rule_results[matched_category]
                        confidences = [
                            r.get("confidence_score", 0.0)
                            for r in rule_set.values()
                            if isinstance(r, dict)
                        ]
                        confidence = sum(confidences) / len(confidences) if confidences else 0.0
                
                results.append({
                    "index": idx,
                    "text": item[:200],  # Truncate for storage
                    "matched": matched,
                    "category": matched_category,
                    "confidence": round(confidence, 4),
                    "final_decision": final_decision,
                    "evaluation_time_ms": int(item_time_ms),
                    "investigation": result.get("investigation") if investigation else None,
                })
                
                # Update progress every 10 items
                if (idx + 1) % 10 == 0 or idx == total_items - 1:
                    progress_pct = ((idx + 1) / total_items) * 100
                    self.update_state(
                        state="PROGRESS",
                        meta={
                            "current": idx + 1,
                            "total": total_items,
                            "progress": round(progress_pct, 1),
                            "processed_items": idx + 1,
                            "failed_items": len(errors),
                        },
                    )
                    logger.info(f"[{task_id}] Progress: {idx + 1}/{total_items} ({progress_pct:.1f}%)")
                    
            except Exception as e:
                error_msg = str(e)
                logger.error(f"[{task_id}] Error evaluating item {idx}: {error_msg}", exc_info=True)
                errors.append({
                    "index": idx,
                    "text": item[:200],
                    "error": error_msg,
                    "timestamp": datetime.utcnow().isoformat(),
                })
        
        batch_time_ms = (datetime.utcnow() - batch_start).total_seconds() * 1000
        
        # Calculate summary statistics
        successful = len(results)
        failed = len(errors)
        matched_count = sum(1 for r in results if r["matched"])
        avg_confidence = (
            sum(r["confidence"] for r in results) / len(results)
            if results else 0.0
        )
        avg_time_ms = (
            sum(r["evaluation_time_ms"] for r in results) / len(results)
            if results else 0.0
        )
        
        summary = {
            "total": total_items,
            "successful": successful,
            "failed": failed,
            "matched": matched_count,
            "unmatched": successful - matched_count,
            "avg_confidence": round(avg_confidence, 4),
            "avg_evaluation_time_ms": round(avg_time_ms, 1),
            "total_batch_time_ms": int(batch_time_ms),
            "throughput_items_per_sec": round(total_items / (batch_time_ms / 1000), 2) if batch_time_ms > 0 else 0.0,
        }
        
        response = {
            "job_id": job_id,
            "task_id": task_id,
            "status": "completed",
            "summary": summary,
            "results": results,
            "errors": errors,
            "class_name": class_name,
            "version_id": version_id,
        }
        
        logger.info(f"[{task_id}] Batch evaluation complete | successful={successful} | failed={failed} | avg_confidence={avg_confidence:.2f} | throughput={summary['throughput_items_per_sec']} items/sec")
        return response
        
    except Exception as exc:
        logger.error(f"[{task_id}] Batch evaluation failed: {exc}", exc_info=True)
        return {
            "job_id": job_id,
            "task_id": task_id,
            "status": "failed",
            "error": str(exc),
            "summary": {
                "total": total_items,
                "successful": 0,
                "failed": total_items,
            },
            "results": [],
            "errors": [{"error": str(exc), "timestamp": datetime.utcnow().isoformat()}],
        }



@app.task(
    name="evaluate_stream",
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 1, "countdown": 180},
    time_limit=3600,  # 1 hour
    soft_time_limit=3500,  # 58:20 minutes
    rate_limit="10/m",  # Lower priority
)
def evaluate_stream(
    self,
    job_id: str,
    file_path: str,
    class_name: Optional[str] = None,
    version_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Evaluate large streaming dataset from file (JSONL or CSV format).

    Processes file line-by-line to handle large datasets that don't fit in memory.

    Args:
        job_id: Batch job identifier
        file_path: Path to input file (JSONL or CSV)
        class_name: Optional specific class to evaluate
        version_id: Optional version ID of criteria to use

    Returns:
        Summary of streaming evaluation
    """
    task_id = self.request.id
    
    try:
        logger.info(f"[{task_id}] Starting stream evaluation | job_id={job_id} | file={file_path} | class={class_name}")
        
        import os
        from src.rule_engine.engine import Engine
        
        # Verify file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Input file not found: {file_path}")
        
        engine = Engine()
        results = []
        errors = []
        lines_processed = 0
        batch_start = datetime.utcnow()
        
        # Determine file format and process accordingly
        if file_path.endswith(".jsonl"):
            # JSONL format: one JSON object per line
            with open(file_path, "r") as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        if not line.strip():
                            continue
                        
                        data = json.loads(line)
                        text = data.get("text", "")
                        
                        if not text:
                            logger.warning(f"[{task_id}] Skipping empty text at line {line_num}")
                            continue
                        
                        # Evaluate
                        result = engine.evaluate_rules(
                            text=text,
                            investigation=False,
                            class_name=class_name,
                            version_id=version_id
                        )
                        
                        matched_category = result.get("matched_category")
                        matched = matched_category is not None
                        
                        # Calculate confidence
                        confidence = 0.0
                        if matched and result.get("rule_results"):
                            rule_results = result["rule_results"]
                            if matched_category in rule_results:
                                rule_set = rule_results[matched_category]
                                confidences = [
                                    r.get("confidence_score", 0.0)
                                    for r in rule_set.values()
                                    if isinstance(r, dict)
                                ]
                                confidence = sum(confidences) / len(confidences) if confidences else 0.0
                        
                        results.append({
                            "line": line_num,
                            "matched": matched,
                            "category": matched_category,
                            "confidence": round(confidence, 4),
                            "final_decision": result.get("final_decision", "no_match"),
                        })
                        
                        lines_processed += 1
                        
                        # Update progress every 100 lines
                        if lines_processed % 100 == 0:
                            self.update_state(
                                state="PROGRESS",
                                meta={
                                    "processed_lines": lines_processed,
                                    "failed_lines": len(errors),
                                },
                            )
                            logger.info(f"[{task_id}] Stream progress: {lines_processed} lines processed")
                            
                    except json.JSONDecodeError as je:
                        logger.error(f"[{task_id}] JSON decode error at line {line_num}: {je}")
                        errors.append({
                            "line": line_num,
                            "error": f"JSON decode error: {je}",
                        })
                    except Exception as e:
                        logger.error(f"[{task_id}] Error processing line {line_num}: {e}")
                        errors.append({
                            "line": line_num,
                            "error": str(e),
                        })
        
        elif file_path.endswith(".csv"):
            # CSV format
            import csv
            with open(file_path, "r") as f:
                reader = csv.DictReader(f)
                for line_num, row in enumerate(reader, 2):  # 2 because header is line 1
                    try:
                        text = row.get("text", "")
                        if not text:
                            logger.warning(f"[{task_id}] Skipping empty text at line {line_num}")
                            continue
                        
                        # Evaluate
                        result = engine.evaluate_rules(
                            text=text,
                            investigation=False,
                            class_name=class_name,
                            version_id=version_id
                        )
                        
                        matched_category = result.get("matched_category")
                        matched = matched_category is not None
                        
                        # Calculate confidence
                        confidence = 0.0
                        if matched and result.get("rule_results"):
                            rule_results = result["rule_results"]
                            if matched_category in rule_results:
                                rule_set = rule_results[matched_category]
                                confidences = [
                                    r.get("confidence_score", 0.0)
                                    for r in rule_set.values()
                                    if isinstance(r, dict)
                                ]
                                confidence = sum(confidences) / len(confidences) if confidences else 0.0
                        
                        results.append({
                            "line": line_num,
                            "matched": matched,
                            "category": matched_category,
                            "confidence": round(confidence, 4),
                            "final_decision": result.get("final_decision", "no_match"),
                        })
                        
                        lines_processed += 1
                        
                        # Update progress every 100 lines
                        if lines_processed % 100 == 0:
                            self.update_state(
                                state="PROGRESS",
                                meta={
                                    "processed_lines": lines_processed,
                                    "failed_lines": len(errors),
                                },
                            )
                            logger.info(f"[{task_id}] Stream progress: {lines_processed} lines processed")
                            
                    except Exception as e:
                        logger.error(f"[{task_id}] Error processing line {line_num}: {e}")
                        errors.append({
                            "line": line_num,
                            "error": str(e),
                        })
        
        else:
            raise ValueError(f"Unsupported file format: {file_path}. Expected .jsonl or .csv")
        
        batch_time_ms = (datetime.utcnow() - batch_start).total_seconds() * 1000
        
        # Calculate summary
        matched_count = sum(1 for r in results if r["matched"])
        avg_confidence = (
            sum(r["confidence"] for r in results) / len(results)
            if results else 0.0
        )
        
        summary = {
            "total_lines": lines_processed,
            "successful": len(results),
            "failed": len(errors),
            "matched": matched_count,
            "unmatched": len(results) - matched_count,
            "avg_confidence": round(avg_confidence, 4),
            "total_time_ms": int(batch_time_ms),
            "throughput_lines_per_sec": round(lines_processed / (batch_time_ms / 1000), 2) if batch_time_ms > 0 else 0.0,
        }
        
        response = {
            "job_id": job_id,
            "task_id": task_id,
            "status": "completed",
            "file_path": file_path,
            "summary": summary,
            "results_count": len(results),
            "errors_count": len(errors),
            "class_name": class_name,
            "version_id": version_id,
        }
        
        logger.info(f"[{task_id}] Stream evaluation complete | lines={lines_processed} | failed={len(errors)} | throughput={summary['throughput_lines_per_sec']} lines/sec")
        return response
        
    except Exception as exc:
        logger.error(f"[{task_id}] Stream evaluation failed: {exc}", exc_info=True)
        return {
            "job_id": job_id,
            "task_id": task_id,
            "status": "failed",
            "error": str(exc),
            "summary": {
                "total_lines": 0,
                "successful": 0,
                "failed": 0,
            },
        }



@app.task(
    name="cleanup_job",
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 2, "countdown": 300},
    time_limit=600,  # 10 minutes
    soft_time_limit=550,  # 9:10 minutes
    queue="cleanup",  # Low priority
)
def cleanup_job(self, days_old: int = 30) -> Dict[str, Any]:
    """
    Cleanup old job data from CosmosDB that has expired.

    Deletes job records older than specified days. Called periodically via Beat schedule.

    Args:
        days_old: Delete jobs older than this many days (default 30)

    Returns:
        Summary of deleted jobs
    """
    task_id = self.request.id
    
    try:
        logger.info(f"[{task_id}] Starting cleanup of jobs older than {days_old} days")
        
        from src.infra.cosmos_client import CosmosClient
        
        cosmos = CosmosClient()
        container = cosmos.get_container("jobs")
        
        cutoff_date = (datetime.utcnow() - timedelta(days=days_old)).isoformat()
        
        # Query jobs older than cutoff date
        query = f"SELECT c.id FROM c WHERE c.created_at < @cutoff_date"
        items = list(container.query_items(
            query=query,
            parameters=[{"name": "@cutoff_date", "value": cutoff_date}],
            enable_cross_partition_query=True,
        ))
        
        deleted_count = 0
        errors = []
        
        # Delete each expired job
        for item in items:
            try:
                job_id = item["id"]
                container.delete_item(item=job_id, partition_key=job_id)
                deleted_count += 1
                
                # Log deletion every 10 items
                if deleted_count % 10 == 0:
                    logger.info(f"[{task_id}] Deleted {deleted_count} jobs so far")
                    
            except Exception as e:
                logger.error(f"[{task_id}] Failed to delete job {item.get('id')}: {e}")
                errors.append({
                    "job_id": item.get("id"),
                    "error": str(e),
                })
        
        response = {
            "task_id": task_id,
            "status": "completed",
            "deleted_count": deleted_count,
            "total_queried": len(items),
            "errors_count": len(errors),
            "cutoff_date": cutoff_date,
            "days_old": days_old,
            "errors": errors if errors else None,
        }
        
        logger.info(f"[{task_id}] Cleanup complete | deleted={deleted_count} | errors={len(errors)}")
        return response
        
    except Exception as exc:
        logger.error(f"[{task_id}] Cleanup failed: {exc}", exc_info=True)
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(exc),
            "deleted_count": 0,
        }


@app.task(
    name="benchmark_evaluation",
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 1, "countdown": 300},
    time_limit=900,  # 15 minutes
    soft_time_limit=850,  # 14:10 minutes
    queue="benchmark",  # Low priority
)
def benchmark_evaluation(
    self,
    sample_count: int = 1000,
    investigation: bool = False,
) -> Dict[str, Any]:
    """
    Run performance benchmark on evaluation engine.

    Tests the engine with sample data and measures throughput, latency, and memory usage.

    Args:
        sample_count: Number of samples to evaluate (default 1000)
        investigation: Include investigation mode in benchmarking

    Returns:
        Benchmark results with detailed metrics
    """
    task_id = self.request.id
    
    try:
        logger.info(f"[{task_id}] Starting benchmark | samples={sample_count} | investigation={investigation}")
        
        from src.rule_engine.engine import Engine
        import tracemalloc
        
        # Sample texts for benchmarking
        sample_texts = [
            "Invoice INV-2024-001 needs approval",
            "Please review the attached document",
            "Error 500: Internal Server Error",
            "HR: New employee onboarding request",
            "Finance: Budget allocation for Q1 2024",
            "Legal: Contract review pending",
            "IT: Security incident report",
            "Payment received for order #12345",
            "Refund request for defective product",
            "System maintenance scheduled",
        ]
        
        engine = Engine()
        results = []
        
        # Start memory tracking
        tracemalloc.start()
        benchmark_start = datetime.utcnow()
        
        for i in range(sample_count):
            try:
                sample_text = sample_texts[i % len(sample_texts)]
                item_start = time.time()
                
                result = engine.evaluate_rules(
                    text=sample_text,
                    investigation=investigation
                )
                
                item_time_ms = (time.time() - item_start) * 1000
                
                matched = result.get("matched_category") is not None
                results.append({
                    "sample_index": i,
                    "matched": matched,
                    "evaluation_time_ms": round(item_time_ms, 2),
                })
                
                # Update progress every 100 items
                if (i + 1) % 100 == 0:
                    self.update_state(
                        state="PROGRESS",
                        meta={"processed": i + 1, "total": sample_count},
                    )
                    logger.info(f"[{task_id}] Benchmark progress: {i + 1}/{sample_count}")
                    
            except Exception as e:
                logger.error(f"[{task_id}] Benchmark sample {i} failed: {e}")
                results.append({
                    "sample_index": i,
                    "error": str(e),
                    "evaluation_time_ms": -1,
                })
        
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        benchmark_time_s = (datetime.utcnow() - benchmark_start).total_seconds()
        
        # Calculate statistics
        valid_results = [r for r in results if "error" not in r]
        times = [r["evaluation_time_ms"] for r in valid_results]
        
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            p95_time = sorted(times)[int(len(times) * 0.95)] if len(times) > 20 else max_time
            throughput = sample_count / benchmark_time_s if benchmark_time_s > 0 else 0
        else:
            avg_time = min_time = max_time = p95_time = throughput = 0
        
        summary = {
            "samples": sample_count,
            "successful": len(valid_results),
            "failed": len(results) - len(valid_results),
            "total_time_s": round(benchmark_time_s, 2),
            "throughput_items_per_sec": round(throughput, 2),
            "avg_time_ms": round(avg_time, 2),
            "min_time_ms": round(min_time, 2),
            "max_time_ms": round(max_time, 2),
            "p95_time_ms": round(p95_time, 2),
            "memory_current_mb": round(current / 1024 / 1024, 2),
            "memory_peak_mb": round(peak / 1024 / 1024, 2),
            "investigation_enabled": investigation,
        }
        
        response = {
            "task_id": task_id,
            "status": "completed",
            "timestamp": datetime.utcnow().isoformat(),
            "summary": summary,
            "results_sample": results[:100],  # Include first 100 for analysis
        }
        
        logger.info(
            f"[{task_id}] Benchmark complete | throughput={throughput:.2f} items/sec | "
            f"avg_time={avg_time:.2f}ms | p95={p95_time:.2f}ms | memory={peak/1024/1024:.2f}MB"
        )
        return response
        
    except Exception as exc:
        logger.error(f"[{task_id}] Benchmark failed: {exc}", exc_info=True)
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(exc),
            "summary": {
                "samples": sample_count,
                "successful": 0,
                "failed": sample_count,
            },
        }

