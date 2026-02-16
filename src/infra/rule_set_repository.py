"""
Rule Set Repository

Manages rule sets in CosmosDB.
Provides CRUD operations for published rule sets.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
import uuid
from typing import List, Optional
from datetime import datetime, timezone
from src.infra.cosmos_client import CosmosDBClient
from src.models.rule_set_schema import RuleSetDatabase, RuleSetCreate, RuleSetResponse

logger = logging.getLogger(__name__)


class RuleSetRepository:
    """Repository for rule set CRUD operations"""

    def __init__(self, cosmos_client: CosmosDBClient):
        self.client = cosmos_client
        # Create container if it doesn't exist (partition key: partition_key field)
        self.container = cosmos_client.create_container_if_not_exists(
            container_name="rule_sets",
            partition_key_path="/partition_key",
            throughput=400,
        )
        logger.info("Rule set container ready")

    def create(self, create_request: RuleSetCreate, created_by: str) -> RuleSetResponse:
        """
        Create a new rule set

        Args:
            create_request: RuleSetCreate with name and class_names
            created_by: Email of user creating the rule set

        Returns:
            RuleSetResponse with rule_id and metadata

        Raises:
            Exception: If creation fails
        """
        try:
            rule_set_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)

            rule_set = RuleSetDatabase(
                id=rule_set_id,
                name=create_request.name,
                class_names=create_request.class_names,
                created_by=created_by,
                created_at=now,
                description=create_request.description,
                is_active=True,
            )

            # Save to CosmosDB - model_dump with datetime serialization
            item = rule_set.model_dump(exclude_none=True, by_alias=True, mode='json')
            self.container.create_item(body=item)

            logger.info(
                f"Rule set created: {rule_set_id} by {created_by} "
                f"with {len(create_request.class_names)} classes"
            )

            return RuleSetResponse(
                rule_id=rule_set_id,
                name=create_request.name,
                class_names=create_request.class_names,
                created_by=created_by,
                created_at=now.isoformat(),
                description=create_request.description,
                class_count=len(create_request.class_names),
            )

        except Exception as e:
            logger.exception(f"Failed to create rule set: {e}")
            raise

    def get_by_id(self, rule_set_id: str) -> Optional[RuleSetResponse]:
        """
        Get a rule set by ID

        Args:
            rule_set_id: UUID of the rule set

        Returns:
            RuleSetResponse or None if not found
        """
        try:
            item = self.container.read_item(item=rule_set_id, partition_key="rule_set")
            return self._format_response(item)

        except Exception as e:
            logger.warning(f"Rule set not found: {rule_set_id} - {e}")
            return None

    def list_by_user(self, user_email: str) -> List[RuleSetResponse]:
        """
        List all rule sets created by a user

        Args:
            user_email: Email of the user

        Returns:
            List of RuleSetResponse
        """
        try:
            # Include partition_key in WHERE clause for partition-specific query
            query = "SELECT * FROM c WHERE c.partition_key = @pk AND c.created_by = @user AND c.is_active = true ORDER BY c.created_at DESC"
            items = list(self.container.query_items(
                query=query, 
                parameters=[
                    {"name": "@pk", "value": "rule_set"},
                    {"name": "@user", "value": user_email}
                ],
                enable_cross_partition_query=True,
            ))

            results = [self._format_response(item) for item in items]
            logger.info(f"Retrieved {len(results)} rule sets for user {user_email}")
            return results

        except Exception as e:
            logger.exception(f"Failed to list rule sets for user {user_email}: {e}")
            return []

    def list_all(self, limit: int = 100) -> List[RuleSetResponse]:
        """
        List all active rule sets (admin only)

        Args:
            limit: Maximum number of rule sets to return

        Returns:
            List of RuleSetResponse
        """
        try:
            # Include partition_key in WHERE clause for partition-specific query
            query = "SELECT TOP @limit * FROM c WHERE c.partition_key = @pk AND c.is_active = true ORDER BY c.created_at DESC"
            items = list(self.container.query_items(
                query=query, 
                parameters=[
                    {"name": "@pk", "value": "rule_set"},
                    {"name": "@limit", "value": limit}
                ],
                enable_cross_partition_query=True,
            ))

            results = [self._format_response(item) for item in items]
            logger.info(f"Retrieved {len(results)} rule sets (limit: {limit})")
            return results

        except Exception as e:
            logger.exception(f"Failed to list rule sets: {e}")
            return []

    def delete(self, rule_set_id: str, user_email: str) -> bool:
        """
        Delete a rule set (soft delete - mark as inactive)

        Args:
            rule_set_id: UUID of the rule set
            user_email: Email of user requesting deletion (must be creator)

        Returns:
            True if deleted, False otherwise

        Raises:
            Exception: If user is not the creator
        """
        try:
            item = self.container.read_item(item=rule_set_id, partition_key="rule_set")

            # Verify ownership
            if item.get("created_by") != user_email:
                logger.warning(
                    f"Unauthorized delete attempt: {user_email} tried to delete "
                    f"rule set {rule_set_id} created by {item.get('created_by')}"
                )
                raise PermissionError("Only the creator can delete a rule set")

            # Soft delete
            item["is_active"] = False
            item["updated_at"] = datetime.now(timezone.utc).isoformat()
            self.container.replace_item(item=rule_set_id, body=item)

            logger.info(f"Rule set deleted: {rule_set_id} by {user_email}")
            return True

        except Exception as e:
            logger.exception(f"Failed to delete rule set {rule_set_id}: {e}")
            raise

    def _format_response(self, item: dict) -> RuleSetResponse:
        """Convert database item to RuleSetResponse"""
        return RuleSetResponse(
            rule_id=item.get("id"),
            name=item.get("name"),
            class_names=item.get("class_names", []),
            created_by=item.get("created_by"),
            created_at=item.get("created_at"),
            description=item.get("description"),
            class_count=len(item.get("class_names", [])),
        )
