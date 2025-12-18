"""Unit tests for embedding service."""

from __future__ import annotations

import numpy as np
import pytest


def test_embedding_service_initialization(embedding_service):
    """Test embedding service initialization."""
    assert embedding_service.model_name is not None


def test_embed_texts_basic(embedding_service):
    """Test basic text embedding functionality."""
    texts = ["Hello world", "Test message", "Another text"]
    embeddings = embedding_service.embed_texts(texts)

    assert isinstance(embeddings, np.ndarray)
    assert embeddings.shape[0] == len(texts)
    assert embeddings.shape[1] > 0  # Should have embedding dimension


def test_embed_texts_empty_list(embedding_service):
    """Test embedding with empty text list."""
    embeddings = embedding_service.embed_texts([])
    assert isinstance(embeddings, np.ndarray)
    assert embeddings.shape[0] == 0


def test_embed_text_single(embedding_service):
    """Test embedding for single text."""
    text = "Single text to embed"
    embedding = embedding_service.embed_text(text)

    assert isinstance(embedding, np.ndarray)
    assert len(embedding.shape) == 1  # Should be 1D array


def test_embed_texts_batch_size(embedding_service):
    """Test embedding with different batch sizes."""
    texts = ["Text " + str(i) for i in range(10)]
    embeddings1 = embedding_service.embed_texts(texts, batch_size=5)
    embeddings2 = embedding_service.embed_texts(texts, batch_size=2)

    # Results should be the same regardless of batch size
    assert np.allclose(embeddings1, embeddings2, atol=1e-6)


def test_model_lazy_loading(embedding_service):
    """Test that model is lazily loaded."""
    # Model should not be loaded initially
    assert embedding_service._model is None

    # First embedding call loads the model
    embedding_service.embed_text("test")
    assert embedding_service._model is not None

    # Subsequent calls use the same model
    model1 = embedding_service._model
    embedding_service.embed_text("test2")
    assert embedding_service._model is model1


