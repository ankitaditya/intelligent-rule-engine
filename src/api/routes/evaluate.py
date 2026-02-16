"""
Routes - Evaluation Endpoints

REST endpoints for rule evaluation and batch processing.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
import uuid
import asyncio
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, BackgroundTasks, Depends
from datetime import datetime

from src.rule_engine.engine import Engine
from src.models.investigation_schema import InvestigationRequest, EvaluationResult
from src.api.exceptions import ValidationError, EvaluationError
from src.api.dependencies import get_criteria_store
from src.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize engine (singleton)
_engine_instance: Optional[Engine] = None
EVAL_TIMEOUT_SECONDS = 25


def get_engine() -> Engine:
    """Get or create engine instance"""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = Engine(get_criteria_store())
        logger.info("Engine initialized")
    return _engine_instance


# Batch job tracking (in-memory, can be upgraded to database)
_batch_jobs: Dict[str, Dict[str, Any]] = {}


@router.post("/evaluate", response_model=EvaluationResult)
async def evaluate(request: InvestigationRequest, current_user = Depends(get_current_user)) -> EvaluationResult:
    """
    Evaluate text against rules.

    **Authentication:** Requires valid JWT token in Authorization header

    - **text**: Input text to evaluate (required)
    - **class_name**: Classification class for CriteriaStore lookup (optional)
    - **version_id**: Specific criteria version (optional)
    - **investigation**: Include detailed investigation output (default: false)

    Returns evaluation result with matched category and confidence scores.
    """
    try:
        logger.info(
            f"Evaluating text for {current_user.email} (length: {len(request.text)}, "
            f"class: {request.class_name}, investigation: {request.investigation})"
        )

        engine = get_engine()

        # Evaluate rules with timeout to avoid hangs
        results = await asyncio.wait_for(
            asyncio.to_thread(
                engine.evaluate_rules,
                request.text,
                request.class_name,
                request.version_id,
                request.investigation,
            ),
            timeout=EVAL_TIMEOUT_SECONDS,
        )

        # Handle errors from engine
        if "error" in results:
            raise EvaluationError(results["error"])

        # Build response
        response = EvaluationResult(
            matched_category=results.get("matched_category"),
            final_decision=results.get("final_decision"),
            rule_results=results.get("rule_results", {}),
            investigation=results.get("investigation"),
            used_version=request.version_id,
        )

        logger.info(
            f"Evaluation complete: matched={response.matched_category}, "
            f"decision={response.final_decision}"
        )

        return response

    except EvaluationError:
        raise
    except Exception as e:
        logger.exception(f"Evaluation failed: {e}")
        raise EvaluationError(f"Evaluation failed: {str(e)}")


@router.post("/batch-evaluate")
async def batch_evaluate(
    requests: List[InvestigationRequest], 
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Start batch evaluation job (async).

    **Authentication:** Requires valid JWT token in Authorization header

    Returns job ID for status checking.
    """
    try:
        if not requests:
            raise ValidationError("At least one request required")

        if len(requests) > 1000:
            raise ValidationError("Maximum 1000 requests per batch")

        # Create job
        job_id = str(uuid.uuid4())
        _batch_jobs[job_id] = {
            "status": "queued",
            "total": len(requests),
            "completed": 0,
            "results": [],
            "errors": [],
            "started_at": datetime.now(),
            "completed_at": None,
        }

        logger.info(f"Batch job created by {current_user.email}: {job_id} ({len(requests)} requests)")

        # Schedule background processing
        background_tasks.add_task(
            _process_batch,
            job_id=job_id,
            requests=requests,
        )

        return {
            "job_id": job_id,
            "status": "queued",
            "total": len(requests),
            "completed": 0,
        }

    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Batch evaluation failed: {e}")
        raise EvaluationError(f"Batch evaluation failed: {str(e)}")


@router.get("/batch-evaluate/{job_id}")
async def batch_status(job_id: str) -> Dict[str, Any]:
    """Get batch job status"""
    if job_id not in _batch_jobs:
        raise ValidationError(f"Job {job_id} not found")

    job = _batch_jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "total": job["total"],
        "completed": job["completed"],
        "started_at": job["started_at"].isoformat(),
        "completed_at": job["completed_at"].isoformat()
        if job["completed_at"]
        else None,
    }


