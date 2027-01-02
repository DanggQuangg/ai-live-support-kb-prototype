"""Cosine search with overlapping passages and article-level max pooling.

Local FastEmbed passages are checked with the active tokenizer including special
tokens. Providers without a tokenizer use a heuristic only.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.clients.vllm_client import EmbeddingProvider
from src.kb.schema import KBArticle, RetrievalHit

DEFAULT_CHUNK_SIZE = 1200
DEFAULT_CHUNK_OVERLAP = 200
DEFAULT_MAX_EST_TOKENS = 420
INDEX_SCHEMA_VERSION = 3

_TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", re.UNICODE)


def estimate_wordpiece_tokens(text: str) -> int:
    """Heuristic estimate of WordPiece/BPE tokens.

    Counts every word AND every individual punctuation/symbol character, then
    applies a 1.15x factor for subword splits (e.g. Vietnamese diacritics, URLs).
    """
    raw_units = len(_TOKEN_PATTERN.findall(text))
    return int(round(raw_units * 1.15))


def compute_content_fingerprint(articles: list[KBArticle]) -> str:
    """Deterministic SHA-256 fingerprint over ordered article IDs, titles, and contents."""
    h = hashlib.sha256()
    for a in articles:
        h.update(a.id.encode("utf-8"))
        h.update(b"\x00")
        h.update(a.topic.encode("utf-8"))
        h.update(b"\x00")
        h.update(a.title.encode("utf-8"))
        h.update(b"\x00")
        h.update(a.contents.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def split_text_with_overlap(
    text: str,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping character windows, preferring word boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return [""]
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    n = len(cleaned)

    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            min_snap = start + int(chunk_size * 0.8)
            snap = cleaned.rfind(" ", min_snap, end)
            if snap > start:
                end = snap

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= n:
            break

        next_start = max(start + 1, end - chunk_overlap)
        if next_start > 0 and next_start < n and not cleaned[next_start - 1].isspace():
            ws = cleaned.find(" ", next_start, end)
            if ws != -1 and ws + 1 < n:
                next_start = ws + 1
        start = next_start

    return chunks


def _enforce_token_budget(
    header: str,
    piece: str,
    *,
    max_est_tokens: int = DEFAULT_MAX_EST_TOKENS,
    count_tokens: Callable[[str], int] = estimate_wordpiece_tokens,
) -> list[str]:
    """Recursively split a chunk if its token count exceeds max_est_tokens."""
    full = header + piece
    if count_tokens(full) <= max_est_tokens:
        return [full]

    if len(piece) <= 1:
        raise ValueError("Topic and title leave no room within the token budget")
    mid = len(piece) // 2
    snap = piece.rfind(" ", int(mid * 0.7), min(len(piece), int(mid * 1.3)))
    split_at = snap if snap > 0 else mid
    left = piece[:split_at].strip()
    right = piece[split_at:].strip()
    out: list[str] = []
    if left:
        out.extend(_enforce_token_budget(header, left, max_est_tokens=max_est_tokens, count_tokens=count_tokens))
    if right:
        out.extend(_enforce_token_budget(header, right, max_est_tokens=max_est_tokens, count_tokens=count_tokens))
    return out or [full]


def chunk_article(
    article: KBArticle,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    max_est_tokens: int = DEFAULT_MAX_EST_TOKENS,
    count_tokens: Callable[[str], int] = estimate_wordpiece_tokens,
) -> list[str]:
    """Split an article. Pass the model counter for exact lengths including the header."""
    header = f"Topic: {article.topic}\nTitle: {article.title}\n\n"
    body_budget = chunk_size - len(header)
    if body_budget <= 0 or not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap for article header")
    effective_overlap = min(chunk_overlap, body_budget // 3)
    body_chunks = split_text_with_overlap(
        article.contents,
        chunk_size=body_budget,
        chunk_overlap=effective_overlap,
    )
    final_chunks: list[str] = []
    for piece in body_chunks:
        final_chunks.extend(
            _enforce_token_budget(header, piece, max_est_tokens=max_est_tokens, count_tokens=count_tokens)
        )
    return final_chunks


class EmbeddingRetriever:
    """In-memory and disk-persisted cosine similarity retriever with Chunking + Max-Pooling."""

    def __init__(
        self,
        articles: list[KBArticle],
        embeddings: np.ndarray,
        provider: EmbeddingProvider,
        *,
        max_chars: int = 4000,
        use_chunking: bool = True,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        chunk_article_indices: list[int] | None = None,
    ) -> None:
        arr = np.asarray(embeddings, dtype=np.float32)
        if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0:
            raise ValueError(f"Expected 2D non-empty embeddings matrix, got shape={arr.shape}")
        if not np.isfinite(arr).all():
            raise ValueError("Embeddings matrix contains NaN or Inf values.")

        if np.any(np.linalg.norm(arr, axis=1) < 1e-12):
            raise ValueError("Zero embedding detected")
        self.articles = articles
        self.embeddings = self._l2_normalize(arr)
        self.provider = provider
        self.max_chars = max_chars
        self.use_chunking = use_chunking
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        if chunk_article_indices is None:
            if len(articles) != self.embeddings.shape[0]:
                raise ValueError(
                    f"Article count ({len(articles)}) does not match embedding rows ({self.embeddings.shape[0]})."
                )
            self.chunk_article_indices = list(range(len(articles)))
        else:
            if len(chunk_article_indices) != self.embeddings.shape[0]:
                raise ValueError(
                    f"chunk_article_indices length ({len(chunk_article_indices)}) does not match "
                    f"embedding rows ({self.embeddings.shape[0]})."
                )
            if any(idx < 0 or idx >= len(articles) for idx in chunk_article_indices):
                raise ValueError("chunk_article_indices contains out-of-range article index.")
            if len(set(chunk_article_indices)) != len(articles):
                raise ValueError("Not all KB articles are represented in chunk_article_indices.")
            self.chunk_article_indices = list(chunk_article_indices)

    @property
    def num_chunks(self) -> int:
        return len(self.chunk_article_indices)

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
        use_chunking: bool = True,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    ) -> "EmbeddingRetriever":
        """Embed all KB articles (token-safe chunked by default) and build retriever."""
        texts: list[str] = []
        chunk_article_indices: list[int] = []

        if use_chunking:
            counter = getattr(provider, "count_tokens", estimate_wordpiece_tokens)
            budget = min(DEFAULT_MAX_EST_TOKENS, getattr(provider, "token_limit", DEFAULT_MAX_EST_TOKENS))
            for art_idx, article in enumerate(articles):
                art_chunks = chunk_article(
                    article,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    count_tokens=counter,
                    max_est_tokens=budget,
                )
                texts.extend(art_chunks)
                chunk_article_indices.extend([art_idx] * len(art_chunks))
        else:
            for art_idx, article in enumerate(articles):
                if len(article.to_embedding_text(max_chars=max_chars + 1)) > max_chars:
                    raise ValueError("Article exceeds max_chars. Enable chunking to preserve its content.")
                texts.append(article.to_embedding_text(max_chars=max_chars))
                chunk_article_indices.append(art_idx)

        vectors = provider.embed_texts(texts)
        return cls(
            articles=articles,
            embeddings=vectors,
            provider=provider,
            max_chars=max_chars,
            use_chunking=use_chunking,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            chunk_article_indices=chunk_article_indices,
        )

    def save_index(self, index_dir: Path, *, kb_version: str) -> None:
        """Persist chunk embeddings matrix and full validation metadata."""
        index_dir.mkdir(parents=True, exist_ok=True)
        np.save(index_dir / "embeddings.npy", self.embeddings)
        meta = {
            "index_schema_version": INDEX_SCHEMA_VERSION,
            "kb_version": kb_version,
            "embedding_model": self.provider.model_name,
            "model_revision": getattr(self.provider, "model_revision", None),
            "token_budget": min(DEFAULT_MAX_EST_TOKENS, getattr(self.provider, "token_limit", DEFAULT_MAX_EST_TOKENS)),
            "num_articles": len(self.articles),
            "num_chunks": self.num_chunks,
            "embedding_dim": int(self.embeddings.shape[1]) if self.embeddings.size else 0,
            "use_chunking": self.use_chunking,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "max_chars": self.max_chars,
            "content_fingerprint": compute_content_fingerprint(self.articles),
            "article_ids": [a.id for a in self.articles],
            "chunk_article_indices": self.chunk_article_indices,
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
        expected_use_chunking: bool | None = None,
        expected_chunk_size: int | None = None,
        expected_chunk_overlap: int | None = None,
    ) -> "EmbeddingRetriever":
        """Load a previously built embedding index from disk with full cache validation."""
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

        index_model = meta.get("embedding_model")
        if index_model != provider.model_name:
            raise ValueError(
                f"Index embedding_model mismatch: index={index_model} vs provider={provider.model_name}. "
                "Rebuild the embedding index with `--rebuild-index`."
            )

        current_ids = [a.id for a in articles]
        if meta.get("article_ids") != current_ids:
            raise ValueError(
                "Index article_ids do not match current KB articles. Rebuild the embedding index."
            )

        saved_fp = meta.get("content_fingerprint")
        if saved_fp != compute_content_fingerprint(articles):
            raise ValueError(
                "Index content_fingerprint mismatch (KB article text changed). Rebuild the embedding index."
            )

        if meta.get("index_schema_version") != INDEX_SCHEMA_VERSION:
            raise ValueError("Index schema mismatch. Rebuild the embedding index.")
        if meta.get("model_revision") != getattr(provider, "model_revision", None):
            raise ValueError("Index model revision mismatch. Rebuild the embedding index.")
        budget = min(DEFAULT_MAX_EST_TOKENS, getattr(provider, "token_limit", DEFAULT_MAX_EST_TOKENS))
        if meta.get("token_budget") != budget:
            raise ValueError("Index token budget mismatch. Rebuild the embedding index.")
        embeddings = np.load(emb_path, allow_pickle=False)
        if meta.get("num_articles") != len(articles) or embeddings.shape != (
            meta.get("num_chunks"), meta.get("embedding_dim")
        ):
            raise ValueError("Index dimensions disagree with metadata")
        chunk_indices = meta.get("chunk_article_indices")
        if any(key not in meta for key in ("use_chunking", "chunk_size", "chunk_overlap")):
            raise ValueError("Missing chunk configuration in index metadata")
        if not isinstance(chunk_indices, list):
            raise ValueError("Missing chunk_article_indices in index metadata")
        use_chunking = bool(meta["use_chunking"])
        chunk_size = int(meta["chunk_size"])
        chunk_overlap = int(meta["chunk_overlap"])

        if expected_use_chunking is not None and use_chunking != expected_use_chunking:
            raise ValueError(
                f"Index chunking mode mismatch: index use_chunking={use_chunking} vs "
                f"expected={expected_use_chunking}. Rebuild the embedding index with `--rebuild-index`."
            )
        if use_chunking and expected_chunk_size is not None and chunk_size != expected_chunk_size:
            raise ValueError(
                f"Index chunk_size mismatch: index={chunk_size} vs expected={expected_chunk_size}. "
                "Rebuild the embedding index with `--rebuild-index`."
            )
        if use_chunking and expected_chunk_overlap is not None and chunk_overlap != expected_chunk_overlap:
            raise ValueError(
                f"Index chunk_overlap mismatch: index={chunk_overlap} vs expected={expected_chunk_overlap}. "
                "Rebuild the embedding index with `--rebuild-index`."
            )

        return cls(
            articles=articles,
            embeddings=embeddings,
            provider=provider,
            max_chars=int(meta.get("max_chars", 4000)),
            use_chunking=use_chunking,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            chunk_article_indices=chunk_indices,
        )

    def search(self, query: str, top_k: int = 5) -> list[RetrievalHit]:
        """Find the Top-K most similar KB articles via chunk cosine + article Max-Pooling."""
        if not self.articles or top_k <= 0:
            return []

        if hasattr(self.provider, "embed_queries"):
            query_vec = self.provider.embed_queries([query])[0]
        else:
            query_vec = self.provider.embed_texts([query])[0]
        query_vec = np.asarray(query_vec, dtype=np.float32)
        if (query_vec.shape != (self.embeddings.shape[1],)
                or not np.isfinite(query_vec).all() or np.linalg.norm(query_vec) < 1e-12):
            raise ValueError("Invalid query embedding")
        query_vec = self._l2_normalize(query_vec)
        chunk_scores = self.embeddings @ query_vec

        article_scores = np.full(len(self.articles), -np.inf, dtype=np.float32)
        for chunk_idx, art_idx in enumerate(self.chunk_article_indices):
            score = float(chunk_scores[chunk_idx])
            if score > article_scores[art_idx]:
                article_scores[art_idx] = score

        k = min(top_k, len(self.articles))
        ranked_indices = np.argsort(-article_scores, kind="mergesort")[:k]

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
                    score=round(float(article_scores[int(idx)]), 6),
                )
            )
        return hits
