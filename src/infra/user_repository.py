"""
User Repository

Manages users in CosmosDB.
Provides CRUD operations for user management and approval workflow.

Author: Ankit Aditya
Date:   2026-02-16
"""

import logging
import uuid
from typing import Optional, List
from datetime import datetime, timezone
from src.infra.cosmos_client import CosmosDBClient
from src.models.user_schema import UserDatabase, UserResponse, UserStatus

logger = logging.getLogger(__name__)


class UserRepository:
    """Repository for user CRUD operations and approval management"""

    def __init__(self, cosmos_client: CosmosDBClient):
        self.client = cosmos_client
        # Create container if it doesn't exist
        self.container = cosmos_client.create_container_if_not_exists(
            container_name="users",
            partition_key_path="/email",
            throughput=400,
        )
        logger.info("User container ready")

    def create_or_get_user(self, email: str, display_name: str) -> UserResponse:
        """
        Create a new user or return existing user.
        First user automatically becomes admin.

        Args:
            email: User email (from Entra ID)
            display_name: User display name

        Returns:
            UserResponse with user details

        Raises:
            Exception: If creation/retrieval fails
        """
        try:
            # Check if user exists
            existing = self._get_user_item(email)
            if existing:
                # Update last_login and return
                existing["last_login"] = datetime.now(timezone.utc).isoformat()
                self.container.replace_item(item=existing["id"], body=existing)
                return self._format_response(existing)

            # Determine if this should be admin (first user)
            is_admin = self._is_first_user()

            user_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)

            user_db = UserDatabase(
                id=user_id,
                email=email,
                display_name=display_name,
                status=UserStatus.APPROVED if is_admin else UserStatus.PENDING,
                is_admin=is_admin,
                approved_by="system:bootstrap" if is_admin else None,
                approved_at=now if is_admin else None,
                created_at=now,
                last_login=now,
            )

            # Save to CosmosDB
            item = user_db.model_dump(exclude_none=True, by_alias=True, mode="json")
            item["partition_key"] = "users"
            self.container.create_item(body=item)

            logger.info(
                f"User created: {email}, admin={is_admin}, status={user_db.status}"
            )

            return self._format_response(item)

        except Exception as e:
            logger.exception(f"Failed to create/get user: {e}")
            raise

    def get_user(self, email: str) -> Optional[UserResponse]:
        """
        Get user by email.

        Args:
            email: User email

        Returns:
            UserResponse or None if not found
        """
        try:
            item = self._get_user_item(email)
            if item:
                return self._format_response(item)
            return None
        except Exception as e:
            logger.exception(f"Failed to get user {email}: {e}")
            raise

    def list_users(
        self, status_filter: Optional[str] = None, limit: int = 100
    ) -> tuple[List[UserResponse], int]:
        """
        List all users, optionally filtered by status.

        Args:
            status_filter: Filter by status (pending, approved, rejected, deactivated)
            limit: Maximum number of results

        Returns:
            Tuple of (list of UserResponse, total count)
        """
        try:
            if status_filter:
                query = (
                    "SELECT * FROM c WHERE c.partition_key = @pk AND c.status = @status "
                    "ORDER BY c.created_at DESC"
                )
                parameters = [
                    {"name": "@pk", "value": "users"},
                    {"name": "@status", "value": status_filter},
                ]
            else:
                query = (
                    "SELECT * FROM c WHERE c.partition_key = @pk "
                    "ORDER BY c.created_at DESC"
                )
                parameters = [{"name": "@pk", "value": "users"}]

            items = list(
                self.container.query_items(
                    query=query, parameters=parameters, max_item_count=limit, enable_cross_partition_query=True,
                )
            )

            users = [self._format_response(item) for item in items]
            return users, len(items)

        except Exception as e:
            logger.exception(f"Failed to list users: {e}")
            raise

    def approve_user(self, identifier: str, approved_by: str) -> UserResponse:
        """
        Approve a user for dashboard access.

        Args:
            identifier: User email or user ID to approve
            approved_by: Email of admin approving

        Returns:
            Updated UserResponse

        Raises:
            ValueError: If user not found
        """
        try:
            # Try to get user by ID first (if it looks like a UUID)
            if len(identifier) == 36 and identifier.count('-') == 4:  # UUID format
                item = self._get_user_item_by_id(identifier)
            else:
                # Otherwise try by email
                item = self._get_user_item(identifier)
            
            if not item:
                raise ValueError(f"User not found: {identifier}")

            item["status"] = UserStatus.APPROVED.value
            item["approved_by"] = approved_by
            item["approved_at"] = datetime.now(timezone.utc).isoformat()

            self.container.replace_item(item=item["id"], body=item)
            logger.info(f"User approved: {identifier} by {approved_by}")

            return self._format_response(item)

        except Exception as e:
            logger.exception(f"Failed to approve user {identifier}: {e}")
            raise

    def reject_user(self, identifier: str, approved_by: str) -> UserResponse:
        """
        Reject a user from accessing the dashboard.

        Args:
            identifier: User email or user ID to reject
            approved_by: Email of admin rejecting

        Returns:
            Updated UserResponse

        Raises:
            ValueError: If user not found
        """
        try:
            # Try to get user by ID first (if it looks like a UUID)
            if len(identifier) == 36 and identifier.count('-') == 4:  # UUID format
                item = self._get_user_item_by_id(identifier)
            else:
                # Otherwise try by email
                item = self._get_user_item(identifier)
            
            if not item:
                raise ValueError(f"User not found: {identifier}")

            item["status"] = UserStatus.REJECTED.value
            item["approved_by"] = approved_by
            item["approved_at"] = datetime.now(timezone.utc).isoformat()

            self.container.replace_item(item=item["id"], body=item)
            logger.info(f"User rejected: {identifier} by {approved_by}")

            return self._format_response(item)

        except Exception as e:
            logger.exception(f"Failed to reject user {identifier}: {e}")
            raise

    def deactivate_user(self, identifier: str) -> UserResponse:
        """
        Deactivate a user (soft delete).

        Args:
            identifier: User email or user ID to deactivate

        Returns:
            Updated UserResponse

        Raises:
            ValueError: If user not found
        """
        try:
            # Try to get user by ID first (if it looks like a UUID)
            if len(identifier) == 36 and identifier.count('-') == 4:  # UUID format
                item = self._get_user_item_by_id(identifier)
            else:
                # Otherwise try by email
                item = self._get_user_item(identifier)
            
            if not item:
                raise ValueError(f"User not found: {identifier}")

            item["status"] = UserStatus.DEACTIVATED.value

            self.container.replace_item(item=item["id"], body=item)
            logger.info(f"User deactivated: {identifier}")

            return self._format_response(item)

        except Exception as e:
            logger.exception(f"Failed to deactivate user {identifier}: {e}")
            raise

    def is_approved(self, email: str) -> bool:
        """
        Check if a user is approved for dashboard access.

        Args:
            email: User email to check

        Returns:
            True if approved, False otherwise
        """
        try:
            item = self._get_user_item(email)
            if item:
                return item.get("status") == UserStatus.APPROVED.value
            return False
        except Exception as e:
            logger.exception(f"Failed to check approval status for {email}: {e}")
            return False

    def is_admin(self, email: str) -> bool:
        """
        Check if a user is an admin.

        Args:
            email: User email to check

        Returns:
            True if admin, False otherwise
        """
        try:
            item = self._get_user_item(email)
            if item:
                return item.get("is_admin", False)
            return False
        except Exception as e:
            logger.exception(f"Failed to check admin status for {email}: {e}")
            return False

    # ==================== Private Helpers ====================

    def _get_user_item(self, email: str) -> Optional[dict]:
        """
        Get raw user item from CosmosDB by email.

        Args:
            email: User email

        Returns:
            Raw item dict or None
        """
        query = "SELECT * FROM c WHERE c.partition_key = @pk AND c.email = @email"
        items = list(
            self.container.query_items(
                query=query,
                parameters=[
                    {"name": "@pk", "value": "users"},
                    {"name": "@email", "value": email},
                ],
                max_item_count=1,
                enable_cross_partition_query=True,
                
            )
        )
        return items[0] if items else None

    def _get_user_item_by_id(self, user_id: str) -> Optional[dict]:
        """
        Get raw user item from CosmosDB by user ID.

        Args:
            user_id: User ID (UUID)

        Returns:
            Raw item dict or None
        """
        try:
            query = "SELECT * FROM c WHERE c.id = @id AND c.partition_key = @pk"
            items = list(
                self.container.query_items(
                    query=query,
                    parameters=[
                        {"name": "@id", "value": user_id},
                        {"name": "@pk", "value": "users"},
                    ],
                    max_item_count=1,
                    enable_cross_partition_query=True,
                )
            )
            return items[0] if items else None
        except Exception as e:
            logger.exception(f"Failed to get user by ID {user_id}: {e}")
            return None

    def _is_first_user(self) -> bool:
        """
        Check if this is the first user being created.

        Returns:
            True if first user, False otherwise
        """
        try:
            query = "SELECT COUNT(1) as count FROM c WHERE c.partition_key = @pk"
            items = list(
                self.container.query_items(
                    query=query, parameters=[{"name": "@pk", "value": "users"}], enable_cross_partition_query=True,
                )
            )
            return len(items) == 0 or items[0].get("count", 0) == 0
        except Exception:
            return False

    def _format_response(self, item: dict) -> UserResponse:
        """
        Convert raw CosmosDB item to UserResponse.

        Args:
            item: Raw CosmosDB item

        Returns:
            Formatted UserResponse
        """
        return UserResponse(
            id=item.get("id"),
            email=item.get("email"),
            display_name=item.get("display_name"),
            status=item.get("status", UserStatus.PENDING.value),
            is_admin=item.get("is_admin", False),
            approved_by=item.get("approved_by"),
            approved_at=item.get("approved_at"),
            created_at=item.get("created_at"),
            last_login=item.get("last_login"),
        )
