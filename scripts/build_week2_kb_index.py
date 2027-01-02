"""Build a dedicated chunked embedding index for the Week 2 90-article working KB
(`data/cases_v1/kb_modified.jsonl`) stored separately in `data/cases_v1/kb_index/`.

Keeps the frozen 100-article `data/kb_v1/` index completely separate from the
90-article working KB used by the Week 3-5 prototype pipeline.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.config import (
    DATA_DIR,
    DEFAULT_LOCAL_EMBEDDING_MODEL,
    configure_local_cache,
)

configure_local_cache()

from src.clients.local_embedding import LocalEmbeddingProvider
from src.kb.schema import load_kb_articles
from src.retrieval.embedding_retriever import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    EmbeddingRetriever,
)

CASES_DIR = DATA_DIR / "cases_v1"
KB_MOD_PATH = CASES_DIR / "kb_modified.jsonl"
KB_MOD_INDEX_DIR = CASES_DIR / "kb_index"
WORKING_KB_VERSION = "cases-v1.0-kb90"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build chunked embedding index for 90-article working KB.")
    parser.add_argument("--model", type=str, default=DEFAULT_LOCAL_EMBEDDING_MODEL)
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=DEFAULT_CHUNK_OVERLAP)
    args = parser.parse_args()

    articles = load_kb_articles(KB_MOD_PATH)
    provider = LocalEmbeddingProvider(model_name=args.model)
    print(
        f"Building dedicated working KB index for {len(articles)} articles "
        f"[chunk_size={args.chunk_size}, overlap={args.chunk_overlap}]..."
    )
    retriever = EmbeddingRetriever.build(
        articles=articles,
        provider=provider,
        use_chunking=True,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
    )
    retriever.save_index(KB_MOD_INDEX_DIR, kb_version=WORKING_KB_VERSION)
    print(f"Saved working KB index ({retriever.num_chunks} chunks) -> {KB_MOD_INDEX_DIR}")


if __name__ == "__main__":
    main()
