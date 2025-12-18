"""Embedding service for log text embeddings using sentence-transformers."""

from __future__ import annotations

from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings
from app.core.exceptions import AnalysisError
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class EmbeddingService:
    """Service for generating text embeddings using sentence-transformers."""

    def __init__(self, model_name: str | None = None) -> None:
        """Initialize embedding service.

        Args:
            model_name: Name of the sentence-transformers model to use.
                       Defaults to settings.embedding_model
        """
        self.model_name = model_name or settings.embedding_model
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the embedding model.

        Returns:
            Loaded SentenceTransformer model

        Raises:
            AnalysisError: If model fails to load
        """
        if self._model is None:
            try:
                logger.info(f"Loading embedding model: {self.model_name}")
                self._model = SentenceTransformer(self.model_name)
                logger.info(f"Embedding model loaded successfully: {self.model_name}")
            except Exception as e:
                error_msg = f"Failed to load embedding model {self.model_name}: {str(e)}"
                logger.error(error_msg)
                raise AnalysisError(error_msg, stage="embeddings") from e
        return self._model

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed
            batch_size: Batch size for embedding generation

        Returns:
            NumPy array of embeddings with shape (len(texts), embedding_dim)

        Raises:
            AnalysisError: If embedding generation fails
        """
        if not texts:
            logger.warning("Empty text list provided for embedding")
            return np.array([])

        try:
            logger.info(f"Generating embeddings for {len(texts)} texts")
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            logger.info(f"Generated embeddings with shape {embeddings.shape}")
            return embeddings
        except Exception as e:
            error_msg = f"Failed to generate embeddings: {str(e)}"
            logger.error(error_msg)
            raise AnalysisError(error_msg, stage="embeddings") from e

    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            NumPy array of embedding with shape (embedding_dim,)

        Raises:
            AnalysisError: If embedding generation fails
        """
        return self.embed_texts([text])[0]



