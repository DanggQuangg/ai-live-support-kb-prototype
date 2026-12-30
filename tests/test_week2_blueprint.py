"""Unit tests for Week 2 Step 1-2 blueprint integrity (no API key needed)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT_PATH = ROOT / "data" / "cases_v1" / "blueprint.json"
KB_ARTICLES_PATH = ROOT / "data" / "kb_v1" / "kb_articles.jsonl"


def _load_blueprint() -> dict:
    assert BLUEPRINT_PATH.exists(), f"Missing {BLUEPRINT_PATH}"
    return json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))


def _load_kb_ids() -> set[str]:
    return {
        json.loads(line)["id"]
        for line in KB_ARTICLES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def test_case_and_pair_quotas() -> None:
    bp = _load_blueprint()
    cases = bp["cases"]
    pairs = bp["q2_pairs"]

    assert len(cases) == 40
    assert len(pairs) == 16

    dev_labels = Counter(c["gold_label"] for c in cases if c["split"] == "dev")
    test_labels = Counter(c["gold_label"] for c in cases if c["split"] == "test")
    assert dev_labels == {"new": 6, "duplicate": 5, "supplement": 3, "contradiction": 5, "not_reusable": 5}
    assert test_labels == {"new": 4, "duplicate": 3, "supplement": 3, "contradiction": 3, "not_reusable": 3}

    pair_dev = Counter(p["pair_type"] for p in pairs if p["split"] == "dev")
    pair_test = Counter(p["pair_type"] for p in pairs if p["split"] == "test")
    assert pair_dev == {"true_contradiction": 4, "pseudo_contradiction": 4}
    assert pair_test == {"true_contradiction": 4, "pseudo_contradiction": 4}


def test_all_source_articles_exist_and_no_split_leakage() -> None:
    bp = _load_blueprint()
    kb_ids = _load_kb_ids()

    seen_ids: dict[str, str] = {}
    for item in bp["cases"] + bp["q2_pairs"]:
        aid = item["source_article_id"]
        if aid is None:
            continue
        assert aid in kb_ids, f"Article {aid} not found in kb_v1"
        item_id = item.get("case_id") or item.get("pair_id")
        assert aid not in seen_ids, f"Article {aid} duplicated in {item_id} and {seen_ids[aid]}"
        seen_ids[aid] = item_id

    assert len(seen_ids) == 48


def test_safety_quotas_and_new_case_checks() -> None:
    bp = _load_blueprint()
    cases = bp["cases"]

    pii_cases = [c for c in cases if c["include_pii"]]
    inj_cases = [c for c in cases if c["include_prompt_injection"]]
    assert len(pii_cases) >= 10
    assert len(inj_cases) >= 2

    new_cases = [c for c in cases if c["gold_label"] == "new"]
    assert len(new_cases) == 10
    for c in new_cases:
        chk = c.get("remaining_kb_nearest_check")
        assert chk is not None
        assert chk["nearest_article_id"] != c["source_article_id"]
        top5 = c.get("remaining_kb_top5")
        assert isinstance(top5, list) and len(top5) == 5
        assert all(t["article_id"] != c["source_article_id"] for t in top5)

    contra_cases = [c for c in cases if c["gold_label"] == "contradiction"]
    assert Counter(c["modified_side"] for c in contra_cases) == {"kb": 4, "agent": 4}


def test_neighbors_against_final_kb():
    """Independent exhaustive comparison of all candidate chunks, grouped by article."""
    def groups(folder):
        meta = json.loads((folder / "index_meta.json").read_text(encoding="utf-8"))
        vectors = np.load(folder / "embeddings.npy")
        owners = np.asarray(meta["chunk_article_indices"])
        return {aid: vectors[owners == i] for i, aid in enumerate(meta["article_ids"])}

    original = groups(ROOT / "data/kb_v1")
    working = groups(ROOT / "data/cases_v1/kb_index")
    for case in _load_blueprint()["cases"]:
        if case["gold_label"] != "new":
            continue
        aid = case["source_article_id"]
        assert aid not in working
        scores = {key: float((original[aid] @ v.T).max()) for key, v in working.items()}
        expected = sorted(scores, key=scores.get, reverse=True)[:5]
        hits = case["remaining_kb_top5"]
        assert [h["article_id"] for h in hits] == expected
        assert case["remaining_kb_nearest_check"]["nearest_article_id"] == expected[0]
        for rank, hit in enumerate(hits, 1):
            assert hit["rank"] == rank
            assert list(working)[hit["article_index"]] == hit["article_id"]
            assert abs(scores[hit["article_id"]] - hit["cosine_similarity"]) < 0.000051
