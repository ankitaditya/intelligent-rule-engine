"""
Routes - Rule Set Management Endpoints

REST endpoints for publishing and managing rule sets.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from src.infra.rule_set_repository import RuleSetRepository
from src.models.rule_set_schema import RuleSetCreate, RuleSetResponse, RuleSetListResponse
from src.api.exceptions import ValidationError
from src.api.dependencies import get_criteria_store, get_cosmos_client
from src.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Repository instance (lazy loaded)
_rule_set_repo: RuleSetRepository = None


def get_rule_set_repository() -> RuleSetRepository:
    """Get or create rule set repository"""
    global _rule_set_repo
    if _rule_set_repo is None:
        cosmos_client = get_cosmos_client()
        _rule_set_repo = RuleSetRepository(cosmos_client)
        logger.info("Rule set repository initialized")
    return _rule_set_repo


@router.post("/rule-sets/publish", response_model=RuleSetResponse, tags=["Rule Sets"])
async def publish_rule_set(
    request: RuleSetCreate,
    current_user=Depends(get_current_user)
) -> RuleSetResponse:
    """
    Publish a new rule set from selected classes.

    **Authentication:** Requires valid JWT token in Authorization header

    **Request body:**
    ```json
    {
        "name": "VCC & Payment Checks",
        "class_names": [
            "disputes_chargebacks.vcc_overcharge",
            "invoice_payment_processing.payment_status_query"
        ],
        "description": "Optional description of the rule set"
    }
    ```

    **Response:**
    ```json
    {
        "rule_id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "VCC & Payment Checks",
        "class_names": [...],
        "created_by": "user@example.com",
        "created_at": "2026-02-13T11:22:36Z",
        "description": "...",
        "class_count": 2
    }
    ```

    **Validation:**
    - name: 1-255 characters (required)
    - class_names: At least 1 class (required)
    - All class names must exist in criteria store

    **Errors:**
    - 400: Invalid class name or missing fields
    - 401: Unauthorized
    - 404: Class not found
    """
    try:
        # Validate name
        if not request.name or len(request.name.strip()) == 0:
            raise ValidationError("Rule set name is required")

        if len(request.name) > 255:
            raise ValidationError("Rule set name must be 255 characters or less")

        # Validate class names
        if not request.class_names or len(request.class_names) == 0:
            raise ValidationError("At least one class name is required")

        # Verify all class names exist in criteria store
        criteria_store = get_criteria_store()
        all_classes = criteria_store.list_all_classes()

        for class_name in request.class_names:
            if class_name not in all_classes:
                raise ValidationError(f"Class not found: {class_name}")

        # Check for duplicates
        if len(request.class_names) != len(set(request.class_names)):
            raise ValidationError("Duplicate class names in request")

        # Create rule set
        repo = get_rule_set_repository()
        result = repo.create(request, created_by=current_user.email)

        logger.info(
            f"Rule set published by {current_user.email}: {result.rule_id} "
            f"({result.class_count} classes)"
        )

        return result

    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to publish rule set: {e}")
        raise ValidationError(f"Failed to publish rule set: {str(e)}")


@router.get("/rule-sets", response_model=RuleSetListResponse, tags=["Rule Sets"])
async def list_rule_sets(
    current_user=Depends(get_current_user)
) -> RuleSetListResponse:
    """
    List all rule sets created by the current user.

    **Authentication:** Requires valid JWT token in Authorization header

    **Response:**
    ```json
    {
        "rule_sets": [
            {
                "rule_id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "VCC & Payment Checks",
                ...
            }
        ],
        "total": 1
    }
    ```
    """
    try:
        repo = get_rule_set_repository()
        rule_sets = repo.list_by_user(current_user.email)

        logger.info(f"Retrieved {len(rule_sets)} rule sets for user {current_user.email}")

        return RuleSetListResponse(
            rule_sets=rule_sets,
            total=len(rule_sets)
        )

    except Exception as e:
        logger.exception(f"Failed to list rule sets: {e}")
        raise ValidationError(f"Failed to list rule sets: {str(e)}")


@router.get("/rule-sets/{rule_id}", response_model=RuleSetResponse, tags=["Rule Sets"])
async def get_rule_set(
    rule_id: str,
    current_user=Depends(get_current_user)
) -> RuleSetResponse:
    """
    Get a specific rule set by ID.

    **Authentication:** Requires valid JWT token in Authorization header

    **Path parameters:**
    - rule_id: UUID of the rule set

    **Response:** RuleSetResponse object

    **Errors:**
    - 404: Rule set not found
    """
    try:
        repo = get_rule_set_repository()
        rule_set = repo.get_by_id(rule_id)

        if not rule_set:
            raise ValidationError(f"Rule set not found: {rule_id}")

        logger.info(f"Retrieved rule set {rule_id} by {current_user.email}")

        return rule_set

    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to get rule set {rule_id}: {e}")
        raise ValidationError(f"Failed to get rule set: {str(e)}")


@router.delete("/rule-sets/{rule_id}", tags=["Rule Sets"])
async def delete_rule_set(
    rule_id: str,
    current_user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Delete a rule set (only creator can delete).

    **Authentication:** Requires valid JWT token in Authorization header

    **Path parameters:**
    - rule_id: UUID of the rule set

    **Response:**
    ```json
    {
        "success": true,
        "message": "Rule set deleted"
    }
    ```

    **Errors:**
    - 403: Not authorized to delete
    - 404: Rule set not found
    """
    try:
        repo = get_rule_set_repository()
        repo.delete(rule_id, current_user.email)

        logger.info(f"Rule set deleted by {current_user.email}: {rule_id}")

        return {
            "success": True,
            "message": "Rule set deleted"
        }

    except PermissionError:
        raise ValidationError("Only the creator can delete a rule set")
    except Exception as e:
        logger.exception(f"Failed to delete rule set {rule_id}: {e}")
        raise ValidationError(f"Failed to delete rule set: {str(e)}")