@router.get("/batch-evaluate/{job_id}/results")
async def batch_results(job_id: str) -> Dict[str, Any]:
    """Get batch results"""
    if job_id not in _batch_jobs:
        raise ValidationError(f"Job {job_id} not found")

    job = _batch_jobs[job_id]

    if job["status"] not in ["completed", "failed"]:
        raise ValidationError(f"Job {job_id} still processing")

    return {
        "job_id": job_id,
        "status": job["status"],
        "results": job["results"],
        "errors": job["errors"],
    }


async def _process_batch(job_id: str, requests: List[InvestigationRequest]):
    """Process batch job in background"""
    try:
        logger.info(f"Processing batch job: {job_id}")
        _batch_jobs[job_id]["status"] = "processing"

        engine = get_engine()
        results = []
        errors = []

        for index, request in enumerate(requests):
            try:
                result = engine.evaluate_rules(
                    text=request.text,
                    class_name=request.class_name,
                    version_id=request.version_id,
                    investigation=request.investigation,
                )

                if "error" not in result:
                    results.append({"text_index": index, "result": result})

            except Exception as e:
                logger.exception(f"Error processing request {index}: {e}")
                errors.append(
                    {
                        "text_index": index,
                        "error": str(e),
                    }
                )

            # Update progress
            _batch_jobs[job_id]["completed"] += 1

        # Mark as complete
        _batch_jobs[job_id]["status"] = "completed"
        _batch_jobs[job_id]["results"] = results
        _batch_jobs[job_id]["errors"] = errors
        _batch_jobs[job_id]["completed_at"] = datetime.now()

        logger.info(
            f"Batch job {job_id} complete: "
            f"{len(results)} succeeded, {len(errors)} failed"
        )

    except Exception as e:
        logger.exception(f"Batch processing failed for job {job_id}: {e}")
        _batch_jobs[job_id]["status"] = "failed"
        _batch_jobs[job_id]["errors"] = [{"error": str(e)}]
        _batch_jobs[job_id]["completed_at"] = datetime.now()


