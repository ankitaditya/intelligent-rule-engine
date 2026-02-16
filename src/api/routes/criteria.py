"""
Routes - Criteria Management Endpoints

REST endpoints for criteria management and versioning.
Integrated with CosmosDB-backed CriteriaStore for persistent storage.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
import re
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from datetime import datetime

from src.api.exceptions import NotFoundError, ValidationError, ConflictError
from src.api.dependencies import get_criteria_store
from src.infra.criteria_store import CriteriaStore
from src.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


def _auto_embed_similarity_nodes(class_name: str, rule: Dict[str, Any]):
    """
    Extract similarity nodes from a rule tree and auto-generate embeddings.
    Runs in background — failures are logged but don't block the save.
    """
    try:
        from src.api.dependencies import get_cosmos_client
        from src.rule_engine.embedding import EmbeddingService
        from src.infra.embedding_store import EmbeddingStore
        from src.rule_engine.config import ConfigLoader

        # Collect all similarity configs from the rule tree
        sim_configs = []
        _collect_similarity_nodes(rule, sim_configs)

        if not sim_configs:
            return

        config_loader = ConfigLoader()
        settings = config_loader.load_settings()
        genai_cfg = settings.get("rule_engine", {}).get("genai", {})

        embedding_svc = EmbeddingService(
            api_key=genai_cfg.get("api_key", ""),
            api_base=genai_cfg.get("api_base"),
            model=genai_cfg.get("embedding_model", "text-embedding-3-large"),
        )
        embedding_store = EmbeddingStore(get_cosmos_client())

        # Delete old embeddings for this class, then store new ones
        embedding_store.delete_embeddings(class_name)

        for sim_cfg in sim_configs:
            texts_to_embed = []
            types = []

            for ref in (sim_cfg.get("reference_texts") or []):
                if ref and isinstance(ref, str):
                    texts_to_embed.append(ref)
                    types.append("reference_text")

            desc = sim_cfg.get("description")
            if desc and isinstance(desc, str):
                texts_to_embed.append(desc)
                types.append("description")

            if not texts_to_embed:
                continue

            vectors = embedding_svc.embed_batch(texts_to_embed)
            for text, vector, emb_type in zip(texts_to_embed, vectors, types):
                embedding_store.store_embedding(
                    class_name=class_name,
                    text=text,
                    vector=vector,
                    embedding_type=emb_type,
                )

        logger.info(
            "Auto-embedded %d texts for similarity nodes in '%s'",
            sum(len(sc.get("reference_texts") or []) + (1 if sc.get("description") else 0) for sc in sim_configs),
            class_name,
        )
    except Exception as e:
        logger.warning("Auto-embedding failed for '%s': %s", class_name, e)


def _collect_similarity_nodes(node: Any, result: list):
    """Recursively collect similarity config dicts from a rule tree."""
    if not isinstance(node, dict):
        return
    if "similarity" in node and isinstance(node["similarity"], dict):
        result.append(node["similarity"])
    if "left" in node:
        _collect_similarity_nodes(node["left"], result)
    if "right" in node:
        _collect_similarity_nodes(node["right"], result)


@router.get("/criteria")
async def get_all_criteria(
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    Get all active criteria rules as a consolidated list.

    Returns all available criteria classes with their active rules.
    Equivalent to calling GET /api/v1/criteria/{class_name} for all classes
    and aggregating the results.

    Response includes:
    - total_classes: Count of all available criteria classes
    - criteria: List of all criteria with class_name, rule, version_id, etc.
    - timestamp: When the criteria were retrieved
    """
    try:
        logger.info("Retrieving all active criteria classes")
        
        # Get list of all available classes
        all_classes = criteria_store.list_all_classes()
        
        if not all_classes:
            logger.info("No criteria classes found")
            return {
                "total_classes": 0,
                "criteria": [],
                "timestamp": datetime.now().isoformat(),
                "message": "No criteria classes available"
            }
        
        logger.info(f"Found {len(all_classes)} criteria classes")
        
        # Fetch active criteria for each class
        all_criteria = []
        failed_classes = []
        
        for class_name in all_classes:
            try:
                # Get metadata (includes active version info)
                metadata = criteria_store.get_criteria_metadata(class_name)
                if not metadata:
                    logger.warning(f"No metadata found for class: {class_name}")
                    failed_classes.append(class_name)
                    continue
                
                # Get the active criteria rule
                rule = criteria_store.get_criteria(class_name)
                if not rule:
                    logger.warning(f"No active criteria found for class: {class_name}")
                    failed_classes.append(class_name)
                    continue
                
                # Find active version info
                active_version = next(
                    (v for v in metadata["versions"] if v["version_id"] == metadata["active_version"]),
                    None
                )
                
                criteria_entry = {
                    "class_name": class_name,
                    "version_id": f"v{metadata['active_version']}",
                    "active": True,
                    "created_at": active_version["created_at"] if active_version else datetime.now().isoformat(),
                    "created_by": active_version["created_by"] if active_version else "system",
                    "description": active_version["description"] if active_version else "",
                    "rule": rule,
                }
                all_criteria.append(criteria_entry)
                
            except Exception as e:
                logger.exception(f"Failed to retrieve criteria for class {class_name}: {e}")
                failed_classes.append(class_name)
        
        response = {c['class_name']: c for c in all_criteria}
        
        if failed_classes:
            response["failed_class_names"] = failed_classes
            logger.warning(f"Failed to retrieve criteria for {len(failed_classes)} classes: {failed_classes}")
        
        return response
        
    except Exception as e:
        logger.exception(f"Failed to get all criteria: {e}")
        raise NotFoundError(f"Failed to retrieve criteria: {str(e)}")


