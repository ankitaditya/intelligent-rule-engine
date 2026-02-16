"""
Audit Log Store

Tracks all changes to criteria and system actions for compliance and debugging.

Schema:
{
    "id": "uuid",
    "timestamp": "2024-02-06T09:00:00Z",
    "action": "criteria_created|criteria_updated|version_activated|version_rolled_back|feedback_updated",
    "actor": "user@example.com",
    "class_name": "disputes_chargebacks.vcc_overcharge",
    "version_id": 2,
    "details": {
        "previous_version": 1,
        "description": "Fixed regex pattern",
        "reason": "User requested rollback"
    },
    "status": "success|failed",
    "error_message": null
}

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import uuid

from src.infra.cosmos_client import CosmosDBClient


logger = logging.getLogger(__name__)

AUDIT_CONTAINER = "audit-logs"


class AuditLog:
    """Manages audit trail for system actions."""

    def __init__(self, cosmos_client: CosmosDBClient):
        """Initialize audit log."""
        self.cosmos = cosmos_client
        self._setup_container()

    def _setup_container(self):
        """Setup audit container."""
        # Partition by class_name for efficient querying of class-specific actions
        self.cosmos.create_container_if_not_exists(
            container_name=AUDIT_CONTAINER,
            partition_key_path="/class_name",
            throughput=400,
        )
        logger.info("Audit log container ready")

    def log_action(
        self,
        action: str,
        actor: str,
        class_name: str,
        version_id: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        status: str = "success",
        error_message: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Log an action to the audit trail.

        Args:
            action: Action type (criteria_created, criteria_updated, etc.)
            actor: User or system ID performing the action
            class_name: Affected criteria class
            version_id: Optional affected version
            details: Optional additional details
            status: success or failed
            error_message: Optional error message if failed

        Returns:
            Tuple of (success: bool, log_id: str)
        """
        try:
            log_id = str(uuid.uuid4())

            log_entry = {
                "id": log_id,
                "class_name": class_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": action,
                "actor": actor,
                "version_id": version_id,
                "details": details or {},
                "status": status,
                "error_message": error_message,
            }

            self.cosmos.insert_item(
                container_name=AUDIT_CONTAINER, item=log_entry
            )

            logger.debug(f"Logged action {action} for {class_name}")
            return True, log_id

        except Exception as e:
            logger.error(f"Failed to log action: {e}")
            return False, str(e)

    def get_class_audit_trail(
        self, class_name: str, limit: int = 100
    ) -> list[Dict[str, Any]]:
        """
        Get audit trail for a specific class.

        Args:
            class_name: Class name
            limit: Maximum results

        Returns:
            List of audit log entries
        """
        try:
            query = """
            SELECT TOP @limit * FROM c 
            WHERE c.class_name = @class_name 
            ORDER BY c.timestamp DESC
            """
            params = [
                {"name": "@class_name", "value": class_name},
                {"name": "@limit", "value": limit},
            ]

            results = self.cosmos.query_items(
                container_name=AUDIT_CONTAINER,
                query=query,
                parameters=params,
            )

            return results

        except Exception as e:
            logger.error(f"Failed to get audit trail: {e}")
            return []

    def get_all_audit_logs(
        self,
        action: Optional[str] = None,
        actor: Optional[str] = None,
        limit: int = 100,
    ) -> list[Dict[str, Any]]:
        """
        Get all audit logs with optional filters.

        Args:
            action: Optional filter by action type
            actor: Optional filter by actor
            limit: Maximum results

        Returns:
            List of audit log entries
        """
        try:
            query = "SELECT TOP @limit * FROM c WHERE 1=1"
            params = [{"name": "@limit", "value": limit}]

            if action:
                query += " AND c.action = @action"
                params.append({"name": "@action", "value": action})

            if actor:
                query += " AND c.actor = @actor"
                params.append({"name": "@actor", "value": actor})

            query += " ORDER BY c.timestamp DESC"

            results = self.cosmos.query_items(
                container_name=AUDIT_CONTAINER,
                query=query,
                parameters=params,
            )

            return results

        except Exception as e:
            logger.error(f"Failed to get audit logs: {e}")
            return []
