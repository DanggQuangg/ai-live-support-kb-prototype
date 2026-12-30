"""Evaluation logic for Top-K KB retrieval (Week 1 deliverable)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.kb.schema import (
    EvalQuestion,
    QuestionEvalDetail,
    RetrievalEvalReport,
)
from src.retrieval.embedding_retriever import EmbeddingRetriever


def evaluate_retrieval(
    retriever: EmbeddingRetriever,
    questions: list[EvalQuestion],
    *,
    kb_version: str,
    dataset_revision: str,
    model_metadata: dict[str, Any],
    top_k: int = 5,
) -> RetrievalEvalReport:
    """Evaluate Top-K retrieval on a set of labeled questions."""
    details: list[QuestionEvalDetail] = []
    hits_at_k = 0
    all_gold_found_count = 0
    rr_sum = 0.0

    for q in questions:
        retrieved = retriever.search(q.question, top_k=top_k)
        retrieved_ids = [hit.article_id for hit in retrieved]
        gold_set = set(q.gold_article_ids)

        first_gold_rank: int | None = None
        for hit in retrieved:
            if hit.article_id in gold_set:
                first_gold_rank = hit.rank
                break

        hit_flag = first_gold_rank is not None
        all_found_flag = bool(gold_set) and gold_set.issubset(set(retrieved_ids))

        if hit_flag and first_gold_rank is not None:
            hits_at_k += 1
            rr_sum += 1.0 / first_gold_rank
        if all_found_flag:
            all_gold_found_count += 1

        details.append(
            QuestionEvalDetail(
                question_id=q.question_id,
                question=q.question,
                gold_article_ids=q.gold_article_ids,
                hit_at_k=hit_flag,
                all_gold_found=all_found_flag,
                first_gold_rank=first_gold_rank,
                top_k_results=retrieved,
            )
        )

    total = len(questions)
    hit_rate = (hits_at_k / total) if total > 0 else 0.0
    mrr = (rr_sum / total) if total > 0 else 0.0

    return RetrievalEvalReport(
        run_timestamp_utc=datetime.now(timezone.utc).isoformat(),
        kb_version=kb_version,
        dataset_revision=dataset_revision,
        top_k=top_k,
        model_metadata=model_metadata,
        total_questions=total,
        hits_at_k=hits_at_k,
        hit_rate_at_k=round(hit_rate, 4),
        all_gold_found_count=all_gold_found_count,
        mrr_at_k=round(mrr, 4),
        details=details,
    )


def save_eval_report(
    report: RetrievalEvalReport,
    json_path: Path,
    md_path: Path,
) -> None:
    """Save retrieval evaluation report in both JSON and Markdown formats."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(report.model_dump(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    lines = [
        f"# Báo cáo đánh giá truy vấn Top-{report.top_k} (Tuần 1)",
        "",
        "## Cấu hình lượt chạy",
        f"- **Thời gian (UTC):** `{report.run_timestamp_utc}`",
        f"- **Phiên bản KB:** `{report.kb_version}`",
        f"- **Revision WixQA:** `{report.dataset_revision}`",
        f"- **Provider:** `{report.model_metadata.get('provider', 'unknown')}`",
        f"- **Embedding model:** `{report.model_metadata.get('embedding_model', 'unknown')}`",
        f"- **Chunking:** `{report.model_metadata.get('use_chunking', False)}` "
        f"(size=`{report.model_metadata.get('chunk_size', '-')}`, "
        f"overlap=`{report.model_metadata.get('chunk_overlap', '-')}`, "
        f"chunks=`{report.model_metadata.get('num_chunks', '-')}`)",
        "",
        "## Kết quả tổng hợp",
        f"- **Số câu có bài đúng trong Top-{report.top_k} (Hit@{report.top_k}):** **{report.hits_at_k}/{report.total_questions}** ({report.hit_rate_at_k * 100:.1f}%)",
        f"- **Số câu tìm đủ tất cả bài đúng trong Top-{report.top_k}:** **{report.all_gold_found_count}/{report.total_questions}**",
        f"- **MRR@{report.top_k}:** `{report.mrr_at_k:.4f}`",
        "",
        "## Chi tiết từng câu hỏi",
        "| STT | Question ID | Hit@5 | Rank bài đúng đầu tiên | Câu hỏi |",
        "|---:|---|:---:|:---:|---|",
    ]

    for idx, d in enumerate(report.details, start=1):
        hit_str = "Đúng" if d.hit_at_k else "Trượt"
        rank_str = str(d.first_gold_rank) if d.first_gold_rank is not None else "-"
        q_short = d.question.replace("|", "\\|").replace("\n", " ")
        if len(q_short) > 90:
            q_short = q_short[:87] + "..."
        lines.append(f"| {idx} | `{d.question_id}` | {hit_str} | {rank_str} | {q_short} |")

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
