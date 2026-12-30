"""Unit tests for Week 1 deliverables: KB integrity, V-LLM config, retrieval, and evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import numpy as np
import pytest

from src.clients.local_embedding import LocalEmbeddingProvider
from src.config import (
    DEFAULT_LOCAL_EMBEDDING_MODEL,
    KB_V1_DIR,
    VLLMConfig,
    configure_local_cache,
)
from src.evaluation.retrieval_eval import evaluate_retrieval, save_eval_report
from src.kb.schema import (
    EvalQuestion,
    KBArticle,
    load_eval_questions,
    load_kb_articles,
    load_manifest,
)
from src.retrieval.embedding_retriever import EmbeddingRetriever


class DummyEmbeddingProvider:
    """Deterministic bag-of-keywords embedding provider for offline unit tests."""

    def __init__(self, vocab: list[str]) -> None:
        self.vocab = vocab

    @property
    def model_name(self) -> str:
        return "dummy-test-embedding"

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        rows = []
        for text in texts:
            lower = text.lower()
            vec = [float(lower.count(word)) for word in self.vocab]
            if sum(vec) == 0:
                vec[0] = 1e-6
            rows.append(vec)
        return np.asarray(rows, dtype=np.float32)


def test_frozen_kb_v1_integrity() -> None:
    manifest_path = KB_V1_DIR / "manifest.json"
    if not manifest_path.exists():
        pytest.skip("KB chưa được dựng. Chạy `python scripts/build_kb.py` theo RUNBOOK.md trước.")
    manifest = load_manifest(manifest_path)
    articles = load_kb_articles(KB_V1_DIR / "kb_articles.jsonl")
    questions = load_eval_questions(KB_V1_DIR / "eval_questions_20.jsonl")

    assert manifest.num_articles == 100
    assert len(articles) == 100
    assert len(manifest.topics) == 6
    assert sum(manifest.topics.values()) == 100

    article_ids = {a.id for a in articles}
    assert len(article_ids) == 100  # All unique
    assert all(a.title.strip() and a.contents.strip() for a in articles)

    assert manifest.num_eval_questions == 20
    assert len(questions) == 20
    for q in questions:
        assert q.gold_article_ids, f"Question {q.question_id} missing gold_article_ids"
        for aid in q.gold_article_ids:
            assert aid in article_ids, (
                f"Gold article {aid} for {q.question_id} is missing from kb_articles.jsonl"
            )


def test_vllm_config_validation_and_secret_safety() -> None:
    empty_cfg = VLLMConfig(base_url="", api_key="", chat_model="", embedding_model="")
    with pytest.raises(ValueError, match="VLLM_API_KEY"):
        empty_cfg.validate_for_embedding()
    with pytest.raises(ValueError, match="VLLM_CHAT_MODEL"):
        empty_cfg.validate_for_chat()

    valid_cfg = VLLMConfig(
        base_url="https://vllm.example.internal/v1",
        api_key="super-secret-key-do-not-leak",
        chat_model="vllm-chat",
        embedding_model="vllm-embed",
    )
    valid_cfg.validate_for_embedding()
    valid_cfg.validate_for_chat()

    meta = valid_cfg.safe_metadata()
    assert "super-secret-key-do-not-leak" not in str(meta)
    assert meta["embedding_model"] == "vllm-embed"
    assert meta["chat_model"] == "vllm-chat"


def test_embedding_retriever_ranking_and_persistence(tmp_path: Path) -> None:
    articles = [
        KBArticle(id="a1", title="Wix Payments: Verification", topic="Wix Payments", contents="payments verification payout"),
        KBArticle(id="a2", title="Wix Stores: Shipping Rules", topic="Wix Stores", contents="shipping tax delivery store"),
        KBArticle(id="a3", title="Wix Bookings: Calendar Sync", topic="Wix Bookings", contents="calendar sync booking google"),
    ]
    provider = DummyEmbeddingProvider(["payments", "verification", "shipping", "calendar", "booking"])

    retriever = EmbeddingRetriever.build(articles=articles, provider=provider)
    hits = retriever.search("payments verification", top_k=2)

    assert len(hits) == 2
    assert hits[0].article_id == "a1"
    assert hits[0].rank == 1
    assert hits[0].score > hits[1].score

    # Save & reload index
    retriever.save_index(tmp_path, kb_version="test-v1")
    reloaded = EmbeddingRetriever.load_index(
        articles=articles,
        index_dir=tmp_path,
        provider=provider,
        expected_kb_version="test-v1",
    )
    hits_reloaded = reloaded.search("calendar booking", top_k=1)
    assert hits_reloaded[0].article_id == "a3"

    # Version mismatch should raise
    with pytest.raises(ValueError, match="version mismatch"):
        EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=tmp_path,
            provider=provider,
            expected_kb_version="wrong-version",
        )


def test_retrieval_evaluation_metrics_and_report(tmp_path: Path) -> None:
    articles = [
        KBArticle(id="a1", title="Payments", topic="Wix Payments", contents="payments verification"),
        KBArticle(id="a2", title="Shipping", topic="Wix Stores", contents="shipping delivery"),
        KBArticle(id="a3", title="Bookings", topic="Wix Bookings", contents="booking calendar"),
    ]
    provider = DummyEmbeddingProvider(["payments", "shipping", "booking"])
    retriever = EmbeddingRetriever.build(articles=articles, provider=provider)

    questions = [
        EvalQuestion(question_id="q1", question="payments", gold_article_ids=["a1"]),
        EvalQuestion(question_id="q2", question="shipping", gold_article_ids=["a3"]),  # deliberate miss at top_k=1
    ]

    report = evaluate_retrieval(
        retriever=retriever,
        questions=questions,
        kb_version="test-v1",
        dataset_revision="rev-test",
        model_metadata={"provider": "V-LLM (Vingroup)", "embedding_model": "dummy"},
        top_k=1,
    )

    assert report.total_questions == 2
    assert report.hits_at_k == 1
    assert report.hit_rate_at_k == 0.5
    assert report.mrr_at_k == 0.5
    assert report.details[0].first_gold_rank == 1
    assert report.details[1].first_gold_rank is None

    json_path = tmp_path / "eval.json"
    md_path = tmp_path / "eval.md"
    save_eval_report(report, json_path=json_path, md_path=md_path)

    assert json_path.exists()
    md_text = md_path.read_text(encoding="utf-8")
    assert "1/2" in md_text
    assert "test-v1" in md_text


def test_chunking_and_max_pooling_finds_late_content(tmp_path: Path) -> None:
    filler = "general overview text " * 250  # > 5000 chars, well beyond 512 tokens
    articles = [
        KBArticle(
            id="long1",
            title="CMS: Backups",
            topic="CMS",
            contents=filler + " csv import creates automatic manual backup limit",
        ),
        KBArticle(
            id="short2",
            title="Wix Stores: Shipping",
            topic="Wix Stores",
            contents="shipping delivery rules taxes",
        ),
    ]
    provider = DummyEmbeddingProvider(["csv", "backup", "shipping", "general"])

    retriever = EmbeddingRetriever.build(
        articles=articles,
        provider=provider,
        use_chunking=True,
        chunk_size=1200,
        chunk_overlap=200,
    )
    assert retriever.num_chunks > len(articles)

    hits = retriever.search("csv backup", top_k=2)
    assert hits[0].article_id == "long1"
    assert hits[0].score > hits[1].score

    # Persistence round-trip for chunked index
    retriever.save_index(tmp_path, kb_version="chunk-v1")
    reloaded = EmbeddingRetriever.load_index(
        articles=articles,
        index_dir=tmp_path,
        provider=provider,
        expected_kb_version="chunk-v1",
    )
    assert reloaded.use_chunking is True
    assert reloaded.num_chunks == retriever.num_chunks
    assert reloaded.search("csv backup", top_k=1)[0].article_id == "long1"

    # Chunking mode mismatch should raise
    with pytest.raises(ValueError, match="chunking mode mismatch"):
        EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=tmp_path,
            provider=provider,
            expected_kb_version="chunk-v1",
            expected_use_chunking=False,
        )

    # Embedding model mismatch should raise
    class OtherModelProvider(DummyEmbeddingProvider):
        @property
        def model_name(self) -> str:
            return "other-embedding-model"

    with pytest.raises(ValueError, match="embedding_model mismatch"):
        EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=tmp_path,
            provider=OtherModelProvider(["csv", "backup"]),
            expected_kb_version="chunk-v1",
        )

    # Chunk size mismatch should raise
    with pytest.raises(ValueError, match="chunk_size mismatch"):
        EmbeddingRetriever.load_index(
            articles=articles,
            index_dir=tmp_path,
            provider=provider,
            expected_kb_version="chunk-v1",
            expected_chunk_size=800,
        )

    # Content fingerprint mismatch should raise when article text changes with same ID
    mutated = [
        KBArticle(id="long1", title="CMS: Backups", topic="CMS", contents="completely modified body"),
        articles[1],
    ]
    with pytest.raises(ValueError, match="content_fingerprint mismatch"):
        EmbeddingRetriever.load_index(
            articles=mutated,
            index_dir=tmp_path,
            provider=provider,
            expected_kb_version="chunk-v1",
        )

    # NaN embeddings should be rejected
    bad_emb = np.array([[np.nan, 1.0], [1.0, 0.0]], dtype=np.float32)
    with pytest.raises(ValueError, match="NaN or Inf"):
        EmbeddingRetriever(articles=articles, embeddings=bad_emb, provider=provider, use_chunking=False)

    # Adversarial punctuation-heavy text must be split under conservative token budget
    from src.retrieval.embedding_retriever import chunk_article, estimate_wordpiece_tokens

    punct_art = KBArticle(
        id="punct1",
        title="Adversarial",
        topic="CMS",
        contents=("a/b/c?x=1&y=2! " * 120),
    )
    punct_chunks = chunk_article(punct_art, chunk_size=1200, chunk_overlap=200)
    assert len(punct_chunks) >= 2
    assert all(estimate_wordpiece_tokens(ch) <= 450 for ch in punct_chunks)


def test_local_cache_and_bge_provider_metadata() -> None:
    cache_dir = configure_local_cache()
    assert cache_dir.exists()

    provider = LocalEmbeddingProvider()
    assert provider.model_name == DEFAULT_LOCAL_EMBEDDING_MODEL
    meta = provider.safe_metadata()
    assert meta["embedding_model"] == "BAAI/bge-small-en-v1.5"
    assert "FastEmbed" in meta["provider"]


def test_index_integrity_and_topic(tmp_path):
    articles = [KBArticle(id="1", title="Title", topic="CMS", contents="text")]
    provider = DummyEmbeddingProvider(["text"])
    with pytest.raises(ValueError, match="Zero embedding"):
        EmbeddingRetriever(articles, np.zeros((1, 2)), provider)
    index = EmbeddingRetriever.build(articles, provider)
    index.save_index(tmp_path, kb_version="test")
    changed = [articles[0].model_copy(update={"topic": "Payments"})]
    with pytest.raises(ValueError, match="content_fingerprint"):
        EmbeddingRetriever.load_index(changed, tmp_path, provider)
    path = tmp_path / "index_meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    for key in ("content_fingerprint", "embedding_dim", "index_schema_version", "token_budget"):
        path.write_text(json.dumps({k: v for k, v in meta.items() if k != key}), encoding="utf-8")
        with pytest.raises(ValueError):
            EmbeddingRetriever.load_index(articles, tmp_path, provider)


def test_real_bge_budget_and_long_query(monkeypatch):
    from src.config import FASTEMBED_CACHE_DIR
    from src.retrieval.embedding_retriever import chunk_article

    if not list(FASTEMBED_CACHE_DIR.glob("*bge-small*/snapshots/*/tokenizer.json")):
        pytest.skip("Local BGE cache unavailable")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    provider = LocalEmbeddingProvider()
    for text in ("abc123xyz " * 150, "0123456789 " * 120, "a_b_c_d_e_f " * 110):
        article = KBArticle(id="1", title="Title", topic="CMS", contents=text)
        assert provider.count_tokens(text) > 512
        chunks = chunk_article(article, count_tokens=provider.count_tokens)
        assert max(map(provider.count_tokens, chunks)) <= 420
        assert provider._get_model().model.tokenizer.truncation["max_length"] == 512
        with pytest.raises(ValueError, match="exceeding"):
            provider.embed_queries([text])
    for filename in (KB_V1_DIR / "kb_articles.jsonl", KB_V1_DIR.parent / "cases_v1/kb_modified.jsonl"):
        for article in load_kb_articles(filename):
            chunks = chunk_article(article, count_tokens=provider.count_tokens)
            assert all(provider.count_tokens(c) <= 420 for c in chunks)


def test_week1_report_ranks():
    reports = KB_V1_DIR.parents[1] / "reports"
    data = json.loads((reports / "week1_retrieval_eval.json").read_text(encoding="utf-8"))
    summary = (reports / "TUAN1_PHAM-DANG-QUANG.md").read_text(encoding="utf-8")
    # The authored report records the original run. Replays have a different timestamp.
    generated = (reports / "week1_retrieval_eval.md").read_text(encoding="utf-8")
    assert data["run_timestamp_utc"] in generated
    assert generated.split("## Chi tiết từng câu hỏi", 1)[1].strip() in summary
    for item in data["details"]:
        row = next(line for line in summary.splitlines()
                   if line.startswith("| ") and item["question_id"] in line)
        assert row.split("|")[4].strip() == str(item["first_gold_rank"] or "-")
