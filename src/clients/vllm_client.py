"""Client wrapper for Vingroup's V-LLM (both embedding and main chat LLM).

Uses the OpenAI-compatible API interface (`/v1/embeddings` and
`/v1/chat/completions`), which is standard for vLLM / enterprise LLM gateways.
If your mentor provides a custom payload or endpoint path, only this file needs
to be adjusted.
"""

from __future__ import annotations

from typing import Protocol, Sequence

import numpy as np
from openai import OpenAI

from src.config import VLLMConfig


class EmbeddingProvider(Protocol):
    """Protocol for any embedding provider (real V-LLM or mock in unit tests)."""

    @property
    def model_name(self) -> str: ...

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray: ...


class VLLMClient:
    """Unified client for V-LLM embeddings and chat completions."""

    def __init__(self, config: VLLMConfig) -> None:
        self.config = config
        self._client: OpenAI | None = None

    @property
    def model_name(self) -> str:
        return self.config.embedding_model

    def _get_client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.base_url,
                timeout=self.config.timeout_seconds,
                max_retries=self.config.max_retries,
            )
        return self._client

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Compute L2-normalized dense embeddings for a list of texts via V-LLM."""
        self.config.validate_for_embedding()
        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        client = self._get_client()
        all_vectors: list[list[float]] = []
        batch_size = max(1, self.config.embedding_batch_size)

        for start in range(0, len(texts), batch_size):
            batch = [t.strip() if t.strip() else " " for t in texts[start : start + batch_size]]
            response = client.embeddings.create(
                model=self.config.embedding_model,
                input=batch,
            )
            # Ensure ordering matches input indices
            sorted_data = sorted(response.data, key=lambda item: item.index)
            all_vectors.extend(item.embedding for item in sorted_data)

        matrix = np.asarray(all_vectors, dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return matrix / norms

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        response_format: dict | None = None,
    ) -> str:
        """Call the main V-LLM chat model and return assistant text."""
        self.config.validate_for_chat()
        client = self._get_client()
        kwargs: dict = {
            "model": self.config.chat_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        response = client.chat.completions.create(**kwargs)
        return (response.choices[0].message.content or "").strip()
