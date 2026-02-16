"""
Embedding Store

Manages vector embeddings in Cosmos DB with native vector search.
Stores embeddings for similarity rule nodes (reference texts + descriptions).

Schema:
{
    "id": "<class_name>|<text_hash>",
    "class_name": "disputes_chargebacks.vcc_overcharge",
    "embedding_type": "reference_text" | "description",
    "text_preview": "first 200 chars...",
    "vector": [0.012, -0.034, ...],  // 3072 floats
    "created_at": "2026-02-15T..."
}

Author: Ankit Aditya
Date:   2026-02-15
"""

import logging
import hashlib
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from src.infra.cosmos_client import CosmosDBClient

logger = logging.getLogger(__name__)

EMBEDDINGS_CONTAINER = "rule-embeddings"


class EmbeddingStore:
    """
    Manages rule embeddings in Cosmos DB with vector search support.
    """

    def __init__(self, cosmos_client: CosmosDBClient):
        self.client = cosmos_client
        self._initialized = False

    def _ensure_container(self):
        """Create the vector container if it doesn't already exist."""
        if self._initialized:
            return
        try:
            self.client.create_vector_container(
                container_name=EMBEDDINGS_CONTAINER,
                partition_key_path="/class_name",
                vector_path="/vector",
                dimensions=3072,
            )
            self._initialized = True
        except Exception as e:
            # Container may already exist — treat as success
            if "conflict" in str(e).lower() or "already exists" in str(e).lower():
                self._initialized = True
            else:
                logger.warning("Vector container init warning: %s", e)
                self._initialized = True  # proceed anyway, get_container will handle

    @staticmethod
    def _text_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _make_id(class_name: str, text: str) -> str:
        return f"{class_name}|{EmbeddingStore._text_hash(text)}"

    def store_embedding(
        self,
        class_name: str,
        text: str,
        vector: List[float],
        embedding_type: str = "reference_text",
    ) -> Dict[str, Any]:
        """
        Store or update an embedding document.

        Args:
            class_name: Rule class name (e.g., "disputes_chargebacks.vcc_overcharge")
            text: Original text that was embedded
            vector: Embedding vector (3072 floats)
            embedding_type: "reference_text" or "description"

        Returns:
            Stored document
        """
        self._ensure_container()

        doc = {
            "id": self._make_id(class_name, text),
            "class_name": class_name,
            "embedding_type": embedding_type,
            "text_preview": text[:200],
            "vector": vector,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            container = self.client.get_container(EMBEDDINGS_CONTAINER)
            result = container.upsert_item(body=doc)
            logger.debug(
                "Stored embedding for '%s' (type=%s)", class_name, embedding_type
            )
            return result
        except Exception as e:
            logger.error("Failed to store embedding for '%s': %s", class_name, e)
            raise

    def search_similar(
        self,
        vector: List[float],
        class_name: str,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Find most similar embeddings within a specific class using VectorDistance.

        Args:
            vector: Query embedding vector
            class_name: Filter to this class only
            top_k: Number of results

        Returns:
            List of dicts with similarity_score, class_name, text_preview, embedding_type
        """
        self._ensure_container()

        # Cosmos DB VectorDistance returns Cosine Distance (0=identical, 2=opposite)
        # We want smallest distance.
        query = (
            "SELECT TOP @top_k c.class_name, c.text_preview, c.embedding_type, "
            "VectorDistance(c.vector, @vector) AS distance "
            "FROM c WHERE c.class_name = @class_name "
            "ORDER BY VectorDistance(c.vector, @vector)"
        )
        parameters = [
            {"name": "@top_k", "value": top_k},
            {"name": "@class_name", "value": class_name},
            {"name": "@vector", "value": vector},
        ]

        try:
            container = self.client.get_container(EMBEDDINGS_CONTAINER)
            items = list(
                container.query_items(
                    query=query,
                    parameters=parameters,
                    enable_cross_partition_query=True,
                )
            )
            
            # Convert distance to similarity score (approximate: 1 - distance)
            for item in items:
                dist = item.pop("distance", 1.0)
                item["similarity_score"] = 1.0 - dist
                
            return items
        except Exception as e:
            logger.error("Vector search failed for class '%s': %s", class_name, e)
            return []

    def search_across_classes(
        self,
        vector: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Find most similar embeddings across ALL classes using VectorDistance.
        Used by holistic tuner for similarity confusion analysis.

        Args:
            vector: Query embedding vector
            top_k: Number of results

        Returns:
            List of dicts with similarity_score, class_name, text_preview, embedding_type
        """
        self._ensure_container()

        query = (
            "SELECT TOP @top_k c.class_name, c.text_preview, c.embedding_type, "
            "VectorDistance(c.vector, @vector) AS distance "
            "FROM c "
            "ORDER BY VectorDistance(c.vector, @vector)"
        )
        parameters = [
            {"name": "@top_k", "value": top_k},
            {"name": "@vector", "value": vector},
        ]

        try:
            container = self.client.get_container(EMBEDDINGS_CONTAINER)
            items = list(
                container.query_items(
                    query=query,
                    parameters=parameters,
                    enable_cross_partition_query=True,
                )
            )
            
            # Convert distance to similarity score
            for item in items:
                dist = item.pop("distance", 1.0)
                item["similarity_score"] = 1.0 - dist
                
            return items
        except Exception as e:
            logger.error("Cross-class vector search failed: %s", e)
            return []

    def get_embeddings(self, class_name: str) -> List[Dict[str, Any]]:
        """
        Get all stored embeddings for a class.

        Args:
            class_name: Rule class name

        Returns:
            List of embedding documents (without the vector field for efficiency)
        """
        self._ensure_container()

        query = (
            "SELECT c.id, c.class_name, c.text_preview, c.embedding_type, c.created_at "
            "FROM c WHERE c.class_name = @class_name"
        )
        parameters = [{"name": "@class_name", "value": class_name}]

        try:
            return self.client.query_items(
                EMBEDDINGS_CONTAINER, query, parameters=parameters
            )
        except Exception as e:
            logger.error("Failed to get embeddings for '%s': %s", class_name, e)
            return []

    def delete_embeddings(self, class_name: str) -> int:
        """
        Delete all embeddings for a class.

        Args:
            class_name: Rule class name

        Returns:
            Number of deleted documents
        """
        self._ensure_container()

        try:
            # First query all IDs for this class
            query = "SELECT c.id FROM c WHERE c.class_name = @class_name"
            parameters = [{"name": "@class_name", "value": class_name}]
            items = self.client.query_items(
                EMBEDDINGS_CONTAINER, query, parameters=parameters
            )

            deleted = 0
            for item in items:
                try:
                    self.client.delete_item(
                        EMBEDDINGS_CONTAINER, item["id"], partition_key=class_name
                    )
                    deleted += 1
                except Exception:
                    pass

            logger.info("Deleted %d embeddings for '%s'", deleted, class_name)
            return deleted
        except Exception as e:
            logger.error("Failed to delete embeddings for '%s': %s", class_name, e)
            return 0
