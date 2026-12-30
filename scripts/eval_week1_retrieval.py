"""Run Week 1 Top-5 embedding retrieval evaluation on the 20 WixQA questions.

Usage:
    # Default: local BAAI/bge-small-en-v1.5 via FastEmbed (no API key needed):
    python scripts/eval_week1_retrieval.py --rebuild-index

    # Or using V-LLM (Vingroup) configured in `.env`:
    python scripts/eval_week1_retrieval.py --provider vllm --rebuild-index
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.config import (
    DEFAULT_LOCAL_EMBEDDING_MODEL,
    KB_V1_DIR,
    REPORTS_DIR,
    configure_local_cache,
    load_vllm_config,
)

configure_local_cache()

from src.clients.local_embedding import LocalEmbeddingProvider
from src.clients.vllm_client import VLLMClient
from src.evaluation.retrieval_eval import evaluate_retrieval, save_eval_report
from src.kb.schema import load_eval_questions, load_kb_articles, load_manifest
from src.retrieval.embedding_retriever import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    EmbeddingRetriever,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate Top-5 embedding retrieval on 20 WixQA test questions."
    )
    parser.add_argument("--kb-dir", type=Path, default=KB_V1_DIR)
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR)
    parser.add_argument("--top-k", type=int, default=5)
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
    parser.add_argument(
        "--rebuild-index",
        action="store_true",
        help="Force rebuilding embeddings.npy even if cached index exists.",
    )
    parser.add_argument(
        "--no-chunking",
        action="store_true",
        help="Disable chunking + max-pooling (use legacy 1-vector-per-article mode).",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help=f"Chunk size in characters (default: {DEFAULT_CHUNK_SIZE}).",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=DEFAULT_CHUNK_OVERLAP,
        help=f"Chunk overlap in characters (default: {DEFAULT_CHUNK_OVERLAP}).",
    )
    args = parser.parse_args()

    manifest = load_manifest(args.kb_dir / "manifest.json")
    articles = load_kb_articles(args.kb_dir / "kb_articles.jsonl")
    questions = load_eval_questions(args.kb_dir / "eval_questions_20.jsonl")

    if args.provider == "vllm":
        config = load_vllm_config()
        config.validate_for_embedding()
        provider = VLLMClient(config)
        model_metadata = config.safe_metadata()
    else:
        provider = LocalEmbeddingProvider(model_name=args.model)
        model_metadata = provider.safe_metadata()

    use_chunking = not args.no_chunking
    emb_file = args.kb_dir / "embeddings.npy"
    if args.rebuild_index or not emb_file.exists():
        mode_desc = (
            f"chunked (size={args.chunk_size}, overlap={args.chunk_overlap})"
            if use_chunking
            else "document-level (no chunking)"
        )
        print(
            f"Building embedding index for {len(articles)} articles [{mode_desc}] using "
            f"{model_metadata['provider']} model '{provider.model_name}'..."
        )
        retriever = EmbeddingRetriever.build(
            articles=articles,
            provider=provider,
            use_chunking=use_chunking,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
        )
        retriever.save_index(args.kb_dir, kb_version=manifest.kb_version)
    else:
        print(f"Loading cached embedding index from {args.kb_dir}...")
        retriever = EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=args.kb_dir,
            provider=provider,
            expected_kb_version=manifest.kb_version,
            expected_use_chunking=use_chunking,
            expected_chunk_size=args.chunk_size,
            expected_chunk_overlap=args.chunk_overlap,
        )

    model_metadata["model_revision"] = getattr(provider, "model_revision", None)
    model_metadata["use_chunking"] = retriever.use_chunking
    model_metadata["chunk_size"] = retriever.chunk_size
    model_metadata["chunk_overlap"] = retriever.chunk_overlap
    model_metadata["num_chunks"] = retriever.num_chunks

    print(f"Evaluating Top-{args.top_k} retrieval on {len(questions)} questions...")
    report = evaluate_retrieval(
        retriever=retriever,
        questions=questions,
        kb_version=manifest.kb_version,
        dataset_revision=manifest.dataset_revision,
        model_metadata=model_metadata,
        top_k=args.top_k,
    )

    json_path = args.reports_dir / "week1_retrieval_eval.json"
    md_path = args.reports_dir / "week1_retrieval_eval.md"
    save_eval_report(report, json_path=json_path, md_path=md_path)

    print("=" * 60)
    print(
        f"Hit@{args.top_k}: {report.hits_at_k}/{report.total_questions} "
        f"({report.hit_rate_at_k * 100:.1f}%)"
    )
    print(f"All-gold-found@{args.top_k}: {report.all_gold_found_count}/{report.total_questions}")
    print(f"MRR@{args.top_k}: {report.mrr_at_k:.4f}")
    print(f"Reports written to:\n  - {json_path}\n  - {md_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
