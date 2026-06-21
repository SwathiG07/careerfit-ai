"""
CareerFit AI — Embedding Service

Generates semantic vector embeddings for resume and job description
text using Sentence Transformers (all-MiniLM-L6-v2) — fully local,
no API key, completely free.
"""

import asyncio
import hashlib
import logging
import math
import re
from typing import Optional

from app.core.config import get_settings
from app.core.constants import EMBEDDING_DIMENSION
from app.utils.text_cleaner import truncate_for_embedding

logger = logging.getLogger(__name__)

# Module-level singleton to avoid reloading the model on every call
_model: Optional[object] = None
_model_load_failed = False
_model_lock = asyncio.Lock()


def _load_model_sync():
    """Load the SentenceTransformer model synchronously."""
    global _model, _model_load_failed
    if _model is None and not _model_load_failed:
        settings = get_settings()
        if not settings.ENABLE_LOCAL_EMBEDDING_MODEL:
            _model_load_failed = True
            _model = None
            return None

        from sentence_transformers import SentenceTransformer

        model_name = settings.EMBEDDING_MODEL
        logger.info("Loading SentenceTransformer model locally: %s ...", model_name)
        try:
            _model = SentenceTransformer(model_name, local_files_only=True)
            logger.info(
                "Model loaded. Embedding dimension: %d",
                _model.get_sentence_embedding_dimension(),
            )
        except Exception as exc:
            logger.warning(
                "SentenceTransformer unavailable locally, using deterministic fallback: %s",
                exc,
            )
            _model_load_failed = True
            _model = None
    return _model


class EmbeddingService:
    """
    Service for generating text embeddings using Sentence Transformers.

    The underlying model (all-MiniLM-L6-v2) is loaded once as a
    process-level singleton. Embedding calls run in a thread executor
    to avoid blocking the FastAPI async event loop.
    """

    def __init__(self) -> None:
        # Prefer the deterministic offline fallback unless local embeddings are explicitly enabled.
        self._model = _load_model_sync()

    @staticmethod
    def _fallback_embedding(text: str, dimension: int = EMBEDDING_DIMENSION) -> list[float]:
        """
        Generate a deterministic local embedding when the transformer model
        is unavailable. This keeps the app functional offline.
        """
        vector = [0.0] * dimension
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for offset in range(0, 32, 4):
                slot = int.from_bytes(digest[offset : offset + 4], "big") % dimension
                raw = int.from_bytes(digest[offset : offset + 4], "big") / 0xFFFFFFFF
                weight = (raw * 2.0) - 1.0
                vector[slot] += weight

        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0:
            return vector
        return [value / magnitude for value in vector]

    async def generate_embedding(self, text: str) -> list[float]:
        """
        Generate a 384-dimensional embedding for the given text.

        Runs in a thread executor to avoid blocking the event loop
        (SentenceTransformers uses PyTorch, which is CPU-bound).

        Args:
            text: Input text to embed.

        Returns:
            List of 384 floats representing the embedding vector.
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text.")

        # Truncate to model's effective token budget
        truncated = truncate_for_embedding(text, max_chars=5000)

        if self._model is None:
            return self._fallback_embedding(truncated)

        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None,  # default thread pool
            lambda: self._model.encode(
                truncated,
                normalize_embeddings=True,  # unit-norm vectors → better cosine similarity
                show_progress_bar=False,
            ),
        )

        result = embedding.tolist()
        logger.debug("Generated embedding with %d dimensions.", len(result))
        return result

    async def generate_embeddings_batch(
        self, texts: list[str]
    ) -> list[list[float]]:
        """
        Generate embeddings for a batch of texts.

        More efficient than calling generate_embedding() in a loop.

        Args:
            texts: List of input texts.

        Returns:
            List of embedding vectors (one per text).
        """
        if not texts:
            return []

        truncated = [truncate_for_embedding(t, 5000) for t in texts]

        if self._model is None:
            return [self._fallback_embedding(text) for text in truncated]

        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            lambda: self._model.encode(
                truncated,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32,
            ),
        )
        return [e.tolist() for e in embeddings]

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        if self._model is None:
            return EMBEDDING_DIMENSION
        return self._model.get_sentence_embedding_dimension() or EMBEDDING_DIMENSION
