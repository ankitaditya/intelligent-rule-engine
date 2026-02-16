"""
Dataset Management Routes

REST endpoints for dataset CRUD, synthetic generation, and evaluation.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
import time
import csv
import json
import io
import asyncio
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sse_starlette.sse import EventSourceResponse

from src.api.dependencies import get_dataset_repository, get_criteria_store, get_cosmos_client
from src.auth.dependencies import get_current_user
from src.infra.dataset_repository import DatasetRepository
from src.infra.rule_set_repository import RuleSetRepository
from src.models.dataset_schema import (
    Dataset, DatasetCreateRequest, DatasetListResponse, DatasetUpdateRequest,
    SyntheticDatasetRequest, SyntheticDatasetResponse, EvaluationMetrics
)
from src.rule_engine.config import ConfigLoader
from src.utils.csv_processor import CSVProcessor
from src.utils.synthetic_data_generator import SyntheticDataGenerator
from src.utils.metrics_calculator import MetricsCalculator
from src.utils.evaluation_jobs import get_job_manager, JobStatus, RowResult
from src.rule_engine.genai import GenAIClient
from src.rule_engine.engine import Engine

logger = logging.getLogger(__name__)
router = APIRouter()


# Initialize GenAI and Engine (will be initialized once per app)
_genai_client: Optional[GenAIClient] = None
_engine: Optional[Engine] = None


def _get_genai_client() -> GenAIClient:
    """Get or create GenAI client"""
    global _genai_client
    settings = ConfigLoader().load_settings()
    if _genai_client is None:
        _genai_client = GenAIClient(
            api_key=settings['rule_engine'].get("genai", {}).get("api_key", None),
            api_base=settings['rule_engine'].get("genai", {}).get("api_base", None)
        )
    return _genai_client


def _get_engine() -> Engine:
    """Get or create rule engine"""
    global _engine
    if _engine is None:
        _engine = Engine(get_criteria_store())
    return _engine


# ==================== DATASET CRUD ====================

@router.post("/datasets", response_model=Dataset)
async def create_dataset(
    request: DatasetCreateRequest,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> Dataset:
    """Create a new dataset"""
    try:
        logger.info(f"Creating dataset: {request.name} ({request.source})")
        
        # Convert Pydantic models to dicts for Cosmos DB
        records_data = [record.model_dump() for record in request.records]
        
        result = dataset_repo.create_dataset(
            name=request.name,
            source=request.source.value,
            records=records_data,
            description=request.description,
            has_ground_truth=request.has_ground_truth
        )
        
        return Dataset(**result)
    except Exception as e:
        logger.error(f"Failed to create dataset: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/datasets", response_model=DatasetListResponse)
async def list_datasets(
    status: Optional[str] = None,
    source: Optional[str] = None,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> DatasetListResponse:
    """List all datasets with optional filtering"""
    try:
        logger.info(f"Listing datasets (status={status}, source={source})")
        
        datasets_data = dataset_repo.list_datasets(status=status, source=source)
        datasets = [Dataset(**d) for d in datasets_data]
        
        active_count = sum(1 for d in datasets if d.status.value == "active")
        
        return DatasetListResponse(
            datasets=datasets,
            total_count=len(datasets),
            active_count=active_count
        )
    except Exception as e:
        logger.error(f"Failed to list datasets: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/datasets/categories/available", response_model=dict)
async def get_available_categories(
    current_user: dict = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
) -> dict:
    """Get all available criteria classes with their active version rules for synthetic data generation"""
    try:
        logger.info("Fetching available criteria categories with rules")
        
        # Get all criteria class names
        all_classes = criteria_store.list_all_classes()
        if not all_classes:
            logger.info("No criteria classes found")
            return {"categories": [], "count": 0}
        
        categories = []
        
        # For each class, get the full document with all versions
        for class_name in all_classes:
            try:
                # Read the full document to access versions
                doc = criteria_store.cosmos.read_item(
                    container_name="criteria-store",
                    item_id=class_name,
                    partition_key=class_name,
                )
                
                if not doc:
                    continue
                
                # Find active version
                active_version = None
                for v in doc.get("versions", []):
                    if v.get("status") == "active" or v.get("active") is True:
                        active_version = v
                        break
                
                # If no active version found, skip this class
                if not active_version:
                    continue
                
                # Extract rule as string
                rule = active_version.get("rule")
                if rule is None:
                    continue
                
                # Convert rule to string if it's a dict
                if isinstance(rule, dict):
                    rule_str = json.dumps(rule)
                else:
                    rule_str = str(rule)
                
                categories.append({
                    "class_name": class_name,
                    "rule": rule_str
                })
            
            except Exception as e:
                logger.warning(f"Failed to fetch details for class {class_name}: {str(e)}")
                continue
        
        # Sort by class_name for consistent ordering
        categories = sorted(categories, key=lambda x: x["class_name"])
        
        logger.info(f"Fetched {len(categories)} criteria classes with active versions")
        return {
            "categories": categories,
            "count": len(categories)
        }
    except Exception as e:
        logger.error(f"Failed to fetch categories: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/datasets/{dataset_id}", response_model=Dataset)
async def get_dataset(
    dataset_id: str,
    include_records: bool = True,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> Dataset:
    """Get dataset by ID"""
    try:
        logger.info(f"Getting dataset: {dataset_id}")
        
        result = dataset_repo.get_dataset(dataset_id, include_records=include_records)
        if not result:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        return Dataset(**result)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get dataset: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/datasets/{dataset_id}", response_model=Dataset)
async def update_dataset(
    dataset_id: str,
    request: DatasetUpdateRequest,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> Dataset:
    """Update dataset metadata and/or records"""
    try:
        logger.info(f"Updating dataset: {dataset_id}")
        
        update_data = request.dict(exclude_unset=True)
        
        # Convert status enum to string if present
        if "status" in update_data:
            update_data["status"] = update_data["status"].value
        
        # Convert Pydantic DatasetRecord models to dicts if records are present
        if "records" in update_data and update_data["records"]:
            update_data["records"] = [
                record.model_dump() if hasattr(record, 'model_dump') else record
                for record in update_data["records"]
            ]
        
        result = dataset_repo.update_dataset(dataset_id, **update_data)
        return Dataset(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update dataset: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/datasets/{dataset_id}")
async def delete_dataset(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Delete dataset"""
    try:
        logger.info(f"Deleting dataset: {dataset_id}")
        
        success = dataset_repo.delete_dataset(dataset_id)
        return {"message": "Dataset deleted successfully", "success": success}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete dataset: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== CSV TEMPLATE ====================

