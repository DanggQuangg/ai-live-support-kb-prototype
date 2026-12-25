"""Build and freeze the Week 1 WixQA Knowledge Base (~100 articles, 6 topics)
and 20 evaluation questions.

Usage:
    python scripts/build_kb.py

Reproducibility:
    - Pins exact HuggingFace dataset revision SHA of `Wix/WixQA` (MIT license).
    - Uses fixed random seed (42) and deterministic sorting.
    - Writes `data/kb_v1/kb_articles.jsonl`, `data/kb_v1/eval_questions_20.jsonl`,
      and `data/kb_v1/manifest.json`.
"""

from __future__ import annotations

import argparse
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from src.config import KB_V1_DIR, configure_local_cache

configure_local_cache()

from datasets import load_dataset
from src.kb.schema import (
    EvalQuestion,
    KBArticle,
    KBManifest,
    save_eval_questions,
    save_kb_articles,
    save_manifest,
)

DATASET_NAME = "Wix/WixQA"
DATASET_REVISION = "d662dc42479c14e202eccd832f8c4b66a035c4cc"
KB_VERSION = "wixqa-kb-v1.0"
DEFAULT_SEED = 42

# 6 well-represented Wix support topics summing to 100 articles
TOPIC_QUOTAS: dict[str, int] = {
    "Wix Editor": 17,
    "Wix Stores": 17,
    "Wix Bookings": 17,
    "CMS": 17,
    "Email Marketing": 16,
    "Wix Payments": 16,
}

TARGET_EVAL_QUESTIONS = 20


def extract_topic(title: str) -> str:
    if ":" in title:
        return title.split(":", 1)[0].strip()
    return "Other"


