"""Embedding-based Top-K Knowledge Base retriever.

Uses L2-normalized dense embeddings and exact cosine similarity (dot product),
which is deterministic, fast, and dependency-light for KBs of 100-500 articles.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.clients.vllm_client import EmbeddingProvider
from src.kb.schema import KBArticle, RetrievalHit


class EmbeddingRetriever:
    """In-memory and disk-persisted cosine similarity retriever over KB articles."""

    def __init__(
        self,
        articles: list[KBArticle],
        embeddings: np.ndarray,
        provider: EmbeddingProvider,
        *,
        max_chars: int = 4000,
    ) -> None:
        if len(articles) != embeddings.shape[0]:
            raise ValueError(
                f"Article count ({len(articles)}) does not match embedding rows ({embeddings.shape[0]})."
            )
        self.articles = articles
        self.embeddings = self._l2_normalize(np.asarray(embeddings, dtype=np.float32))
        self.provider = provider
        self.max_chars = max_chars

    @staticmethod
    def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
        if matrix.ndim == 1:
            norm = float(np.linalg.norm(matrix))
            return matrix / norm if norm > 0 else matrix
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return matrix / norms

    @classmethod
    def build(
        cls,
        articles: list[KBArticle],
        provider: EmbeddingProvider,
        *,
        max_chars: int = 4000,
    ) -> "EmbeddingRetriever":
        """Embed all KB articles and construct a searchable retriever."""
        texts = [a.to_embedding_text(max_chars=max_chars) for a in articles]
        vectors = provider.embed_texts(texts)
        return cls(articles=articles, embeddings=vectors, provider=provider, max_chars=max_chars)

    def save_index(self, index_dir: Path, *, kb_version: str) -> None:
        """Persist embeddings matrix and metadata so searches do not re-embed the KB."""
        index_dir.mkdir(parents=True, exist_ok=True)
        np.save(index_dir / "embeddings.npy", self.embeddings)
        meta = {
            "kb_version": kb_version,
            "embedding_model": self.provider.model_name,
            "num_articles": len(self.articles),
            "embedding_dim": int(self.embeddings.shape[1]) if self.embeddings.size else 0,
            "max_chars": self.max_chars,
            "article_ids": [a.id for a in self.articles],
            "built_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        (index_dir / "index_meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load_index(
        cls,
        articles: list[KBArticle],
        index_dir: Path,
        provider: EmbeddingProvider,
        *,
        expected_kb_version: str | None = None,
    ) -> "EmbeddingRetriever":
        """Load a previously built embedding index from disk and verify alignment."""
        emb_path = index_dir / "embeddings.npy"
        meta_path = index_dir / "index_meta.json"
        if not emb_path.exists() or not meta_path.exists():
            raise FileNotFoundError(
                f"Embedding index not found in {index_dir}. Run build_index first."
            )

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if expected_kb_version and meta.get("kb_version") != expected_kb_version:
            raise ValueError(
                f"Index KB version mismatch: index={meta.get('kb_version')} vs expected={expected_kb_version}"
            )

        current_ids = [a.id for a in articles]
        if meta.get("article_ids") != current_ids:
            raise ValueError(
                "Index article_ids do not match current KB articles. Rebuild the embedding index."
            )

        embeddings = np.load(emb_path)
        return cls(
            articles=articles,
            embeddings=embeddings,
            provider=provider,
            max_chars=int(meta.get("max_chars", 4000)),
        )

    def search(self, query: str, top_k: int = 5) -> list[RetrievalHit]:
        """Find the Top-K most similar KB articles for a query string."""
        if not self.articles or top_k <= 0:
            return []

        if hasattr(self.provider, "embed_queries"):
            query_vec = self.provider.embed_queries([query])[0]
        else:
            query_vec = self.provider.embed_texts([query])[0]
        query_vec = self._l2_normalize(np.asarray(query_vec, dtype=np.float32))
        scores = self.embeddings @ query_vec

        k = min(top_k, len(self.articles))
        # Stable sort descending by score, tie-break by index
        ranked_indices = np.argsort(-scores, kind="mergesort")[:k]

        hits: list[RetrievalHit] = []
        for rank, idx in enumerate(ranked_indices, start=1):
            article = self.articles[int(idx)]
            hits.append(
                RetrievalHit(
                    rank=rank,
                    article_id=article.id,
                    title=article.title,
                    topic=article.topic,
                    url=article.url,
                    score=round(float(scores[int(idx)]), 6),
                )
            )
        return hits
