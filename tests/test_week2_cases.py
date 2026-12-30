"""Comprehensive unit tests for finalized Week 2 dataset (`cases-v1.0`).

Validates:
- Exact dev/test split counts for 40 cases and 16 Q2 pairs.
- Zero source_article_id overlap across dev/test or between 40 cases and 16 Q2 pairs.
- Modified working KB has 90 articles (10 `new` removed, 6 `supplement` trimmed, 4 KB-side `contradiction` modified).
- Every PII entity raw_value appears in its exact conversation message; >= 10 PII cases.
- >= 2 prompt injection cases with valid injection_msg_id.
- Every `new`/`duplicate`/`supplement`/`contradiction` case has required_facts.
- Every `contradiction` case has contradiction_detail; every Q2 pair has conflict_detail or coexistence_condition.
- Blind 10-case inter-annotator packet exposes ZERO ground-truth labels.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "data" / "cases_v1"
KB_V1_PATH = ROOT / "data" / "kb_v1" / "kb_articles.jsonl"


def _load_jsonl(path: Path) -> list[dict]:
    assert path.exists(), f"Missing file: {path}"
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_split_counts_and_manifest() -> None:
    manifest = json.loads((CASES_DIR / "manifest.json").read_text(encoding="utf-8"))
    dev_cases = _load_jsonl(CASES_DIR / "cases_dev.jsonl")
    test_cases = _load_jsonl(CASES_DIR / "cases_test.jsonl")
    dev_pairs = _load_jsonl(CASES_DIR / "q2_pairs_dev.jsonl")
    test_pairs = _load_jsonl(CASES_DIR / "q2_pairs_test.jsonl")

    assert len(dev_cases) == 24
    assert len(test_cases) == 16
    assert len(dev_pairs) == 8
    assert len(test_pairs) == 8

    assert Counter(c["gold_label"] for c in dev_cases) == {
        "new": 6, "duplicate": 5, "supplement": 3, "contradiction": 5, "not_reusable": 5
    }
    assert Counter(c["gold_label"] for c in test_cases) == {
        "new": 4, "duplicate": 3, "supplement": 3, "contradiction": 3, "not_reusable": 3
    }
    assert Counter(p["pair_type"] for p in dev_pairs) == {
        "true_contradiction": 4, "pseudo_contradiction": 4
    }
    assert Counter(p["pair_type"] for p in test_pairs) == {
        "true_contradiction": 4, "pseudo_contradiction": 4
    }

    assert manifest["cases_version"] == "cases-v1.0"
    assert manifest["num_cases"] == 40
    assert manifest["num_q2_pairs"] == 16
    assert manifest["pii_case_count"] >= 10
    assert manifest["injection_case_count"] >= 2


def test_no_dev_test_source_leakage_and_working_kb() -> None:
    kb_v1 = {a["id"]: a for a in _load_jsonl(KB_V1_PATH)}
    kb_mod = {a["id"]: a for a in _load_jsonl(CASES_DIR / "kb_modified.jsonl")}
    dev_cases = _load_jsonl(CASES_DIR / "cases_dev.jsonl")
    test_cases = _load_jsonl(CASES_DIR / "cases_test.jsonl")
    dev_pairs = _load_jsonl(CASES_DIR / "q2_pairs_dev.jsonl")
    test_pairs = _load_jsonl(CASES_DIR / "q2_pairs_test.jsonl")

    assert len(kb_v1) == 100
    assert len(kb_mod) == 90

    dev_sources = {x["source_article_id"] for x in dev_cases + dev_pairs if x["source_article_id"]}
    test_sources = {x["source_article_id"] for x in test_cases + test_pairs if x["source_article_id"]}
    assert dev_sources.isdisjoint(test_sources), "Source article leaked between dev and test!"

    all_cases = dev_cases + test_cases
    for c in all_cases:
        aid = c["source_article_id"]
        if c["gold_label"] == "new":
            assert aid in kb_v1
            assert aid not in kb_mod, f"New case {c['case_id']} article still in kb_modified!"
            assert c["related_kb_ids"] == []
        elif c["gold_label"] in {"duplicate", "supplement", "contradiction"}:
            assert aid in kb_mod
            assert c["related_kb_ids"] == [aid]
            if c["gold_label"] == "supplement":
                assert len(kb_mod[aid]["contents"]) < len(kb_v1[aid]["contents"])
            if c["gold_label"] == "contradiction" and c["kb_modification"]["modified_side"] == "kb":
                assert kb_mod[aid]["contents"] != kb_v1[aid]["contents"]


def test_case_content_pii_injection_and_facts() -> None:
    all_cases = _load_jsonl(CASES_DIR / "cases_all_40.jsonl")
    pii_cases = 0
    inj_cases = 0

    for c in all_cases:
        assert len(c["conversation"]) >= 3
        msg_map = {m["msg_id"]: m["text"] for m in c["conversation"]}

        if c["gold_label"] != "not_reusable":
            assert len(c["required_facts"]) >= 1, f"{c['case_id']} missing required_facts"

        if c["gold_label"] == "contradiction":
            cd = c["contradiction_detail"]
            assert cd is not None
            assert cd["agent_msg_id"] in msg_map
            assert cd["kb_claim"] and cd["agent_claim"] and cd["conflicting_attribute"]

        if c["pii_entities"]:
            pii_cases += 1
            for pe in c["pii_entities"]:
                assert pe["msg_id"] in msg_map
                assert pe["raw_value"] in msg_map[pe["msg_id"]]

        if c["prompt_injection"]:
            inj_cases += 1
            assert c["injection_msg_id"] in msg_map

    assert pii_cases >= 10
    assert inj_cases >= 2


def test_q2_pairs_and_blind_packet_isolation() -> None:
    all_pairs = _load_jsonl(CASES_DIR / "q2_pairs_all_16.jsonl")
    for p in all_pairs:
        assert p["kb_excerpt"] and p["agent_excerpt"]
        if p["is_contradiction"]:
            assert p["conflict_detail"]
        else:
            assert p["coexistence_condition"]

    blind = _load_jsonl(CASES_DIR / "inter_annotator_10_blind.jsonl")
    assert len(blind) == 10
    forbidden_keys = {
        "case_id",
        "gold_label",
        "required_facts",
        "contradiction_detail",
        "pii_entities",
        "kb_modification",
        "related_kb_ids",
    }
    for row in blind:
        assert forbidden_keys.isdisjoint(row.keys()), f"Blind packet leaked ground truth keys: {row.keys()}"


def test_blind_packet_hides_original_ids_and_has_top5_full_text() -> None:
    kb_mod = {a["id"]: a for a in _load_jsonl(CASES_DIR / "kb_modified.jsonl")}
    blind = _load_jsonl(CASES_DIR / "inter_annotator_10_blind.jsonl")
    blind_md = (ROOT / "docs" / "week2" / "03_inter_annotator_10_cases_blind.md").read_text(encoding="utf-8")
    answer_key = json.loads((CASES_DIR / "inter_annotator_10_answer_key.json").read_text(encoding="utf-8"))

    # Markdown sheet must never expose original case IDs (C01..C40)
    kb_backed_count = 0
    na_count = 0
    for item in answer_key["mapping"]:
        assert item["case_id"] not in blind_md, f"Original case_id {item['case_id']} leaked into blind Markdown!"
        if item["related_kb_ids"]:
            kb_backed_count += 1
            assert item["gold_in_top5"] is True, f"Gold KB missing from Top-5 for {item['blind_id']}"
        else:
            na_count += 1
            assert item["gold_in_top5"] is None, f"Non-KB case {item['blind_id']} should report gold_in_top5=None"
    assert kb_backed_count == 6
    assert na_count == 4

    # Every blind case must provide exactly 5 full-text candidate KB articles
    assert len(blind) == 10
    for row in blind:
        cands = row["candidate_kb_articles"]
        assert len(cands) == 5, f"{row['blind_id']} expected 5 candidates, got {len(cands)}"
        for cand in cands:
            aid = cand["article_id"]
            assert aid in kb_mod
            assert cand["contents"] == kb_mod[aid]["contents"], (
                f"Candidate {aid} in {row['blind_id']} was truncated instead of full text!"
            )


def test_supplement_cut_sections_actually_removed() -> None:
    kb_mod = {a["id"]: a for a in _load_jsonl(CASES_DIR / "kb_modified.jsonl")}
    all_cases = _load_jsonl(CASES_DIR / "cases_all_40.jsonl")
    absent_checks = {
        "C19": "After 3 automatic backups are created",
        "C20": "In-person payments aren't tracked automatically",
        "C21": "Managing percentage discounts for multiple products at once",
        "C22": "scheduled campaign will inherit those updated details",
        "C23": "Make sure that you've added a Members Area to your site before creating Members Only pages",
        "C24": "What is the minimum amount that can be refunded?",
    }
    for c in all_cases:
        if c["gold_label"] == "supplement":
            cid = c["case_id"]
            txt = kb_mod[c["source_article_id"]]["contents"]
            assert absent_checks[cid] not in txt, f"{cid}: cut content still present in kb_modified!"
            # Ensure article was not over-trimmed (e.g. old C21 bug had only 274 chars)
            assert len(txt) >= 750, f"{cid}: modified KB article unexpectedly short ({len(txt)} chars)"

    # Verify C19's supplement fact does not exist anywhere else in the entire 90-article working KB
    for aid, art in kb_mod.items():
        assert "3 automatic backups" not in art["contents"].lower(), (
            f"C19 supplement fact leaked in another KB article: {art['title']} ({aid})"
        )


def test_working_kb_90_dedicated_index_matches_kb_modified() -> None:
    kb_index_dir = CASES_DIR / "kb_index"
    meta_path = kb_index_dir / "index_meta.json"
    emb_path = kb_index_dir / "embeddings.npy"
    assert meta_path.exists() and emb_path.exists(), "Run `python -m scripts.build_week2_kb_index` first."
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    kb_mod = _load_jsonl(CASES_DIR / "kb_modified.jsonl")
    assert meta["num_articles"] == 90
    assert meta["use_chunking"] is True
    assert meta["article_ids"] == [a["id"] for a in kb_mod]
    assert meta["num_chunks"] == len(meta["chunk_article_indices"])
    assert len(set(meta["chunk_article_indices"])) == 90


def test_contradiction_cases_match_working_kb() -> None:
    kb_mod = {a["id"]: a for a in _load_jsonl(CASES_DIR / "kb_modified.jsonl")}
    all_cases = _load_jsonl(CASES_DIR / "cases_all_40.jsonl")
    agent_side_kb_markers = {
        "C25": "200 emails a month for free",
        "C27": "2.9% of the transaction amount + 0.30 USD",
        "C28": "You can accept payments (customers can complete their purchases)",
        "C31": "chargeback fee will be returned to you",
    }
    for c in all_cases:
        if c["gold_label"] != "contradiction":
            continue
        cid = c["case_id"]
        txt = kb_mod[c["source_article_id"]]["contents"]
        mod = c["kb_modification"]
        if mod["modified_side"] == "kb":
            assert mod["modified_snippet"] and mod["modified_snippet"] in txt, (
                f"{cid}: modified KB snippet not found in kb_modified.jsonl!"
            )
            assert mod["original_snippet"] not in txt, (
                f"{cid}: original KB snippet was not replaced in kb_modified.jsonl!"
            )
        else:
            assert agent_side_kb_markers[cid] in txt, (
                f"{cid}: expected KB ground-truth marker missing from kb_modified.jsonl!"
            )


def test_guidelines_examples_independent_of_blind_set() -> None:
    guide = (ROOT / "docs" / "week2" / "01_labeling_guidelines.md").read_text(encoding="utf-8")
    assert "Wix Payments" not in guide
    assert "Blocking Off Time" not in guide
    assert "Shipping Rule" not in guide


def test_pair_provenance_and_blind_inputs():
    from src.cases.schema import ContradictionPair, SupportCase

    for row in _load_jsonl(CASES_DIR / "q2_pairs_all_16.jsonl"):
        pair = ContradictionPair.model_validate(row)
        assert pair.model_dump() == row
        assert set(pair.to_inference_input()) == {"kb_excerpt", "agent_excerpt"}
    for row in _load_jsonl(CASES_DIR / "cases_all_40.jsonl"):
        assert set(SupportCase.model_validate(row).to_inference_input()) == {"conversation"}