def build_kb_v1(output_dir: Path = KB_V1_DIR, seed: int = DEFAULT_SEED) -> KBManifest:
    rng = random.Random(seed)

    print(f"[1/4] Loading {DATASET_NAME} (revision={DATASET_REVISION})...")
    kb_ds = load_dataset(
        DATASET_NAME,
        "wix_kb_corpus",
        split="train",
        revision=DATASET_REVISION,
    )
    qa_ds = load_dataset(
        DATASET_NAME,
        "wixqa_expertwritten",
        split="train",
        revision=DATASET_REVISION,
    )

    # Index eligible KB articles (only `article` type in the 6 selected topics)
    by_id: dict[str, KBArticle] = {}
    by_topic: dict[str, list[KBArticle]] = defaultdict(list)

    for row in kb_ds:
        if row.get("article_type") != "article":
            continue
        title = (row.get("title") or "").strip()
        contents = (row.get("contents") or "").strip()
        if not title or not contents:
            continue
        topic = extract_topic(title)
        if topic not in TOPIC_QUOTAS:
            continue

        article = KBArticle(
            id=str(row["id"]),
            title=title,
            topic=topic,
            url=str(row.get("url") or ""),
            article_type=str(row.get("article_type") or "article"),
            contents=contents,
        )
        by_id[article.id] = article
        by_topic[topic].append(article)

    for topic in by_topic:
        by_topic[topic].sort(key=lambda a: a.id)

    print("[2/4] Selecting 20 evaluation questions from wixqa_expertwritten...")
    # Keep questions whose gold article_ids all exist in our 6-topic pool
    candidate_questions_by_topic: dict[str, list[EvalQuestion]] = defaultdict(list)
    for idx, row in enumerate(qa_ds):
        raw_ids = [str(aid) for aid in (row.get("article_ids") or [])]
        if not raw_ids or not all(aid in by_id for aid in raw_ids):
            continue
        topics = sorted({by_id[aid].topic for aid in raw_ids})
        primary_topic = topics[0]
        candidate_questions_by_topic[primary_topic].append(
            EvalQuestion(
                question_id=f"wixqa_exp_{idx:03d}",
                question=str(row["question"]).strip(),
                answer=str(row.get("answer") or "").strip(),
                gold_article_ids=raw_ids,
                source_subset="wixqa_expertwritten",
                topics=topics,
            )
        )

    # Deterministic stratified round-robin selection of 20 questions across topics
    for topic in candidate_questions_by_topic:
        candidate_questions_by_topic[topic].sort(key=lambda q: q.question_id)
        rng.shuffle(candidate_questions_by_topic[topic])

    selected_questions: list[EvalQuestion] = []
    topic_order = list(TOPIC_QUOTAS.keys())
    pointers = {t: 0 for t in topic_order}

    while len(selected_questions) < TARGET_EVAL_QUESTIONS:
        progressed = False
        for topic in topic_order:
            pool = candidate_questions_by_topic.get(topic, [])
            if pointers[topic] < len(pool) and len(selected_questions) < TARGET_EVAL_QUESTIONS:
                selected_questions.append(pool[pointers[topic]])
                pointers[topic] += 1
                progressed = True
        if not progressed:
            break

    if len(selected_questions) < TARGET_EVAL_QUESTIONS:
        raise RuntimeError(
            f"Expected {TARGET_EVAL_QUESTIONS} eval questions, found only {len(selected_questions)}."
        )

    selected_questions.sort(key=lambda q: q.question_id)

    print("[3/4] Selecting 100 KB articles (including all gold articles for the 20 eval questions)...")
    required_ids_by_topic: dict[str, set[str]] = defaultdict(set)
    for q in selected_questions:
        for aid in q.gold_article_ids:
            art = by_id[aid]
            required_ids_by_topic[art.topic].add(aid)

    selected_articles: list[KBArticle] = []
    topic_counts: dict[str, int] = {}

    for topic, quota in TOPIC_QUOTAS.items():
        req_ids = sorted(required_ids_by_topic.get(topic, set()))
        if len(req_ids) > quota:
            raise RuntimeError(
                f"Topic '{topic}' requires {len(req_ids)} gold articles, exceeding quota {quota}."
            )
        chosen = [by_id[aid] for aid in req_ids]
        remaining_pool = [a for a in by_topic[topic] if a.id not in required_ids_by_topic[topic]]
        rng.shuffle(remaining_pool)
        needed = quota - len(chosen)
        chosen.extend(remaining_pool[:needed])
        chosen.sort(key=lambda a: a.id)

        selected_articles.extend(chosen)
        topic_counts[topic] = len(chosen)

    selected_articles.sort(key=lambda a: (a.topic, a.id))

    print(f"[4/4] Saving frozen KB snapshot to {output_dir}...")
    output_dir.mkdir(parents=True, exist_ok=True)
    save_kb_articles(selected_articles, output_dir / "kb_articles.jsonl")
    save_eval_questions(selected_questions, output_dir / "eval_questions_20.jsonl")

    manifest = KBManifest(
        kb_version=KB_VERSION,
        dataset_name=DATASET_NAME,
        dataset_revision=DATASET_REVISION,
        license="MIT",
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        selection_seed=seed,
        num_articles=len(selected_articles),
        num_eval_questions=len(selected_questions),
        topics=topic_counts,
        notes=(
            "Frozen 100-article WixQA subset across 6 topics (article_type='article' only). "
            "All gold article_ids of the 20 wixqa_expertwritten evaluation questions are "
            "guaranteed to be present in this KB."
        ),
    )
    save_manifest(manifest, output_dir / "manifest.json")

    print(
        f"Done! Saved {manifest.num_articles} articles and {manifest.num_eval_questions} eval questions."
    )
    print(f"Topics breakdown: {manifest.topics}")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build frozen WixQA 100-article KB (v1.0).")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=KB_V1_DIR,
        help="Directory to write kb_articles.jsonl, eval_questions_20.jsonl, and manifest.json.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help="Random seed for deterministic sampling (default: 42).",
    )
    args = parser.parse_args()
    build_kb_v1(output_dir=args.output_dir, seed=args.seed)


if __name__ == "__main__":
    main()