@router.get("/datasets/templates/csv")
async def download_csv_template(
    current_user: dict = Depends(get_current_user)
):
    """Download CSV template for dataset import"""
    try:
        logger.info("Downloading CSV template")
        
        # Create CSV template in memory
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=['id', 'text', 'category', 'metadata'])
        writer.writeheader()
        
        # Add example rows
        writer.writerow({
            'id': 'rec-001',
            'text': 'We need to know the payment status of invoice INV-12345 from ABC Vendors',
            'category': 'payment_status_query',
            'metadata': '{"source": "email", "date": "2026-02-13"}'
        })
        writer.writerow({
            'id': 'rec-002',
            'text': 'Invoice processing seems to be delayed. Can you check the status?',
            'category': 'invoice_processing',
            'metadata': '{"source": "email", "date": "2026-02-13"}'
        })
        
        # Convert to bytes
        output.seek(0)
        csv_bytes = output.getvalue().encode('utf-8')
        
        return StreamingResponse(
            iter([csv_bytes]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=dataset_template.csv"}
        )
    except Exception as e:
        logger.error(f"Failed to generate CSV template: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== CSV IMPORT ====================

@router.post("/datasets/import/csv")
async def import_csv(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(None),
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Import dataset from CSV file"""
    try:
        logger.info(f"Importing CSV: {file.filename}")
        
        # Read CSV content
        content = await file.read()
        csv_text = content.decode('utf-8')
        
        # Parse CSV
        records, has_ground_truth, message = CSVProcessor.parse_csv(csv_text)
        
        if not records:
            raise HTTPException(status_code=400, detail=f"CSV parsing failed: {message}")
        
        # Validate data quality
        is_valid, warnings = CSVProcessor.validate_csv_data(records)
        logger.info(f"CSV validation: valid={is_valid}, warnings={warnings}")
        
        # Create dataset
        dataset = dataset_repo.create_dataset(
            name=name,
            source="csv",
            records=records,
            description=description,
            has_ground_truth=has_ground_truth
        )
        
        return {
            "dataset_id": dataset["id"],
            "record_count": dataset["record_count"],
            "has_ground_truth": has_ground_truth,
            "message": message,
            "warnings": warnings,
            "validation": {"is_valid": is_valid}
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"CSV import error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"CSV import failed: {str(e)}")


# ==================== SYNTHETIC GENERATION ====================

@router.post("/datasets/{dataset_id}/generate-synthetic", response_model=SyntheticDatasetResponse)
async def generate_synthetic_dataset(
    dataset_id: str,
    request: SyntheticDatasetRequest,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
) -> SyntheticDatasetResponse:
    """Generate synthetic dataset examples using GenAI — N examples per class."""
    try:
        request.validate_example_count()
        
        num_classes = len(request.categories) if request.categories else 0
        logger.info(
            f"Generating {request.example_count} examples per class "
            f"({num_classes} classes) for dataset: {dataset_id}"
        )
        
        # Build category_rules mapping from criteria store
        category_rules = None
        if request.categories:
            category_rules = {}
            for class_name in request.categories:
                try:
                    doc = criteria_store.cosmos.read_item(
                        container_name="criteria-store",
                        item_id=class_name,
                        partition_key=class_name,
                    )
                    
                    if not doc:
                        logger.warning(f"Class not found: {class_name}")
                        continue
                    
                    # Find active version
                    active_version = None
                    for v in doc.get("versions", []):
                        if v.get("status") == "active" or v.get("active") is True:
                            active_version = v
                            break
                    
                    if not active_version:
                        logger.warning(f"No active version found for class: {class_name}")
                        continue
                    
                    rule = active_version.get("rule")
                    if rule:
                        rule_str = json.dumps(rule) if isinstance(rule, dict) else str(rule)
                        category_rules[class_name] = rule_str
                
                except Exception as e:
                    logger.warning(f"Failed to fetch rule for {class_name}: {str(e)}")
                    continue
        
        genai_client = _get_genai_client()
        generator = SyntheticDataGenerator(genai_client)
        
        records, created_count, failed_count, duration = generator.generate_examples(
            example_count=request.example_count,
            categories=request.categories,
            category_rules=category_rules,
            context=request.description or ""
        )
        
        if not records:
            raise HTTPException(status_code=400, detail="Failed to generate synthetic data")
        
        # Add to existing dataset
        dataset_repo.add_records(dataset_id, records)
        
        return SyntheticDatasetResponse(
            dataset_id=dataset_id,
            example_count=request.example_count,
            created_records=created_count,
            failed_records=failed_count,
            generation_time_seconds=duration,
            message=f"Generated {created_count} synthetic records across {num_classes} classes"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthetic generation error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Synthetic generation failed: {str(e)}")


# ==================== EVALUATION & METRICS ====================

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 0.5  # seconds


async def _evaluate_record_with_retry(
    engine: Engine,
    record: dict,
    index: int,
    class_names: list,
    max_retries: int = MAX_RETRIES,
) -> RowResult:
    """Evaluate a single record against all classes with retry + backoff."""
    text = record.get("text", "")
    record_id = record.get("id", str(index))
    start = time.time()

    if not engine.criteria_store:
        # Evaluate against ALL rules at once (more efficient for local/config-based setup)
        result = await asyncio.to_thread(engine.evaluate_rules, text=text)
        matched = result.get("final_decision") == "match"
        matched_category = result.get("matched_category") if matched else None
        rules_fired = []
        if matched:
            # Flatten rule results to get fired rule names
            for cat, rule_res in result.get("rule_results", {}).items():
                if rule_res:
                    rules_fired.extend(list(rule_res.keys()))
        
        duration_ms = round((time.time() - start) * 1000, 1)
        return RowResult(
            index=index,
            record_id=record_id,
            matched=matched,
            matched_category=matched_category,
            rules_fired=rules_fired,
            duration_ms=duration_ms,
            retries=0,
        )

    for attempt in range(max_retries + 1):
        try:
            best_match = None
            rules_fired: list = []

            for class_name in class_names:
                result = await asyncio.to_thread(
                    engine.evaluate_rules, text=text, class_name=class_name
                )
                if result.get("final_decision") == "match":
                    best_match = result.get("matched_category") or class_name
                    rules_fired = list(result.get("rule_results", {}).keys())
                    break

            duration_ms = round((time.time() - start) * 1000, 1)
            return RowResult(
                index=index,
                record_id=record_id,
                matched=best_match is not None,
                matched_category=best_match,
                rules_fired=rules_fired,
                duration_ms=duration_ms,
                retries=attempt,
            )
        except Exception as e:
            if attempt < max_retries:
                wait = RETRY_BACKOFF_BASE * (2 ** attempt)
                logger.warning(f"Row {index} attempt {attempt+1} failed, retrying in {wait}s: {e}")
                await asyncio.sleep(wait)
            else:
                duration_ms = round((time.time() - start) * 1000, 1)
                logger.error(f"Row {index} failed after {max_retries+1} attempts: {e}")
                return RowResult(
                    index=index,
                    record_id=record_id,
                    matched=False,
                    matched_category=None,
                    rules_fired=[],
                    duration_ms=duration_ms,
                    error=str(e),
                    retries=attempt,
                )
    # unreachable but keeps type checker happy
    return RowResult(index=index, record_id=record_id, matched=False, matched_category=None,
                     rules_fired=[], duration_ms=0, error="unexpected")


async def _run_evaluation_job(
    job_id: str,
    dataset_id: str,
    records: list,
    class_names: list,
    dataset_repo: DatasetRepository,
    dataset_name: str,
):
    """Background coroutine that evaluates all records and publishes SSE events."""
    job_mgr = get_job_manager()
    job = job_mgr.get_job(job_id)
    if not job:
        return

    job.status = JobStatus.RUNNING
    job.started_at = time.time()
    await job.publish({
        "event": "started",
        "job_id": job_id,
        "total_records": len(records),
        "class_count": len(class_names),
    })

    engine = _get_engine()
    evaluation_results = []

    for i, record in enumerate(records):
        row_result = await _evaluate_record_with_retry(engine, record, i, class_names)
        job.row_results.append(row_result)
        job.evaluated_count = i + 1
        if row_result.matched:
            job.matched_count += 1
            logger.info(f"Row {i} matched: {row_result.matched_category} (count={job.matched_count})")
        if row_result.error:
            job.failed_count += 1

        evaluation_results.append({
            "matched": row_result.matched,
            "matched_category": row_result.matched_category,
            "category": row_result.matched_category,
            "rules_fired": row_result.rules_fired,
        })

        # Publish per-row progress
        await job.publish({
            "event": "progress",
            "job_id": job_id,
            "index": i,
            "record_id": row_result.record_id,
            "matched": row_result.matched,
            "matched_category": row_result.matched_category,
            "duration_ms": row_result.duration_ms,
            "retries": row_result.retries,
            "error": row_result.error,
            "evaluated": job.evaluated_count,
            "total": job.total_records,
            "progress_pct": job.progress_pct,
            "matched_count": job.matched_count,
            "elapsed_seconds": job.elapsed_seconds,
        })

    # Calculate final metrics
    job.completed_at = time.time()
    try:
        metrics_dict = MetricsCalculator.calculate_metrics(
            records, evaluation_results, job.elapsed_seconds
        )
        metrics = EvaluationMetrics(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            **metrics_dict,
        )
        job.metrics = metrics.dict()
        job.status = JobStatus.COMPLETED

        # Build per-record results for investigation
        record_results = []
        for i, (record, eval_res) in enumerate(zip(records, evaluation_results)):
            record_results.append({
                "index": i,
                "record_id": record.get("id", str(i)),
                "text": record.get("text", "")[:500],
                "expected_category": record.get("category"),
                "predicted_category": eval_res.get("matched_category"),
                "matched": eval_res.get("matched", False),
                "rules_fired": eval_res.get("rules_fired", []),
            })
        job.metrics["record_results"] = record_results

        # Cache metrics (including record_results)
        dataset_repo.cache_metrics(dataset_id, job.metrics)

        await job.publish({
            "event": "completed",
            "job_id": job_id,
            "metrics": job.metrics,
        })
        logger.info(
            f"Evaluation job {job_id} completed: "
            f"{job.matched_count}/{job.total_records} matched in {job.elapsed_seconds}s"
        )
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error = str(e)
        await job.publish({"event": "error", "job_id": job_id, "error": str(e)})
        logger.error(f"Evaluation job {job_id} failed during metrics: {e}")


@router.post("/datasets/{dataset_id}/evaluate")
async def evaluate_dataset(
    dataset_id: str,
    rule_set_id: Optional[str] = None,
    re_evaluate: bool = False,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user),
):
    """
    Start async dataset evaluation. Returns job_id immediately.
    Use GET /datasets/{dataset_id}/evaluate/stream to get SSE progress.
    """
    try:
        logger.info(f"Starting evaluation: {dataset_id} (re_evaluate={re_evaluate})")

        # Check cache first
        if not re_evaluate:
            cached_metrics = dataset_repo.get_cached_metrics(dataset_id)
            if cached_metrics:
                logger.info(f"Using cached metrics for dataset: {dataset_id}")
                return {"status": "cached", "metrics": cached_metrics}

        # Check if already running
        job_mgr = get_job_manager()
        existing = job_mgr.get_by_dataset(dataset_id)
        if existing and existing.status == JobStatus.RUNNING:
            return {
                "status": "running",
                "job_id": existing.job_id,
                "progress_pct": existing.progress_pct,
                "evaluated": existing.evaluated_count,
                "total": existing.total_records,
            }

        # Get dataset
        dataset = dataset_repo.get_dataset(dataset_id, include_records=True)
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")

        records = dataset.get("records", [])
        if not records:
            raise HTTPException(status_code=400, detail="Dataset has no records")

        # Get ruleset or fall back to all criteria classes
        rule_set_name = None
        rule_set_repo = RuleSetRepository(get_cosmos_client())
        if rule_set_id:
            rule_set = rule_set_repo.get_by_id(rule_set_id)
            if not rule_set:
                raise HTTPException(status_code=404, detail=f"Rule set not found: {rule_set_id}")
            class_names = rule_set.class_names
            rule_set_name = rule_set.name
        else:
            all_sets = rule_set_repo.list_all(limit=1)
            if all_sets:
                rule_set = all_sets[0]
                class_names = rule_set.class_names
                rule_set_name = rule_set.name
            else:
                # No published rule sets — fall back to all criteria classes
                criteria_store = get_criteria_store()
                class_names = criteria_store.list_all_classes()
                if not class_names:
                    raise HTTPException(
                        status_code=400,
                        detail="No rule sets or criteria classes found. Create criteria first."
                    )
                rule_set_name = f"all-criteria ({len(class_names)} classes)"
                logger.info(f"No published rule sets, falling back to {len(class_names)} criteria classes")

        # Create job and kick off background task
        job = job_mgr.create_job(dataset_id, dataset["name"], len(records))
        asyncio.create_task(
            _run_evaluation_job(
                job.job_id, dataset_id, records, class_names, dataset_repo, dataset["name"]
            )
        )

        return {
            "status": "started",
            "job_id": job.job_id,
            "total_records": len(records),
            "class_count": len(class_names),
            "rule_set_name": rule_set_name,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Evaluation start error: {e}")
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")


@router.get("/datasets/{dataset_id}/evaluate/stream")
async def stream_evaluation(
    dataset_id: str,
    request: Request,
    token: Optional[str] = None,
):
    """SSE stream of evaluation progress. Connect after POST /evaluate.
    Accepts auth token via query param since EventSource can't set headers.
    """
    # Validate token from query param (EventSource can't send Authorization header)
    if not token:
        raise HTTPException(status_code=401, detail="Token required as query parameter")
    try:
        from src.auth.jwt_utils import decode_token
        from src.auth.models import TokenPayload
        import time as _time

        if token.startswith("sk_rule_"):
            from src.infra.api_key_repository import ApiKeyRepository
            from src.api.dependencies import get_api_key_repository
            repo = get_api_key_repository()
            user_email = repo.verify(token)
            if not user_email:
                raise HTTPException(status_code=401, detail="Invalid API key")
        else:
            payload = decode_token(token)
            if not payload:
                raise HTTPException(status_code=401, detail="Invalid token")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
    job_mgr = get_job_manager()
    job = job_mgr.get_by_dataset(dataset_id)
    if not job:
        raise HTTPException(status_code=404, detail="No active evaluation job for this dataset")

    queue = job.subscribe()

    async def event_generator():
        try:
            # Send current state snapshot first
            yield {
                "event": "snapshot",
                "data": json.dumps({
                    "job_id": job.job_id,
                    "status": job.status.value,
                    "total_records": job.total_records,
                    "evaluated": job.evaluated_count,
                    "matched_count": job.matched_count,
                    "progress_pct": job.progress_pct,
                    "elapsed_seconds": job.elapsed_seconds,
                }),
            }

            while True:
                if await request.is_disconnected():
                    break

                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                    event_type = event.get("event", "message")
                    payload = {k: v for k, v in event.items() if k != "event"}
                    yield {"event": event_type, "data": json.dumps(payload)}

                    if event_type in ("completed", "error"):
                        break
                except asyncio.TimeoutError:
                    # Send keepalive
                    yield {"event": "ping", "data": json.dumps({"elapsed_seconds": job.elapsed_seconds})}
        finally:
            job.unsubscribe(queue)

    return EventSourceResponse(event_generator())


@router.get("/datasets/{dataset_id}/evaluate/status")
async def evaluation_status(
    dataset_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Polling fallback for evaluation progress."""
    job_mgr = get_job_manager()
    job = job_mgr.get_by_dataset(dataset_id)
    if not job:
        return {"status": "none", "message": "No active evaluation"}

    response = {
        "job_id": job.job_id,
        "status": job.status.value,
        "total_records": job.total_records,
        "evaluated": job.evaluated_count,
        "matched_count": job.matched_count,
        "failed_count": job.failed_count,
        "progress_pct": job.progress_pct,
        "elapsed_seconds": job.elapsed_seconds,
    }
    if job.status == JobStatus.COMPLETED and job.metrics:
        response["metrics"] = job.metrics
    if job.error:
        response["error"] = job.error
    return response


@router.get("/datasets/{dataset_id}/metrics", response_model=EvaluationMetrics)
async def get_metrics(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> EvaluationMetrics:
    """Get cached metrics for dataset"""
    try:
        logger.info(f"Getting metrics for dataset: {dataset_id}")
        
        cached_metrics = dataset_repo.get_cached_metrics(dataset_id)
        if not cached_metrics:
            raise HTTPException(status_code=404, detail="No cached metrics found. Run evaluation first.")
        
        return EvaluationMetrics(**cached_metrics)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get metrics: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/datasets/{dataset_id}/metrics")
async def clear_metrics_cache(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repository),
    current_user: dict = Depends(get_current_user)
) -> dict:
    """Clear cached metrics for dataset"""
    try:
        logger.info(f"Clearing metrics cache for dataset: {dataset_id}")
        
        success = dataset_repo.clear_metrics_cache(dataset_id)
        return {"message": "Metrics cache cleared", "success": success}
    except Exception as e:
        logger.error(f"Failed to clear metrics cache: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
