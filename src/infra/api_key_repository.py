"""
API Key Repository

Manages API keys in CosmosDB.
Provides CRUD operations and validation for API keys.

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
import uuid
import hashlib
from typing import Optional, List
from datetime import datetime, timezone
from src.infra.cosmos_client import CosmosDBClient
from src.models.api_key_schema import ApiKeyDatabase, ApiKeyResponse

logger = logging.getLogger(__name__)

# API key format: sk_rule_<random_32_chars>
API_KEY_PREFIX = "sk_rule_"
API_KEY_CHAR_SET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


class ApiKeyRepository:
    """Repository for API key CRUD operations"""

    def __init__(self, cosmos_client: CosmosDBClient):
        self.client = cosmos_client
        # Create container if it doesn't exist
        self.container = cosmos_client.create_container_if_not_exists(
            container_name="api_keys",
            partition_key_path="/partition_key",
            throughput=400,
        )
        logger.info("API key container ready")

    @staticmethod
    def generate_api_key() -> str:
        """Generate a new API key in format: sk_rule_<32_random_chars>"""
        import random
        random_part = "".join(
            random.choice(API_KEY_CHAR_SET)
            for _ in range(32)
        )
        return f"{API_KEY_PREFIX}{random_part}"

    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """Hash an API key using SHA256"""
        return hashlib.sha256(api_key.encode()).hexdigest()

    def create(self, user_email: str, name: str, expires_in_days: Optional[int] = None) -> tuple[str, str]:
        """
        Create a new API key for a user

        Args:
            user_email: Email of the user
            name: User-friendly name for the key
            expires_in_days: Number of days until the key expires (None = never expires)

        Returns:
            Tuple of (plain_key_to_show_once, key_id)

        Raises:
            Exception: If creation fails
        """
        try:
            key_id = f"key_{uuid.uuid4()}"
            api_key = self.generate_api_key()
            key_hash = self.hash_api_key(api_key)
            now = datetime.now(timezone.utc)
            
            expires_at = None
            if expires_in_days:
                from datetime import timedelta
                expires_at = now + timedelta(days=expires_in_days)

            api_key_db = ApiKeyDatabase(
                id=key_id,
                key_hash=key_hash,
                key_prefix=api_key[:10],  # sk_rule_ab
                user_email=user_email,
                name=name,
                created_at=now,
                expires_at=expires_at,
                is_active=True,
            )

            # Save to CosmosDB
            item = api_key_db.model_dump(exclude_none=True, by_alias=True, mode="json")
            self.container.create_item(body=item)

            logger.info(f"API key created: {key_id} for user {user_email}, expires: {expires_at}")

            return (api_key, key_id)

        except Exception as e:
            logger.exception(f"Failed to create API key: {e}")
            raise

    def verify(self, api_key: str) -> Optional[str]:
        """
        Verify an API key and return the user email if valid

        Args:
            api_key: The API key to verify

        Returns:
            User email if valid, None otherwise
        """
        try:
            if not api_key.startswith(API_KEY_PREFIX):
                return None

            key_hash = self.hash_api_key(api_key)
            query = "SELECT * FROM c WHERE c.partition_key = @pk AND c.key_hash = @hash AND c.is_active = true"
            
            items = list(self.container.query_items(
                query=query,
                parameters=[
                    {"name": "@pk", "value": "api_keys"},
                    {"name": "@hash", "value": key_hash}
                ],
                enable_cross_partition_query=True,
            ))

            if items:
                item = items[0]
                
                # Check if key has expired
                if item.get("expires_at"):
                    expires_at = datetime.fromisoformat(item["expires_at"].replace('Z', '+00:00'))
                    if datetime.now(timezone.utc) > expires_at:
                        logger.warning(f"API key {item['id']} has expired")
                        return None
                
                # Update last_used timestamp
                try:
                    item["last_used"] = datetime.now(timezone.utc).isoformat()
                    self.container.replace_item(item=item["id"], body=item)
                except Exception as e:
                    logger.warning(f"Failed to update last_used for API key: {e}")

                return item.get("user_email")

            return None

        except Exception as e:
            logger.exception(f"Failed to verify API key: {e}")
            return None

    def get_by_id(self, key_id: str) -> Optional[ApiKeyResponse]:
        """
        Get an API key by ID

        Args:
            key_id: ID of the API key

        Returns:
            ApiKeyResponse or None if not found
        """
        try:
            item = self.container.read_item(item=key_id, partition_key="api_keys")
            return self._format_response(item)

        except Exception as e:
            logger.warning(f"API key not found: {key_id} - {e}")
            return None

    def list_by_user(self, user_email: str) -> List[ApiKeyResponse]:
        """
        List all API keys for a user

        Args:
            user_email: Email of the user

        Returns:
            List of ApiKeyResponse
        """
        try:
            query = "SELECT * FROM c WHERE c.partition_key = @pk AND c.user_email = @user AND c.is_active = true ORDER BY c.created_at DESC"
            items = list(self.container.query_items(
                query=query,
                parameters=[
                    {"name": "@pk", "value": "api_keys"},
                    {"name": "@user", "value": user_email}
                ],
                enable_cross_partition_query=True,
            ))

            results = [self._format_response(item) for item in items]
            logger.info(f"Retrieved {len(results)} API keys for user {user_email}")
            return results

        except Exception as e:
            logger.exception(f"Failed to list API keys for user {user_email}: {e}")
            return []

    def delete(self, key_id: str, user_email: str) -> bool:
        """
        Delete an API key (soft delete - mark as inactive)

        Args:
            key_id: ID of the API key
            user_email: Email of user requesting deletion (must be owner)

        Returns:
            True if deleted, False otherwise

        Raises:
            PermissionError: If user doesn't own the key
        """
        try:
            item = self.container.read_item(item=key_id, partition_key="api_keys")

            # Verify ownership
            if item.get("user_email") != user_email:
                logger.warning(
                    f"Unauthorized delete attempt: {user_email} tried to delete "
                    f"API key {key_id} owned by {item.get('user_email')}"
                )
                raise PermissionError("Only the owner can delete an API key")

            # Soft delete
            item["is_active"] = False
            item["updated_at"] = datetime.now(timezone.utc).isoformat()
            self.container.replace_item(item=key_id, body=item)

            logger.info(f"API key deleted: {key_id} by {user_email}")
            return True

        except Exception as e:
            logger.exception(f"Failed to delete API key {key_id}: {e}")
            raise

    def _format_response(self, item: dict) -> ApiKeyResponse:
        """Convert database item to ApiKeyResponse"""
        return ApiKeyResponse(
            id=item.get("id"),
            name=item.get("name"),
            key_prefix=item.get("key_prefix"),
            created_at=item.get("created_at"),
            expires_at=item.get("expires_at"),
            last_used=item.get("last_used"),
            is_active=item.get("is_active", True),
        )
