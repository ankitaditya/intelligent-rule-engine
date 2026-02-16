"""
Criteria Store

Manages rule criteria with versioning, caching, and rollback capabilities.
Stores all versions in CosmosDB with atomic operations.

Schema:
{
    "id": "class_name|version",
    "class_name": "disputes_chargebacks.vcc_overcharge",
    "current_version": 2,
    "active_version": 2,
    "versions": [
        {
            "version_id": 1,
            "rule": {...},
            "created_at": "2024-01-01T10:00:00Z",
            "created_by": "user@example.com",
            "description": "Initial version",
            "status": "archived"
        },
        {
            "version_id": 2,
            "rule": {...},
            "created_at": "2024-02-01T10:00:00Z",
            "created_by": "user@example.com",
            "description": "Fixed regex pattern",
            "status": "active"
        }
    ],
    "metadata": {
        "accuracy": 0.92,
        "total_evaluations": 1500,
        "last_modified": "2024-02-01T10:00:00Z",
        "tags": ["important"]
    }
}

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json

from src.infra.cosmos_client import CosmosDBClient


logger = logging.getLogger(__name__)

CRITERIA_CONTAINER = "criteria-store"


class CriteriaStore:
    """
    Manages rule criteria with full versioning support.
    - Load by class_name (latest active version)
    - Load specific version by version_id
    - Save new version (append to history)
    - Rollback to previous version
    - Activate/archive versions
    """

    def __init__(self, cosmos_client: CosmosDBClient, cache_enabled: bool = True):
        """
        Initialize criteria store.

        Args:
            cosmos_client: CosmosDBClient instance
            cache_enabled: Enable in-memory caching
        """
        self.cosmos = cosmos_client
        self.cache_enabled = cache_enabled
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._setup_container()

    def _setup_container(self):
        """Setup criteria container with proper schema."""
        self.cosmos.create_container_if_not_exists(
            container_name=CRITERIA_CONTAINER,
            partition_key_path="/class_name",
            throughput=400,
        )
        logger.info("Criteria container ready")

    def _get_cache_key(self, class_name: str, version_id: Optional[int] = None) -> str:
        """Generate cache key for criteria."""
        if version_id is None:
            return f"{class_name}:latest"
        return f"{class_name}:v{version_id}"

    def _invalidate_cache(self, class_name: str):
        """Invalidate all cached entries for a class."""
        if not self.cache_enabled:
            return
        keys_to_delete = [k for k in self._cache.keys() if k.startswith(class_name)]
        for key in keys_to_delete:
            del self._cache[key]
        logger.debug(f"Invalidated cache for {class_name}")

    def get_criteria(
        self, class_name: str, version_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get criteria by class name and optional version.

        Args:
            class_name: Criteria class name (e.g., 'disputes_chargebacks.vcc_overcharge')
            version_id: Optional specific version. If None, returns active version.

        Returns:
            Criteria rule dict, or None if not found
        """
        cache_key = self._get_cache_key(class_name, version_id)

        if self.cache_enabled and cache_key in self._cache:
            logger.debug(f"Cache hit for {cache_key}")
            return self._cache[cache_key]

        # Load from CosmosDB
        doc = self.cosmos.read_item(
            container_name=CRITERIA_CONTAINER,
            item_id=class_name,
            partition_key=class_name,
        )
        if not doc:
            logger.warning(f"Criteria not found for class: {class_name}")
            return None

        # Find the requested version
        if version_id is None:
            version_id = doc.get("active_version")

        rule = None
        for v in doc.get("versions", []):
            if v.get("version_id") == version_id:
                rule = v.get("rule")
                break

        if rule and self.cache_enabled:
            self._cache[cache_key] = rule

        return rule

    def get_criteria_metadata(self, class_name: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a criteria class (without the rule).

        Returns:
            Metadata dict with versions list, active_version, etc.
        """
        doc = self.cosmos.read_item(
            container_name=CRITERIA_CONTAINER,
            item_id=class_name,
            partition_key=class_name,
        )

        if not doc:
            return None

        return {
            "class_name": doc.get("class_name"),
            "current_version": doc.get("current_version"),
            "active_version": doc.get("active_version"),
            "metadata": doc.get("metadata"),
            "versions": [
                {
                    "version_id": v.get("version_id"),
                    "created_at": v.get("created_at"),
                    "created_by": v.get("created_by"),
                    "description": v.get("description"),
                    "status": v.get("status"),
                }
                for v in doc.get("versions", [])
            ],
        }

    def save_criteria(
        self,
        class_name: str,
        rule: Dict[str, Any],
        created_by: str,
        description: str = "",
        tags: Optional[List[str]] = None,
    ) -> Tuple[bool, str]:
        """
        Save a new version of criteria.

        Args:
            class_name: Criteria class name
            rule: Rule definition dict
            created_by: User ID who created this version
            description: Version description
            tags: Optional list of tags

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Load existing document or create new
            doc = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=class_name,
                partition_key=class_name,
            )

            if doc is None:
                # New criteria class
                doc = {
                    "id": class_name,
                    "class_name": class_name,
                    "current_version": 1,
                    "active_version": 1,
                    "versions": [],
                    "metadata": {
                        "accuracy": 0.0,
                        "total_evaluations": 0,
                        "last_modified": datetime.now(timezone.utc).isoformat(),
                        "tags": tags or [],
                    },
                }

            # Append new version
            new_version_id = doc.get("current_version", 0) + 1
            new_version = {
                "version_id": new_version_id,
                "rule": rule,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "created_by": created_by,
                "description": description,
                "status": "active",
            }

            # Mark previous active version as archived
            for v in doc.get("versions", []):
                if v.get("status") == "active":
                    v["status"] = "archived"

            doc["versions"].append(new_version)
            doc["current_version"] = new_version_id
            doc["active_version"] = new_version_id
            doc["metadata"]["last_modified"] = datetime.now(
                timezone.utc
            ).isoformat()
            if tags:
                doc["metadata"]["tags"] = tags

            # Save to CosmosDB
            self.cosmos.update_item(
                container_name=CRITERIA_CONTAINER,
                item=doc,
                partition_key=class_name,
            )

            self._invalidate_cache(class_name)
            logger.info(
                f"Saved criteria {class_name} version {new_version_id} by {created_by}"
            )
            return True, f"Criteria saved as version {new_version_id}"

        except Exception as e:
            logger.error(f"Failed to save criteria: {e}")
            return False, str(e)

    def activate_version(self, class_name: str, version_id: int) -> Tuple[bool, str]:
        """
        Activate a specific version of criteria.

        Args:
            class_name: Criteria class name
            version_id: Version to activate

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            doc = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=class_name,
                partition_key=class_name,
            )

            if not doc:
                return False, f"Criteria not found: {class_name}"

            # Find version and update status
            version_found = False
            for v in doc.get("versions", []):
                if v.get("version_id") == version_id:
                    v["status"] = "active"
                    version_found = True
                elif v.get("status") == "active":
                    v["status"] = "archived"

            if not version_found:
                return False, f"Version {version_id} not found"

            doc["active_version"] = version_id
            doc["metadata"]["last_modified"] = datetime.now(
                timezone.utc
            ).isoformat()

            self.cosmos.update_item(
                container_name=CRITERIA_CONTAINER,
                item=doc,
                partition_key=class_name,
            )

            self._invalidate_cache(class_name)
            logger.info(f"Activated version {version_id} for {class_name}")
            return True, f"Version {version_id} activated"

        except Exception as e:
            logger.error(f"Failed to activate version: {e}")
            return False, str(e)

    def rollback_version(self, class_name: str, steps: int = 1) -> Tuple[bool, str]:
        """
        Rollback to a previous version.

        Args:
            class_name: Criteria class name
            steps: Number of versions to rollback (default 1)

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            doc = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=class_name,
                partition_key=class_name,
            )

            if not doc:
                return False, f"Criteria not found: {class_name}"

            versions = sorted(
                doc.get("versions", []), key=lambda x: x.get("version_id", 0)
            )

            if len(versions) < 2:
                return False, "No previous versions available"

            # Find current active version index
            current_idx = None
            for idx, v in enumerate(versions):
                if v.get("version_id") == doc.get("active_version"):
                    current_idx = idx
                    break

            if current_idx is None or current_idx < steps:
                return False, f"Cannot rollback {steps} steps from current version"

            target_version_id = versions[current_idx - steps].get("version_id")

            success, msg = self.activate_version(class_name, target_version_id)
            if success:
                logger.info(f"Rolled back {class_name} by {steps} version(s)")
            return success, msg

        except Exception as e:
            logger.error(f"Failed to rollback version: {e}")
            return False, str(e)

    def list_all_classes(self) -> List[str]:
        """
        List all criteria class names.

        Returns:
            List of class names
        """
        try:
            query = "SELECT c.class_name FROM c"
            results = self.cosmos.query_items(
                container_name=CRITERIA_CONTAINER, query=query
            )
            return [r.get("class_name") for r in results if r.get("class_name")]
        except Exception as e:
            logger.error(f"Failed to list classes: {e}")
            return []

    def delete_criteria(self, class_name: str) -> Tuple[bool, str]:
        """
        Delete all versions of a criteria class (soft delete).

        Args:
            class_name: Criteria class name

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            success = self.cosmos.delete_item(
                container_name=CRITERIA_CONTAINER,
                item_id=class_name,
                partition_key=class_name,
            )

            if success:
                self._invalidate_cache(class_name)
                logger.info(f"Deleted criteria: {class_name}")
                return True, f"Criteria {class_name} deleted"
            else:
                return False, f"Criteria not found: {class_name}"

        except Exception as e:
            logger.error(f"Failed to delete criteria: {e}")
            return False, str(e)

    def delete_version(self, class_name: str, version_id: int) -> Tuple[bool, str]:
        """
        Delete a specific version from a criteria class.

        Args:
            class_name: Criteria class name
            version_id: Version number to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            doc = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=class_name,
                partition_key=class_name,
            )

            if not doc:
                return False, f"Criteria not found: {class_name}"

            versions = doc.get("versions", [])
            original_count = len(versions)

            # Filter out the target version
            new_versions = [v for v in versions if v.get("version_id") != version_id]

            if len(new_versions) == original_count:
                return False, f"Version {version_id} not found"

            if len(new_versions) == 0:
                # Last version — delete the entire document
                return self.delete_criteria(class_name)

            doc["versions"] = new_versions

            # If deleted version was active, activate the latest remaining
            if doc.get("active_version") == version_id:
                latest = max(new_versions, key=lambda v: v.get("version_id", 0))
                latest["status"] = "active"
                doc["active_version"] = latest["version_id"]

            doc["metadata"]["last_modified"] = datetime.now(
                timezone.utc
            ).isoformat()

            self.cosmos.update_item(
                container_name=CRITERIA_CONTAINER,
                item=doc,
                partition_key=class_name,
            )

            self._invalidate_cache(class_name)
            logger.info(f"Deleted version {version_id} from {class_name}")
            return True, f"Version {version_id} deleted"

        except Exception as e:
            logger.error(f"Failed to delete version: {e}")
            return False, str(e)

    def clear_cache(self):
        """Clear all cached criteria."""
        self._cache.clear()
        logger.debug("Cleared criteria cache")

    def rename_criteria(self, old_class_name: str, new_class_name: str) -> Tuple[bool, str]:
        """
        Rename a criteria class (update both CosmosDB and JSON file).

        Args:
            old_class_name: Current class name
            new_class_name: New class name

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Validation
        if not old_class_name or not new_class_name:
            return False, "Class names cannot be empty"

        if old_class_name == new_class_name:
            return False, "New class name must be different from the old name"

        # Validate naming convention (category.subcategory)
        if not self._is_valid_class_name(old_class_name):
            return False, f"Invalid old class name format: {old_class_name}"

        if not self._is_valid_class_name(new_class_name):
            return False, f"Invalid new class name format: {new_class_name}"

        try:
            # Check if old criteria exists
            doc = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=old_class_name,
                partition_key=old_class_name,
            )

            if not doc:
                return False, f"Criteria not found: {old_class_name}"

            # Check if new name already exists
            existing = self.cosmos.read_item(
                container_name=CRITERIA_CONTAINER,
                item_id=new_class_name,
                partition_key=new_class_name,
            )

            if existing:
                return False, f"Criteria with name '{new_class_name}' already exists"

            # Update the document with new class name
            doc["id"] = new_class_name
            doc["class_name"] = new_class_name

            # Save with new key
            self.cosmos.update_item(
                container_name=CRITERIA_CONTAINER,
                item=doc,
                partition_key=new_class_name,
            )

            # Delete old document
            self.cosmos.delete_item(
                container_name=CRITERIA_CONTAINER,
                item_id=old_class_name,
                partition_key=old_class_name,
            )

            # Invalidate both old and new cache entries
            self._invalidate_cache(old_class_name)
            self._invalidate_cache(new_class_name)

            logger.info(f"Renamed criteria: {old_class_name} -> {new_class_name}")
            return True, f"Criteria successfully renamed from '{old_class_name}' to '{new_class_name}'"

        except Exception as e:
            logger.error(f"Failed to rename criteria: {e}")
            return False, str(e)

    def _is_valid_class_name(self, class_name: str) -> bool:
        """
        Validate class name format (category.subcategory).

        Args:
            class_name: Class name to validate

        Returns:
            True if valid, False otherwise
        """
        if not isinstance(class_name, str) or not class_name:
            return False

        # Check format: must contain at least one dot, parts separated by dots
        parts = class_name.split(".")
        if len(parts) < 2:
            return False

        # Each part should be non-empty and contain only lowercase letters, numbers, underscores
        for part in parts:
            if not part or not all(c.islower() or c.isdigit() or c == "_" for c in part):
                return False

        return True