@router.get("/criteria/{class_name}")
async def get_criteria(
    class_name: str,
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    Get active criteria for a classification class.

    Returns the currently active criteria rules for the specified class.
    """
    try:
        logger.info(f"Retrieving active criteria for class: {class_name}")

        # Get metadata (includes active version info)
        metadata = criteria_store.get_criteria_metadata(class_name)
        if not metadata:
            raise NotFoundError(f"Criteria not found for class: {class_name}")

        # Get the active criteria rule
        rule = criteria_store.get_criteria(class_name)
        if not rule:
            raise NotFoundError(f"Active criteria not found for class: {class_name}")

        active_version = next(
            (v for v in metadata["versions"] if v["version_id"] == metadata["active_version"]),
            None
        )

        return {
            "class_name": class_name,
            "version_id": f"v{metadata['active_version']}",
            "active": True,
            "created_at": active_version["created_at"] if active_version else datetime.now().isoformat(),
            "rule": rule,
            "rule_count": len(str(rule)),
        }

    except NotFoundError:
        raise
    except Exception as e:
        logger.exception(f"Failed to get criteria: {e}")
        raise NotFoundError(f"Criteria not found for class: {class_name}")


@router.get("/criteria/{class_name}/versions")
async def list_versions(
    class_name: str,
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    List all versions of criteria for a class.

    Returns list of all available versions with metadata.
    """
    try:
        logger.info(f"Listing criteria versions for class: {class_name}")

        metadata = criteria_store.get_criteria_metadata(class_name)
        if not metadata:
            raise NotFoundError(f"No criteria found for class: {class_name}")

        return {
            "class_name": class_name,
            "current_version": metadata["current_version"],
            "active_version": metadata["active_version"],
            "versions": [
                {
                    "version_id": f"v{v['version_id']}",
                    "created_at": v["created_at"],
                    "created_by": v["created_by"],
                    "description": v["description"],
                    "active": v["version_id"] == metadata["active_version"],
                    "status": v["status"],
                }
                for v in metadata["versions"]
            ],
        }

    except NotFoundError:
        raise
    except Exception as e:
        logger.exception(f"Failed to list versions: {e}")
        raise NotFoundError(f"No criteria found for class: {class_name}")


@router.get("/criteria/{class_name}/versions/{version_id}")
async def get_version(
    class_name: str,
    version_id: str,
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    Get specific criteria version.

    Returns criteria rules for the specified version.
    """
    try:
        logger.info(
            f"Retrieving criteria: class={class_name}, version={version_id}"
        )

        # Parse version_id (e.g., "v1" -> 1)
        try:
            version_num = int(version_id.lstrip("v"))
        except (ValueError, AttributeError):
            raise ValidationError(f"Invalid version format: {version_id}. Use 'v1', 'v2', etc.")

        rule = criteria_store.get_criteria(class_name, version_num)
        if not rule:
            raise NotFoundError(
                f"Criteria not found for class: {class_name}, "
                f"version: {version_id}"
            )

        metadata = criteria_store.get_criteria_metadata(class_name)
        version_info = next(
            (v for v in metadata["versions"] if v["version_id"] == version_num),
            None
        )

        return {
            "class_name": class_name,
            "version_id": version_id,
            "created_at": version_info["created_at"] if version_info else datetime.now().isoformat(),
            "created_by": version_info["created_by"] if version_info else "system",
            "description": version_info["description"] if version_info else "",
            "rule": rule,
        }

    except (ValidationError, NotFoundError):
        raise
    except Exception as e:
        logger.exception(f"Failed to get version: {e}")
        raise NotFoundError(
            f"Criteria not found for class: {class_name}, "
            f"version: {version_id}"
        )


@router.post("/criteria/{class_name}")
async def create_criteria(
    class_name: str,
    criteria: Dict,
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
):
    """
    Create or update criteria for a class.

    **Authentication:** Requires valid JWT token in Authorization header

    Creates a new version of criteria and sets it as active.
    
    Request body:
    {
        "rule": { "op": "AND", ... },  # Required
        "description": "string",        # Optional
        "created_by": "string",         # Optional (default: "api")
        "tags": ["string"],             # Optional
        "activate_as_version": 2        # Optional: specify which version to activate
    }
    """
    try:
        if not criteria:
            raise ValidationError("Criteria cannot be empty")

        if "rule" not in criteria:
            raise ValidationError("Criteria must contain 'rule' field")

        logger.info(f"Creating criteria for class: {class_name} by {current_user.email}")

        # Extract fields
        rule = criteria.get("rule")
        description = criteria.get("description", f"Updated criteria for {class_name}")
        
        success, message = criteria_store.save_criteria(
            class_name=class_name,
            rule=rule,
            created_by=criteria.get("created_by", "api"),
            description=description,
            tags=criteria.get("tags", []),
        )

        if not success:
            raise ValidationError(f"Failed to create criteria: {message}")

        # Auto-embed similarity nodes (non-blocking)
        try:
            _auto_embed_similarity_nodes(class_name, rule)
        except Exception as embed_err:
            logger.warning("Auto-embed after save failed: %s", embed_err)

        # Extract version number from message (e.g., "Criteria saved as version 2")
        version_num = message.split()[-1] if "version" in message else "1"

        return {
            "class_name": class_name,
            "version_id": f"v{version_num}",
            "created_at": datetime.now().isoformat(),
            "message": message,
            "active": True,
        }

    except (ValidationError, NotFoundError):
        raise
    except Exception as e:
        logger.exception(f"Failed to create criteria: {e}")
        raise ValidationError(f"Failed to create criteria: {str(e)}")


@router.delete("/criteria/{class_name}")
async def delete_criteria(
    class_name: str,
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
):
    """
    Delete all versions of criteria for a class.

    **Authentication:** Requires valid JWT token in Authorization header

    This operation cannot be undone. Use with caution.
    """
    try:
        logger.warning(f"Deleting all criteria for class: {class_name} by {current_user.email}")

        success, message = criteria_store.delete_criteria(class_name)
        
        if not success:
            raise NotFoundError(f"Criteria not found for class: {class_name}")

        # Clean up embeddings
        try:
            from src.api.dependencies import get_cosmos_client
            from src.infra.embedding_store import EmbeddingStore
            EmbeddingStore(get_cosmos_client()).delete_embeddings(class_name)
        except Exception as e:
            logger.warning("Failed to clean up embeddings for '%s': %s", class_name, e)

        return {
            "message": f"Criteria for class '{class_name}' deleted successfully",
            "details": message,
        }

    except NotFoundError:
        raise
    except Exception as e:
        logger.exception(f"Failed to delete criteria: {e}")
        raise NotFoundError(f"Criteria not found for class: {class_name}")


@router.post("/criteria/{old_class_name}/rename")
async def rename_criteria(
    old_class_name: str,
    rename_request: Dict,
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
):
    """
    Rename a criteria class.

    **Authentication:** Requires valid JWT token in Authorization header

    Request body:
    {
        "new_class_name": "new_category.new_issue_type"
    }

    Note: The class name format must be 'category.subcategory' with lowercase letters,
    numbers, and underscores only.
    """
    try:
        if not rename_request or "new_class_name" not in rename_request:
            raise ValidationError("Request must include 'new_class_name' field")

        new_class_name = rename_request.get("new_class_name", "").strip()

        if not new_class_name:
            raise ValidationError("new_class_name cannot be empty")

        logger.info(f"Renaming criteria: {old_class_name} -> {new_class_name} by {current_user.email}")

        success, message = criteria_store.rename_criteria(old_class_name, new_class_name)

        if not success:
            if "already exists" in message:
                raise ConflictError(message)
            elif "Invalid" in message or "format" in message:
                raise ValidationError(message)
            else:
                raise NotFoundError(message)
                
        # Handle embeddings: Delete old, create new
        try:
            from src.api.dependencies import get_cosmos_client
            from src.infra.embedding_store import EmbeddingStore
            
            store = EmbeddingStore(get_cosmos_client())
            store.delete_embeddings(old_class_name)
            
            # Fetch new rule to generate embeddings
            new_rule_data = criteria_store.get_criteria(new_class_name)
            if new_rule_data:
                _auto_embed_similarity_nodes(new_class_name, new_rule_data)
                
        except Exception as embed_err:
            logger.warning("Embedding update after rename failed: %s", embed_err)

        return {
            "success": True,
            "old_class_name": old_class_name,
            "new_class_name": new_class_name,
            "message": message,
            "renamed_at": datetime.now().isoformat(),
        }

    except (ValidationError, NotFoundError, ConflictError):
        raise
    except Exception as e:
        logger.exception(f"Failed to rename criteria: {e}")
        raise ValidationError(f"Failed to rename criteria: {str(e)}")




@router.delete("/criteria/{class_name}/versions/{version_id}")
async def delete_version(
    class_name: str,
    version_id: str,
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
):
    """
    Delete a specific version of criteria.

    **Authentication:** Requires valid JWT token in Authorization header

    If this is the last version, the entire criteria class is deleted.
    If the deleted version was active, the latest remaining version is activated.
    """
    try:
        logger.warning(
            f"Deleting criteria version: class={class_name}, "
            f"version={version_id} by {current_user.email}"
        )

        try:
            version_num = int(version_id.lstrip("v"))
        except (ValueError, AttributeError):
            raise ValidationError(f"Invalid version format: {version_id}. Use 'v1', 'v2', etc.")

        success, message = criteria_store.delete_version(class_name, version_num)

        if not success:
            raise NotFoundError(
                f"Version not found: class={class_name}, version={version_id}"
            )

        return {
            "class_name": class_name,
            "version_id": version_id,
            "deleted_at": datetime.now().isoformat(),
            "message": message,
        }

    except (ValidationError, NotFoundError):
        raise
    except Exception as e:
        logger.exception(f"Failed to delete version: {e}")
        raise NotFoundError(
            f"Version not found: class={class_name}, version={version_id}"
        )


@router.post("/criteria/{class_name}/versions/{version_id}/activate")
async def activate_version(
    class_name: str,
    version_id: str,
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
):
    """
    Activate a specific criteria version.

    **Authentication:** Requires valid JWT token in Authorization header

    Switches all evaluations to use this version going forward.
    """
    try:
        logger.info(
            f"Activating criteria version: class={class_name}, "
            f"version={version_id} by {current_user.email}"
        )

        # Parse version_id (e.g., "v1" -> 1)
        try:
            version_num = int(version_id.lstrip("v"))
        except (ValueError, AttributeError):
            raise ValidationError(f"Invalid version format: {version_id}. Use 'v1', 'v2', etc.")

        success, message = criteria_store.activate_version(class_name, version_num)
        
        if not success:
            raise NotFoundError(
                f"Criteria not found for class: {class_name}, "
                f"version: {version_id}"
            )

        return {
            "class_name": class_name,
            "version_id": version_id,
            "activated_at": datetime.now().isoformat(),
            "message": message,
        }

    except (ValidationError, NotFoundError):
        raise
    except Exception as e:
        logger.exception(f"Failed to activate version: {e}")
        raise NotFoundError(
            f"Criteria not found for class: {class_name}, "
            f"version: {version_id}"
        )


@router.get("/criteria/all/tree", tags=["Criteria"])
async def get_criteria_tree(
    current_user = Depends(get_current_user),
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    Get hierarchical tree of all criteria classes and their versions.
    
    Returns a tree structure with class names as keys and versions as sub-nodes,
    including status badges (Active, Inactive, Draft).
    
    Response format:
    {
        "classes": [
            {
                "class_name": "disputes_chargebacks.vcc_overcharge",
                "versions": [
                    {
                        "version_id": "v1",
                        "status": "Draft",
                        "active": false,
                        "created_at": "...",
                        "created_by": "..."
                    },
                    {
                        "version_id": "v2",
                        "status": "Active",
                        "active": true,
                        "created_at": "...",
                        "created_by": "..."
                    }
                ]
            }
        ],
        "total_classes": 1,
        "timestamp": "..."
    }
    """
    try:
        logger.info("Building criteria tree with versions and status badges")
        
        # Get all available classes
        all_classes = criteria_store.list_all_classes()
        
        if not all_classes:
            logger.info("No criteria classes found")
            return {
                "classes": [],
                "total_classes": 0,
                "timestamp": datetime.now().isoformat(),
            }
        
        classes_tree = []
        
        for class_name in all_classes:
            try:
                metadata = criteria_store.get_criteria_metadata(class_name)
                if not metadata:
                    logger.warning(f"No metadata for class: {class_name}")
                    continue
                
                versions = []
                for v in metadata.get("versions", []):
                    version_status = "Active" if v["version_id"] == metadata["active_version"] else "Inactive"
                    if v.get("status") == "draft":
                        version_status = "Draft"
                    
                    versions.append({
                        "version_id": f"v{v['version_id']}",
                        "status": version_status,
                        "active": v["version_id"] == metadata["active_version"],
                        "created_at": v["created_at"],
                        "created_by": v["created_by"],
                        "description": v.get("description", ""),
                    })
                
                classes_tree.append({
                    "class_name": class_name,
                    "versions": sorted(versions, key=lambda x: x["version_id"], reverse=True),
                })
                
            except Exception as e:
                logger.exception(f"Failed to build tree for class {class_name}: {e}")
                continue
        
        return {
            "classes": classes_tree,
            "total_classes": len(classes_tree),
            "timestamp": datetime.now().isoformat(),
        }
        
    except Exception as e:
        logger.exception(f"Failed to get criteria tree: {e}")
        raise NotFoundError(f"Failed to retrieve criteria tree: {str(e)}")


@router.get("/criteria/{class_name}/versions/{version_id}/rule", tags=["Criteria"])
async def get_rule_only(
    class_name: str,
    version_id: str,
    criteria_store = Depends(get_criteria_store)
) -> Dict[str, Any]:
    """
    Get only the rule JSON for a specific criteria version (no metadata).
    
    Returns just the rule tree without metadata, useful for rule-builder UI.
    
    Response format:
    {
        "class_name": "disputes_chargebacks.vcc_overcharge",
        "version_id": "v1",
        "rule": { "op": "AND", ... }
    }
    """
    try:
        logger.info(f"Retrieving rule: class={class_name}, version={version_id}")
        
        # Parse version_id (e.g., "v1" -> 1)
        try:
            version_num = int(version_id.lstrip("v"))
        except (ValueError, AttributeError):
            raise ValidationError(f"Invalid version format: {version_id}. Use 'v1', 'v2', etc.")
        
        rule = criteria_store.get_criteria(class_name, version_num)
        if not rule:
            raise NotFoundError(
                f"Rule not found for class: {class_name}, version: {version_id}"
            )
        
        return {
            "class_name": class_name,
            "version_id": version_id,
            "rule": rule,
        }
        
    except (ValidationError, NotFoundError):
        raise
    except Exception as e:
        logger.exception(f"Failed to get rule: {e}")
        raise NotFoundError(f"Rule not found for class: {class_name}, version: {version_id}")


@router.post("/criteria/{class_name}/rule-preview", tags=["Criteria"])
async def preview_rule(
    class_name: str,
    criteria: Dict,
    current_user = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Validate and preview a rule before saving.

    **Authentication:** Requires valid JWT token in Authorization header
    
    Returns validation status and any errors found in the rule structure.
    
    Request body: {"rule": {...}, "text": "optional test text"}
    Response: {"valid": true, "errors": [], "preview": {...}}
    """
    try:
        if not criteria:
            raise ValidationError("Criteria cannot be empty")
        
        if "rule" not in criteria:
            raise ValidationError("Criteria must contain 'rule' field")
        
        rule = criteria.get("rule")
        test_text = criteria.get("text", "")
        
        logger.info(f"Previewing rule for class: {class_name} by {current_user.email}")
        
        # Validate rule structure
        errors = _validate_rule_structure(rule)
        
        if errors:
            return {
                "class_name": class_name,
                "valid": False,
                "errors": errors,
                "preview": None,
            }
        
        # If test text provided, do a trial evaluation
        preview_result = None
        if test_text:
            try:
                from src.api.routes.evaluate import get_engine
                engine = get_engine()
                preview_result = engine._evaluate_rule(test_text, rule)
            except Exception as e:
                logger.warning(f"Trial evaluation failed: {e}")
                preview_result = {"error": str(e)}
        
        return {
            "class_name": class_name,
            "valid": True,
            "errors": [],
            "preview": preview_result if test_text else None,
        }
        
    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Failed to preview rule: {e}")
        raise ValidationError(f"Rule preview failed: {str(e)}")


@router.post("/evaluate/with-criteria", tags=["Evaluation"])
async def evaluate_with_criteria(
    request: Dict[str, Any],
    current_user = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Evaluate text against specific or all criteria.

    **Authentication:** Requires valid JWT token in Authorization header
    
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
                "confidence": 0.95,
                "rule_results": {...}
            }
        ],
        "timestamp": "..."
    }
    """
    try:
        from src.api.routes.evaluate import get_engine
        
        text = request.get("text", "").strip()
        class_name = request.get("class_name")
        version_id = request.get("version_id")
        evaluate_all = request.get("evaluate_all", False)
        
        if not text:
            raise ValidationError("Text field is required")
        
        logger.info(f"Evaluating with criteria: class={class_name}, evaluate_all={evaluate_all} by {current_user.email}")
        
        engine = get_engine()
        
        if evaluate_all or not class_name:
            # Evaluate all criteria
            result = engine.evaluate_rules(text, investigation=False)
            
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
            # Evaluate specific class
            result = engine.evaluate_rules(
                text,
                investigation=False,
                class_name=class_name,
                version_id=int(version_id.lstrip("v")) if version_id else None,
            )
            
            if "error" in result:
                raise ValidationError(result["error"])
            
            return {
                "text_preview": text[:100] + "..." if len(text) > 100 else text,
                "class_name": class_name,
                "version_id": version_id,
                "matched": result.get("matched_category") == class_name,
                "final_decision": result.get("final_decision"),
                "rule_results": result.get("rule_results", {}),
                "timestamp": datetime.now().isoformat(),
            }
        
    except ValidationError:
        raise
    except Exception as e:
        logger.exception(f"Evaluation with criteria failed: {e}")
        raise ValidationError(f"Evaluation failed: {str(e)}")


def _validate_rule_structure(rule: Any, depth: int = 0) -> List[str]:
    """
    Recursively validate rule structure.
    
    Returns list of validation errors (empty if valid).
    """
    errors = []
    max_depth = 10
    
    if depth > max_depth:
        errors.append(f"Rule nesting exceeds maximum depth ({max_depth})")
        return errors
    
    if not isinstance(rule, dict):
        errors.append(f"Rule must be a dict, got {type(rule)}")
        return errors
    
    # Check for operator (AND/OR/NOT)
    if "op" in rule:
        op = rule.get("op")
        if op not in ["AND", "OR", "NOT"]:
            errors.append(f"Invalid operator: {op}. Use 'AND', 'OR', or 'NOT'")
        
        if "left" not in rule:
            errors.append("Operator rule must have 'left' node")
        else:
            errors.extend(_validate_rule_structure(rule["left"], depth + 1))
        
        # NOT is unary — only requires left child
        if op != "NOT":
            if "right" not in rule:
                errors.append("Operator rule must have 'right' node")
            else:
                errors.extend(_validate_rule_structure(rule["right"], depth + 1))
    
    # Check for leaf nodes
    leaf_types = ["keyword", "regex", "genai", "semantic", "similarity"]
    leaf_count = sum(1 for k in rule.keys() if k in leaf_types)
    
    if "op" not in rule and leaf_count == 0:
        errors.append(f"Rule must contain operator or leaf node ({', '.join(leaf_types)})")
    
    if "op" not in rule and leaf_count > 1:
        errors.append(f"Leaf rule cannot have multiple types: {[k for k in rule.keys() if k in leaf_types]}")
    
    # Validate specific leaf types
    if "keyword" in rule:
        if not isinstance(rule["keyword"], str):
            errors.append("'keyword' must be a string")
    
    if "regex" in rule:
        if not isinstance(rule["regex"], str):
            errors.append("'regex' must be a string")
        else:
            try:
                import re
                re.compile(rule["regex"])
            except re.error as e:
                errors.append(f"Invalid regex pattern: {e}")
    
    if "genai" in rule:
        if not isinstance(rule["genai"], dict):
            errors.append("'genai' must be a dict with model, query, etc.")
        elif "query" not in rule["genai"]:
            errors.append("'genai' rule must have 'query' field")
    
    if "semantic" in rule:
        if not isinstance(rule["semantic"], dict):
            errors.append("'semantic' must be a dict with strategy, etc.")
    
    if "similarity" in rule:
        if not isinstance(rule["similarity"], dict):
            errors.append("'similarity' must be a dict with threshold, reference_texts, or description")
        else:
            sim = rule["similarity"]
            if "threshold" in sim and not isinstance(sim["threshold"], (int, float)):
                errors.append("'similarity.threshold' must be a number")
            if "reference_texts" in sim and not isinstance(sim["reference_texts"], list):
                errors.append("'similarity.reference_texts' must be a list")
    
    return errors

