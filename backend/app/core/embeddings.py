"""
NexusBrain — Local Embeddings Service.

Generates dense vector representations for semantic search and long-term memory.
"""

from __future__ import annotations

import logging
from typing import Sequence

from sentence_transformers import SentenceTransformer

from app.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Local embedding generator using Sentence-Transformers."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._model: SentenceTransformer | None = None

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            logger.info("Loading local embedding model: %s", self.settings.embedding_model)
            self._model = SentenceTransformer(self.settings.embedding_model)
        return self._model

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string into a dense vector."""
        model = self._get_model()
        vec = model.encode(text, normalize_embeddings=True)
        return vec.tolist()

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed a batch of texts efficiently."""
        model = self._get_model()
        vectors = model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()
