"""Run Week 1 Top-5 embedding retrieval evaluation on the 20 WixQA questions.

Usage:
    # Real run using V-LLM (Vingroup) configured in `.env`:
    python scripts/eval_week1_retrieval.py

    # Rebuild the embedding index from scratch before evaluating:
    python scripts/eval_week1_retrieval.py --rebuild-index
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.clients.vllm_client import VLLMClient
from src.config import KB_V1_DIR, REPORTS_DIR, load_vllm_config
from src.evaluation.retrieval_eval import evaluate_retrieval, save_eval_report
from src.kb.schema import load_eval_questions, load_kb_articles, load_manifest
from src.retrieval.embedding_retriever import EmbeddingRetriever


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate Top-5 embedding retrieval on 20 WixQA test questions."
    )
    parser.add_argument("--kb-dir", type=Path, default=KB_V1_DIR)
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--rebuild-index",
        action="store_true",
        help="Force rebuilding embeddings.npy even if cached index exists.",
    )
    args = parser.parse_args()

    manifest = load_manifest(args.kb_dir / "manifest.json")
    articles = load_kb_articles(args.kb_dir / "kb_articles.jsonl")
    questions = load_eval_questions(args.kb_dir / "eval_questions_20.jsonl")

    config = load_vllm_config()
    config.validate_for_embedding()
    client = VLLMClient(config)

    emb_file = args.kb_dir / "embeddings.npy"
    if args.rebuild_index or not emb_file.exists():
        print(
            f"Building embedding index for {len(articles)} articles using "
            f"V-LLM model '{config.embedding_model}'..."
        )
        retriever = EmbeddingRetriever.build(articles=articles, provider=client)
        retriever.save_index(args.kb_dir, kb_version=manifest.kb_version)
    else:
        print(f"Loading cached embedding index from {args.kb_dir}...")
        retriever = EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=args.kb_dir,
            provider=client,
            expected_kb_version=manifest.kb_version,
        )

    print(f"Evaluating Top-{args.top_k} retrieval on {len(questions)} questions...")
    report = evaluate_retrieval(
        retriever=retriever,
        questions=questions,
        kb_version=manifest.kb_version,
        dataset_revision=manifest.dataset_revision,
        model_metadata=config.safe_metadata(),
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
