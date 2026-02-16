"""
Embedding Service

Generates text embeddings using Azure OpenAI text-embedding-3-large model.
Used by the similarity rule node for vector-based text classification.

Author: Ankit Aditya
Date:   2026-02-15
"""

import logging
from typing import List, Optional

from openai import OpenAI

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "text-embedding-3-large"
EMBEDDING_DIMENSIONS = 3072


class EmbeddingService:
    """
    Generates text embeddings via the OpenAI-compatible embeddings API.

    Uses the same api_key/api_base as GenAIClient (from settings.yml).
    """

    def __init__(
        self,
        api_key: str,
        api_base: Optional[str] = None,
        model: str = DEFAULT_MODEL,
    ):
        if not api_key:
            raise RuntimeError("API key is required for EmbeddingService.")

        self.model = model
        self.client = OpenAI(base_url=api_base, api_key=api_key)
        self.logger = logging.getLogger("EmbeddingService")

    def embed(self, text: str) -> List[float]:
        """
        Generate embedding vector for a single text.

        Args:
            text: Input text to embed (will be truncated to 8000 chars).

        Returns:
            List of floats (3072-dimensional vector for text-embedding-3-large).
        """
        text = text[:8000].strip()
        if not text:
            return [0.0] * EMBEDDING_DIMENSIONS

        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text,
            )
            return response.data[0].embedding
        except Exception as e:
            self.logger.error("Embedding failed: %s", e)
            raise

    def embed_batch(self, texts: List[str], batch_size: int = 20) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.

        Args:
            texts: List of input texts.
            batch_size: Max texts per API call (default 20).

        Returns:
            List of embedding vectors in same order as input texts.
        """
        all_embeddings: List[List[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = [t[:8000].strip() or " " for t in texts[i:i + batch_size]]
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch,
                )
                # Sort by index to preserve order
                sorted_data = sorted(response.data, key=lambda d: d.index)
                all_embeddings.extend([d.embedding for d in sorted_data])
            except Exception as e:
                self.logger.error("Batch embedding failed (batch %d): %s", i // batch_size, e)
                raise

        return all_embeddings