@router.post("/evaluate/with-criteria", tags=["Evaluation"])
async def evaluate_with_criteria(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate text against specific or all criteria.
    
    Request body:
    {
        "text": "email text to evaluate",
        "class_name": "optional - specific class to evaluate",
        "version_id": "optional - specific version",
        "evaluate_all": "boolean - if true, evaluate all criteria (default: false)"
    }
    
    Response:
    {
        "results": [
            {
                "class_name": "...",
                "matched": true/false,
                "rule_results": {...}
            }
        ],
        "timestamp": "..."
    }
    """
    try:
        text = request.get("text", "").strip()
        class_name = request.get("class_name")
        version_id = request.get("version_id")
        evaluate_all = request.get("evaluate_all", False)
        
        if not text:
            raise ValidationError("Text field is required")
        
        logger.info(f"Evaluating with criteria: class={class_name}, evaluate_all={evaluate_all}")
        
        engine = get_engine()
        
        if evaluate_all or not class_name:
            # Evaluate all criteria with timeout
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    engine.evaluate_rules,
                    text,
                    None,
                    None,
                    False,
                ),
                timeout=EVAL_TIMEOUT_SECONDS,
            )
            
            # Format results as list
            results = []
            for category_name, rule_results in result.get("rule_results", {}).items():
                results.append({
                    "class_name": category_name,
                    "matched": category_name == result.get("matched_category"),
                    "rule_results": rule_results,
                })
            
            return {
                "text_preview": text[:100] + "..." if len(text) > 100 else text,
                "evaluate_all": True,
                "results": results,
                "timestamp": datetime.now().isoformat(),
            }
        else:
            # Evaluate specific class with timeout
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    engine.evaluate_rules,
                    text,
                    class_name,
                    int(version_id.lstrip("v")) if version_id else None,
                    False,
                ),
                timeout=EVAL_TIMEOUT_SECONDS,
            )
            
            if "error" in result:
                raise EvaluationError(result["error"])
            
            return {
                "text_preview": text[:100] + "..." if len(text) > 100 else text,
                "class_name": class_name,
                "version_id": version_id,
                "matched": result.get("matched_category") == class_name,
                "final_decision": result.get("final_decision"),
                "rule_results": result.get("rule_results", {}),
                "timestamp": datetime.now().isoformat(),
            }
        
    except (ValidationError, EvaluationError):
        raise
    except Exception as e:
        logger.exception(f"Evaluation with criteria failed: {e}")
        raise EvaluationError(f"Evaluation failed: {str(e)}")


def _convert_json_to_text(data: dict) -> str:
    """
    Convert JSON object to text format for evaluation
    
    Input: {"invoice_number": "INV-001", "amount": "1000"}
    Output: "invoice_number:INV-001\namount:1000"
    
    Args:
        data: Dictionary to convert
        
    Returns:
        Text representation with key:value pairs separated by newlines
    """
    if not isinstance(data, dict):
        return str(data)
    
    lines = []
    for key, value in data.items():
        # Skip 'text' field if present (already handled)
        if key.lower() == "text":
            continue
        # Convert value to string
        value_str = str(value) if value is not None else ""
        lines.append(f"{key}:{value_str}")
    
    return "\n".join(lines) if lines else ""


@router.post("/evaluate/rule/{rule_id}", tags=["Evaluation"])
async def evaluate_with_rule_set(rule_id: str, request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate text/JSON against a published rule set.
    
    **Path parameters:**
    - rule_id: UUID of the published rule set
    
    **Request body:**
    - text: "email text to evaluate" (optional)
    - Any other fields treated as JSON to convert to "key:value\\nkey2:value2" format
    
    **Response:**
    ```json
    {
        "rule_set_id": "550e8400-e29b-41d4-a716-446655440000",
        "text_preview": "We have a VCC overcharge...",
        "text_converted": false,
        "results": [
            {
                "class_name": "disputes_chargebacks.vcc_overcharge",
                "matched": true,
                "rule_results": {...}
            },
            {
                "class_name": "invoice_payment_processing.payment_status_query",
                "matched": false,
                "rule_results": {...}
            }
        ],
        "evaluated_at": "2026-02-13T11:23:00Z",
        "matched_count": 1,
        "total_count": 2
    }
    ```
    """
    try:
        # Import here to avoid circular imports
        from src.infra.rule_set_repository import RuleSetRepository
        from src.api.dependencies import get_cosmos_client
        
        # Get the rule set
        rule_set_repo = RuleSetRepository(get_cosmos_client())
        rule_set = rule_set_repo.get_by_id(rule_id)
        
        if not rule_set:
            raise ValidationError(f"Rule set not found: {rule_id}")
        
        # Extract text or convert from JSON
        text = request.get("text", "").strip()
        text_converted = False
        
        if not text:
            # Try to convert from JSON
            json_data = {k: v for k, v in request.items() if k != "text"}
            if json_data:
                text = _convert_json_to_text(json_data)
                text_converted = True
        
        if not text:
            raise ValidationError("Either 'text' field or JSON data required")
        
        logger.info(
            f"Evaluating rule set {rule_id} ({len(rule_set.class_names)} classes), "
            f"text_converted={text_converted}"
        )
        
        engine = get_engine()
        
        # Evaluate against each class in the rule set
        results = []
        matched_count = 0
        
        for class_name in rule_set.class_names:
            try:
                # Evaluate for this specific class
                evaluation_result = engine.evaluate_rules(
                    text=text,
                    class_name=class_name,
                    investigation=request.get("investigation", False),
                )
                
                matched = evaluation_result.get("matched_category") == class_name
                if matched:
                    matched_count += 1
                
                results.append({
                    "class_name": class_name,
                    "matched": matched,
                    "rule_results": evaluation_result.get("rule_results", {}),
                    "investigation": evaluation_result.get("investigation"),
                })
                
            except Exception as e:
                logger.warning(f"Error evaluating class {class_name}: {e}")
                results.append({
                    "class_name": class_name,
                    "matched": False,
                    "rule_results": {"error": str(e)},
                    "investigation": None,
                })
        
        # Sort results: matched first, then alphabetically
        results.sort(key=lambda x: (not x["matched"], x["class_name"]))
        
        return {
            "rule_set_id": rule_id,
            "text_preview": text[:100] + "..." if len(text) > 100 else text,
            "text_converted": text_converted,
            "results": results,
            "evaluated_at": datetime.now().isoformat(),
            "matched_count": matched_count,
            "total_count": len(rule_set.class_names),
        }
        
    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Rule set evaluation failed: {e}")
        raise EvaluationError(f"Rule set evaluation failed: {str(e)}")
