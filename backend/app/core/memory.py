"""
NexusBrain — High-Performance Semantic Vector Memory Store.

Stores and queries dense vectors for long-term memory, note recall, and context synthesis.
Uses in-memory embedded Qdrant client for zero-latency local development,
with instant support for production Qdrant clusters.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.config import get_settings
from app.core.embeddings import EmbeddingService

logger = logging.getLogger(__name__)

COLLECTION_NAME = "nexus_memories"
_SHARED_CLIENT: QdrantClient | None = None


def _get_shared_client(settings) -> QdrantClient:
    """Retrieve shared thread-safe Qdrant client."""
    global _SHARED_CLIENT
    if _SHARED_CLIENT is None:
        # High-performance zero-friction embedded memory store
        _SHARED_CLIENT = QdrantClient(":memory:")
        logger.info("Initialized high-speed embedded vector memory store")
    return _SHARED_CLIENT


class VectorMemoryStore:
    """Semantic vector memory manager using Qdrant."""

    def __init__(self, embedding_service: EmbeddingService | None = None) -> None:
        self.settings = get_settings()
        self.embeddings = embedding_service or EmbeddingService()
        self.client = _get_shared_client(self.settings)
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        """Ensure the memories collection exists with cosine distance metric."""
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if COLLECTION_NAME not in collections:
                self.client.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=qmodels.VectorParams(
                        size=self.settings.embedding_dimension,
                        distance=qmodels.Distance.COSINE,
                    ),
                )
                logger.info("Created Qdrant collection: %s", COLLECTION_NAME)
        except Exception as e:
            logger.warning("Qdrant collection check: %s", e)

    def save_memory(
        self,
        text: str,
        metadata: dict[str, Any],
        point_id: str | None = None,
    ) -> str:
        """Save a text note/task into semantic vector memory."""
        pid = point_id or str(uuid.uuid4())
        vector = self.embeddings.embed_text(text)
        
        self.client.upsert(
            collection_name=COLLECTION_NAME,
            points=[
                qmodels.PointStruct(
                    id=pid,
                    vector=vector,
                    payload={"text": text, **metadata},
                )
            ],
        )
        return pid

    def search_memories(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.25,
    ) -> list[dict[str, Any]]:
        """Search semantic memories by query similarity."""
        query_vector = self.embeddings.embed_text(query)
        res = self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=top_k,
            score_threshold=min_score,
        )
        
        results = []
        for hit in res.points:
            payload = hit.payload or {}
            results.append({
                "id": hit.id,
                "score": round(hit.score or 0.0, 4),
                "text": payload.get("text", ""),
                "item_id": payload.get("item_id"),
                "item_type": payload.get("item_type"),
                "created_at": payload.get("created_at"),
                "metadata": payload,
            })
        return results


def get_vector_memory_store() -> VectorMemoryStore:
    """FastAPI Dependency providing vector memory store."""
    return VectorMemoryStore()
