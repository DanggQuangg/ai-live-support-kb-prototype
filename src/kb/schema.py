"""Pydantic schemas for the Knowledge Base, evaluation questions, and retrieval reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class KBArticle(BaseModel):
    id: str
    title: str
    topic: str
    url: str = ""
    article_type: str = "article"
    contents: str

    def to_embedding_text(self, max_chars: int = 4000) -> str:
        """Format article text for embedding generation."""
        header = f"Topic: {self.topic}\nTitle: {self.title}\n\n"
        body = self.contents.strip()
        full = header + body
        if len(full) > max_chars:
            return full[:max_chars]
        return full


class EvalQuestion(BaseModel):
    question_id: str
    question: str
    answer: str = ""
    gold_article_ids: list[str] = Field(default_factory=list)
    source_subset: str = "wixqa_expertwritten"
    topics: list[str] = Field(default_factory=list)


class KBManifest(BaseModel):
    kb_version: str
    dataset_name: str
    dataset_revision: str
    license: str
    created_at_utc: str
    selection_seed: int
    num_articles: int
    num_eval_questions: int
    topics: dict[str, int]
    notes: str = ""


class RetrievalHit(BaseModel):
    rank: int
    article_id: str
    title: str
    topic: str
    url: str
    score: float


class QuestionEvalDetail(BaseModel):
    question_id: str
    question: str
    gold_article_ids: list[str]
    hit_at_k: bool
    all_gold_found: bool
    first_gold_rank: int | None
    top_k_results: list[RetrievalHit]


class RetrievalEvalReport(BaseModel):
    run_timestamp_utc: str
    kb_version: str
    dataset_revision: str
    top_k: int
    model_metadata: dict[str, Any]
    total_questions: int
    hits_at_k: int
    hit_rate_at_k: float
    all_gold_found_count: int
    mrr_at_k: float
    details: list[QuestionEvalDetail]


def load_kb_articles(path: Path) -> list[KBArticle]:
    articles: list[KBArticle] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                articles.append(KBArticle.model_validate_json(line))
    return articles


def save_kb_articles(articles: list[KBArticle], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for article in articles:
            f.write(article.model_dump_json() + "\n")


def load_eval_questions(path: Path) -> list[EvalQuestion]:
    questions: list[EvalQuestion] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                questions.append(EvalQuestion.model_validate_json(line))
    return questions


def save_eval_questions(questions: list[EvalQuestion], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for q in questions:
            f.write(q.model_dump_json() + "\n")


def load_manifest(path: Path) -> KBManifest:
    return KBManifest.model_validate_json(path.read_text(encoding="utf-8"))


def save_manifest(manifest: KBManifest, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest.model_dump(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
