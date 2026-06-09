"""
app/services/embedding.py
─────────────────────────
Singleton embedding service backed by Sentence Transformers.

The model is loaded once on first use (@lru_cache on the factory) so
expensive model weights are not reloaded per request.

Default model: all-MiniLM-L6-v2
  • 384-dimensional embeddings
  • ~22 MB on disk
  • Excellent speed/quality trade-off for semantic search
"""
from __future__ import annotations
import logging
from functools import lru_cache
from typing import List
import numpy as np
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Wraps a SentenceTransformer model with a clean interface."""

    def __init__(self, model_name: str, device: str = "cpu"):
        logger.info("Loading embedding model", extra={"model": model_name, "device": device})
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(model_name, device=device)
            self.model_name = model_name
            self.dimension = self._model.get_sentence_embedding_dimension()
            logger.info("Embedding model loaded", extra={"dimension": self.dimension})
        except ImportError:
            raise RuntimeError("sentence-transformers not installed. Run: pip install sentence-transformers")

    def embed_text(self, text: str) -> np.ndarray:
        """Embed a single string → 1-D float32 array."""
        return self._model.encode(text, convert_to_numpy=True, normalize_embeddings=True)

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """Embed a list of strings → 2-D float32 array (N × dim)."""
        return self._model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 100,
        )

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a search query (same as embed_text, aliased for clarity)."""
        return self.embed_text(query)


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    """Return the cached singleton EmbeddingService."""
    return EmbeddingService(
        model_name=settings.EMBEDDING_MODEL,
        device=settings.EMBEDDING_DEVICE,
    )
