"""Local embedding provider powered by FastEmbed (default: BAAI/bge-small-en-v1.5).

Runs fully offline/locally on CPU via ONNX Runtime without needing an external
API key, and stores downloaded model weights in `<project>/.cache/fastembed` to
avoid Windows user-profile `.cache` permission issues.
"""

from __future__ import annotations

from pathlib import Path
from functools import cached_property
from typing import Sequence

import numpy as np

from src.config import (
    DEFAULT_LOCAL_EMBEDDING_MODEL,
    FASTEMBED_CACHE_DIR,
    configure_local_cache,
)


class LocalEmbeddingProvider:
    """Local dense embedding provider implementing the EmbeddingProvider protocol."""

    def __init__(
        self,
        model_name: str = DEFAULT_LOCAL_EMBEDDING_MODEL,
        cache_dir: Path | None = None,
        batch_size: int = 32,
    ) -> None:
        self._model_name = model_name
        self.cache_dir = cache_dir or FASTEMBED_CACHE_DIR
        self.batch_size = max(1, batch_size)
        self._model = None

    @property
    def model_name(self) -> str:
        return self._model_name

    def _get_model(self):
        if self._model is None:
            configure_local_cache()
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            from fastembed import TextEmbedding

            self._model = TextEmbedding(
                model_name=self._model_name,
                cache_dir=str(self.cache_dir),
            )
        return self._model

    @cached_property
    def _counter(self):
        # Clone the active tokenizer. Changing FastEmbed's padding breaks batching.
        from tokenizers import Tokenizer

        active = self._get_model().model.tokenizer
        counter = Tokenizer.from_str(active.to_str())
        counter.no_truncation()
        counter.no_padding()
        return counter

    @property
    def token_limit(self) -> int:
        return self._get_model().model.tokenizer.truncation["max_length"]

    @property
    def model_revision(self) -> str:
        return Path(self._get_model().model._model_dir).name

    def count_tokens(self, text: str) -> int:
        return len(self._counter.encode(text, add_special_tokens=True).ids)

    def _check_lengths(self, texts: Sequence[str]) -> None:
        for i, text in enumerate(texts):
            size = self.count_tokens(text)
            if size > self.token_limit:
                raise ValueError(
                    f"Input {i} has {size} tokens, exceeding {self.token_limit}. "
                    "Split the passage or shorten the query before embedding."
                )

    @staticmethod
    def _normalize(matrix: np.ndarray) -> np.ndarray:
        if matrix.size == 0:
            return matrix
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return matrix / norms

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Embed KB articles/passages into L2-normalized float32 vectors."""
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        cleaned = [t.strip() if t.strip() else " " for t in texts]
        model = self._get_model()
        self._check_lengths(cleaned)
        vectors = list(model.passage_embed(cleaned, batch_size=self.batch_size))
        matrix = np.asarray(vectors, dtype=np.float32)
        return self._normalize(matrix)

    def embed_queries(self, queries: Sequence[str]) -> np.ndarray:
        """Embed search queries with the active FastEmbed model."""
        if not queries:
            return np.empty((0, 0), dtype=np.float32)
        cleaned = [q.strip() if q.strip() else " " for q in queries]
        model = self._get_model()
        self._check_lengths(cleaned)
        vectors = list(model.query_embed(cleaned))
        matrix = np.asarray(vectors, dtype=np.float32)
        return self._normalize(matrix)

    def safe_metadata(self) -> dict:
        """Return non-secret metadata for experiment logging."""
        return {
            "provider": "Local FastEmbed (ONNX CPU)",
            "embedding_model": self._model_name,
            "batch_size": self.batch_size,
        }
