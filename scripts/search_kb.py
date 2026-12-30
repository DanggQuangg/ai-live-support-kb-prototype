"""CLI to search Top-5 most similar KB articles for any user query.

Usage:
    # Default: local BAAI/bge-small-en-v1.5 (no API key needed):
    python scripts/search_kb.py "How do I connect a payment provider to Wix Stores?"

    # Or using V-LLM configured in `.env`:
    python scripts/search_kb.py --provider vllm "How do I connect a payment provider to Wix Stores?"
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.config import (
    DEFAULT_LOCAL_EMBEDDING_MODEL,
    KB_V1_DIR,
    configure_local_cache,
    load_vllm_config,
)

configure_local_cache()

from src.clients.local_embedding import LocalEmbeddingProvider
from src.clients.vllm_client import VLLMClient
from src.kb.schema import load_kb_articles, load_manifest
from src.retrieval.embedding_retriever import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    EmbeddingRetriever,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Search Top-K KB articles by embedding similarity.")
    parser.add_argument("query", type=str, help="User question or support query.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--kb-dir", type=Path, default=KB_V1_DIR)
    parser.add_argument(
        "--provider",
        choices=["local", "vllm"],
        default="local",
        help="Embedding provider: 'local' (BAAI/bge-small-en-v1.5) or 'vllm' (via .env).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_LOCAL_EMBEDDING_MODEL,
        help=f"Local embedding model name (default: {DEFAULT_LOCAL_EMBEDDING_MODEL}).",
    )
    parser.add_argument("--rebuild-index", action="store_true")
    parser.add_argument("--no-chunking", action="store_true")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--chunk-overlap", type=int, default=DEFAULT_CHUNK_OVERLAP)
    args = parser.parse_args()

    manifest = load_manifest(args.kb_dir / "manifest.json")
    articles = load_kb_articles(args.kb_dir / "kb_articles.jsonl")

    if args.provider == "vllm":
        config = load_vllm_config()
        config.validate_for_embedding()
        provider = VLLMClient(config)
    else:
        provider = LocalEmbeddingProvider(model_name=args.model)

    if args.rebuild_index or not (args.kb_dir / "embeddings.npy").exists():
        retriever = EmbeddingRetriever.build(
            articles=articles,
            provider=provider,
            use_chunking=not args.no_chunking,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
        )
        retriever.save_index(args.kb_dir, kb_version=manifest.kb_version)
    else:
        retriever = EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=args.kb_dir,
            provider=provider,
            expected_kb_version=manifest.kb_version,
            expected_use_chunking=not args.no_chunking,
            expected_chunk_size=args.chunk_size,
            expected_chunk_overlap=args.chunk_overlap,
        )

    hits = retriever.search(args.query, top_k=args.top_k)
    print(f"Query: {args.query}\n")
    for hit in hits:
        print(f"#{hit.rank} [score={hit.score:.4f}] ({hit.topic}) {hit.title}")
        print(f"   id={hit.article_id}")
        if hit.url:
            print(f"   url={hit.url}")


if __name__ == "__main__":
    main()
