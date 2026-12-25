"""CLI to search Top-5 most similar KB articles for any user query via V-LLM embeddings.

Usage:
    python scripts/search_kb.py "How do I connect a payment provider to Wix Stores?"
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.clients.vllm_client import VLLMClient
from src.config import KB_V1_DIR, load_vllm_config
from src.kb.schema import load_kb_articles, load_manifest
from src.retrieval.embedding_retriever import EmbeddingRetriever


def main() -> None:
    parser = argparse.ArgumentParser(description="Search Top-K KB articles by embedding similarity.")
    parser.add_argument("query", type=str, help="User question or support query.")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--kb-dir", type=Path, default=KB_V1_DIR)
    parser.add_argument("--rebuild-index", action="store_true")
    args = parser.parse_args()

    manifest = load_manifest(args.kb_dir / "manifest.json")
    articles = load_kb_articles(args.kb_dir / "kb_articles.jsonl")

    config = load_vllm_config()
    config.validate_for_embedding()
    client = VLLMClient(config)

    if args.rebuild_index or not (args.kb_dir / "embeddings.npy").exists():
        retriever = EmbeddingRetriever.build(articles=articles, provider=client)
        retriever.save_index(args.kb_dir, kb_version=manifest.kb_version)
    else:
        retriever = EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=args.kb_dir,
            provider=client,
            expected_kb_version=manifest.kb_version,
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
