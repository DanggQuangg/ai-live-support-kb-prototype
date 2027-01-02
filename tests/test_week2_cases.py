"""Comprehensive unit tests for finalized Week 2 dataset (`cases-v1.0`).

Validates:
- Exact dev/test split counts for 40 cases and 22 Q2 pairs.
- Zero source_article_id overlap across dev/test or between 40 cases and 22 Q2 pairs.
- Modified working KB has 90 articles (10 `new` removed, 6 `supplement` trimmed, 4 KB-side `contradiction` modified + synced companion edits).
- Every PII entity raw_value appears in its exact conversation message; >= 10 PII cases incl. PASSWORD/TOKEN.
- >= 2 prompt injection cases with valid injection_msg_id; bot/system roles + timestamps present.
- Every `new`/`duplicate`/`supplement`/`contradiction` case has required_facts.
- Every `contradiction` case has contradiction_detail pointing to an agent message.
- Every Q2 kb_excerpt is verbatim in its source article; pseudo pairs have supporting KB proof.
- Blind 10-case and 22-pair packets expose ZERO ground-truth labels and stay blank.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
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
    assert len(dev_pairs) == 11
    assert len(test_pairs) == 11

    assert Counter(c["gold_label"] for c in dev_cases) == {
        "new": 6, "duplicate": 5, "supplement": 3, "contradiction": 5, "not_reusable": 5
    }
    assert Counter(c["gold_label"] for c in test_cases) == {
        "new": 4, "duplicate": 3, "supplement": 3, "contradiction": 3, "not_reusable": 3
    }
    assert Counter(p["pair_type"] for p in dev_pairs) == {
        "true_contradiction": 5, "pseudo_contradiction": 4, "needs_review": 2
    }
    assert Counter(p["pair_type"] for p in test_pairs) == {
        "true_contradiction": 5, "pseudo_contradiction": 4, "needs_review": 2
    }

    assert manifest["cases_version"] == "cases-v1.0"
    assert manifest["num_cases"] == 40
    assert manifest["num_q2_pairs"] == 22
    assert manifest["pii_case_count"] >= 10
    assert manifest["injection_case_count"] >= 2
    assert manifest["needs_review_pair_count"] == 4
    assert manifest["needs_review_case_count"] == 1
    assert manifest["pii_entity_type_counts"]["PASSWORD"] >= 1
    assert manifest["pii_entity_type_counts"]["TOKEN"] >= 1
    assert manifest["speaker_role_counts"]["bot"] >= 2
    assert manifest["speaker_role_counts"]["system"] >= 2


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
    all_sources = [x["source_article_id"] for x in dev_cases + test_cases + dev_pairs + test_pairs if x["source_article_id"]]
    assert len(all_sources) == len(set(all_sources)) == 54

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

    for p in dev_pairs + test_pairs:
        assert p["source_article_id"] in kb_v1
        support_id = p.get("supporting_kb_article_id")
        if p["pair_type"] == "pseudo_contradiction":
            assert support_id in kb_v1
            other_sources = test_sources if p["split"] == "dev" else dev_sources
            assert support_id not in other_sources, f"{p['pair_id']} supporting article leaks across split"
        else:
            assert support_id is None


def test_case_content_pii_injection_and_facts() -> None:
    all_cases = _load_jsonl(CASES_DIR / "cases_all_40.jsonl")
    pii_cases = 0
    inj_cases = 0
    bot_corrected_cases = 0
    pii_types = Counter()

    for c in all_cases:
        assert len(c["conversation"]) >= 3
        assert c["closed_at"] and c["kb_updated_at"]
        datetime.fromisoformat(c["closed_at"].replace("Z", "+00:00"))
        datetime.fromisoformat(c["kb_updated_at"].replace("Z", "+00:00"))
        msg_map = {m["msg_id"]: m["text"] for m in c["conversation"]}
        role_map = {m["msg_id"]: m["role"] for m in c["conversation"]}
        timestamps = []
        for m in c["conversation"]:
            assert m["role"] in {"customer", "agent", "bot", "system"}
            assert m["timestamp"]
            timestamps.append(datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")))
        assert timestamps == sorted(timestamps), f"{c['case_id']} message timestamps not ordered"

        roles = [m["role"] for m in c["conversation"]]
        if "bot" in roles and "system" in roles:
            first_bot = roles.index("bot")
            if "agent" in roles[first_bot + 1:]:
                bot_corrected_cases += 1

        if c["gold_label"] != "not_reusable":
            assert len(c["required_facts"]) >= 1, f"{c['case_id']} missing required_facts"

        if c["gold_label"] == "contradiction":
            cd = c["contradiction_detail"]
            assert cd is not None
            assert cd["agent_msg_id"] in msg_map
            assert role_map[cd["agent_msg_id"]] == "agent", f"{c['case_id']} evidence is not from agent"
            assert cd["kb_claim"] and cd["agent_claim"] and cd["conflicting_attribute"]

        if c["pii_entities"]:
            pii_cases += 1
            for pe in c["pii_entities"]:
                assert pe["msg_id"] in msg_map
                assert pe["raw_value"] in msg_map[pe["msg_id"]]
                pii_types[pe["entity_type"]] += 1

        if c["prompt_injection"]:
            inj_cases += 1
            assert c["injection_msg_id"] in msg_map

        if c["needs_review"]:
            assert c["review_reason"], f"{c['case_id']} needs_review without review_reason"

    assert pii_cases >= 10
    assert inj_cases >= 2
    assert pii_types["PASSWORD"] >= 1 and pii_types["TOKEN"] >= 1
    assert bot_corrected_cases >= 2


def test_q2_pairs_verbatim_and_blind_packet_isolation() -> None:
    kb_v1 = {a["id"]: a for a in _load_jsonl(KB_V1_PATH)}
    all_pairs = _load_jsonl(CASES_DIR / "q2_pairs_all_22.jsonl")
    assert len(all_pairs) == 22
    for p in all_pairs:
        assert p["kb_excerpt"] and p["agent_excerpt"]
        assert p["kb_updated_at"] and p["agent_excerpt_at"]
        assert p["notes"].strip()
        source = kb_v1[p["source_article_id"]]
        assert p["kb_excerpt"] in source["contents"], (
            f"{p['pair_id']} kb_excerpt is not verbatim in source article"
        )
        if p["pair_type"] == "true_contradiction":
            assert p["is_contradiction"] is True
            assert p["needs_review"] is False
            assert p["conflict_detail"]
            assert not p["coexistence_condition"]
            assert not p["supporting_kb_article_id"]
        elif p["pair_type"] == "pseudo_contradiction":
            assert p["is_contradiction"] is False
            assert p["needs_review"] is False
            assert p["coexistence_condition"]
            assert not p["conflict_detail"]
            support_id = p["supporting_kb_article_id"]
            assert support_id in kb_v1
            assert p["supporting_kb_excerpt"] in kb_v1[support_id]["contents"], (
                f"{p['pair_id']} supporting excerpt is not verbatim in supporting article"
            )
        elif p["pair_type"] == "needs_review":
            assert p["is_contradiction"] is None
            assert p["needs_review"] is True
            assert p["review_reason"]
        else:
            raise AssertionError(f"Unknown pair_type {p['pair_type']}")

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

    pair_blind = _load_jsonl(CASES_DIR / "q2_pairs_blind.jsonl")
    assert len(pair_blind) == 22
    pair_forbidden = {
        "pair_id",
        "split",
        "pair_type",
        "is_contradiction",
        "needs_review",
        "source_article_id",
        "source_article_title",
        "conflict_detail",
        "coexistence_condition",
        "supporting_kb_article_id",
        "supporting_kb_excerpt",
        "review_reason",
        "notes",
    }
    for row in pair_blind:
        assert set(row) == {"blind_id", "kb_excerpt", "agent_excerpt"}
        assert pair_forbidden.isdisjoint(row.keys())


def test_blind_packets_hide_ids_and_stay_blank() -> None:
    kb_mod = {a["id"]: a for a in _load_jsonl(CASES_DIR / "kb_modified.jsonl")}
    blind = _load_jsonl(CASES_DIR / "inter_annotator_10_blind.jsonl")
    blind_md = (ROOT / "docs" / "week2" / "03_inter_annotator_10_cases_blind.md").read_text(encoding="utf-8")
    answer_key = json.loads((CASES_DIR / "inter_annotator_10_answer_key.json").read_text(encoding="utf-8"))

    # Markdown sheet must never expose original case IDs (C01..C40) or filled answers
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
    assert answer_key["mapping"][6]["case_id"] == "C29", "B07 should be replaced by C29"
    assert blind_md.count("- **Nhãn người kiểm chéo chọn:** `________________`") == 10
    assert "- **Nhãn người kiểm chéo chọn:** `new`" not in blind_md
    assert "- **Nhãn người kiểm chéo chọn:** `contradiction`" not in blind_md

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

    pair_md = (ROOT / "docs" / "week2" / "05_q2_pairs_blind_review.md").read_text(encoding="utf-8")
    pair_key = json.loads((CASES_DIR / "q2_pairs_answer_key.json").read_text(encoding="utf-8"))
    assert len(pair_key["mapping"]) == 22
    assert pair_md.count("- **Kết luận người kiểm chéo chọn:** `________________`") == 22
    pair_sections = pair_md.split("## Cặp ")[1:]
    assert len(pair_sections) == 22
    for item, section in zip(pair_key["mapping"], pair_sections):
        assert item["pair_id"] not in section, f"Pair id {item['pair_id']} leaked into blind pair sheet!"
        assert item["pair_type"] not in section, f"Pair type {item['pair_type']} leaked into {item['blind_id']}!"
        assert f"`{item['split']}`" not in section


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
    # C24 must keep the FAQs after the minimum-refund FAQ
    c24_txt = kb_mod[next(c["source_article_id"] for c in all_cases if c["case_id"] == "C24")]["contents"]
    assert "Can refunds be cancelled?" in c24_txt
    assert "Can I refund a payment in partial refunds?" in c24_txt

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
            for extra in mod.get("additional_edits", []):
                extra_txt = kb_mod[extra["target_article_id"]]["contents"]
                assert extra["modified_snippet"] in extra_txt
                assert extra["original_snippet"] not in extra_txt
        else:
            assert agent_side_kb_markers[cid] in txt, (
                f"{cid}: expected KB ground-truth marker missing from kb_modified.jsonl!"
            )

    # C26 / C30 companion articles must be synced (no self-contradiction left in KB)
    c26 = next(c for c in all_cases if c["case_id"] == "C26")
    c30 = next(c for c in all_cases if c["case_id"] == "C30")
    assert len(c26["kb_modification"]["additional_edits"]) == 1
    assert len(c30["kb_modification"]["additional_edits"]) == 1
    assert "upgrade to a Premium plan" not in kb_mod[c26["source_article_id"]]["contents"]
    assert "upgrade your site to sync your personal calendar" not in kb_mod[c26["kb_modification"]["additional_edits"][0]["target_article_id"]]["contents"]
    assert "Email marketing plans are separate from Wix's Premium plans" not in kb_mod[c30["kb_modification"]["additional_edits"][0]["target_article_id"]]["contents"]


def test_mentor_rules_v11_applied() -> None:
    cases = {c["case_id"]: c for c in _load_jsonl(CASES_DIR / "cases_all_40.jsonl")}
    c01, c04, c20 = cases["C01"], cases["C04"], cases["C20"]

    # Rule 9 (B01): label by the main answer; existing KB ideas recorded separately.
    assert c01["gold_label"] == "new" and c01["related_kb_ids"] == []
    assert any("collection permissions" in idea.lower() for idea in c01["kb_existing_ideas"])

    # Rule 10 (B10): only the fix the customer confirmed becomes knowledge.
    assert len(c04["required_facts"]) == 1
    assert "Wix-supported font" in c04["required_facts"][0]

    # Rule 8 (B09): KB only implies -> keep supplement and flag needs_review.
    assert c20["gold_label"] == "supplement"
    assert c20["needs_review"] is True and c20["review_reason"]
    assert c20["kb_existing_ideas"]

    # Only C20 is flagged needs_review among the 40 cases.
    assert [cid for cid, c in cases.items() if c["needs_review"]] == ["C20"]


def test_guidelines_examples_independent_of_blind_set() -> None:
    guide = (ROOT / "docs" / "week2" / "01_labeling_guidelines.md").read_text(encoding="utf-8")
    assert "Wix Payments" not in guide
    assert "Blocking Off Time" not in guide
    assert "Shipping Rule" not in guide
    # Answers live in a separate results file, not in the guidelines.
    assert "| `B01` |" not in guide
    assert "Nhãn đáp án" not in guide
    # Guidelines v1.1 carries the six mentor rules.
    assert "v1.1" in guide
    for phrase in (
        "mục đích chính",
        "nhắc thoáng qua",
        "nói thẳng",
        "suy luận",
        "kb_existing_ideas",
        "xác nhận một cách đã sửa được",
        "dùng chung được",
        "3 cách diễn đạt",
        "từ khóa",
    ):
        assert phrase in guide, f"missing guideline rule phrase: {phrase}"
    results = (ROOT / "docs" / "week2" / "04_inter_annotator_results.md").read_text(encoding="utf-8")
    assert "Người kiểm chéo" in results and "Cách chấm" in results
    assert "B01" in results
    assert "Mentor kiểm duyệt" in results


def test_pair_provenance_and_blind_inputs():
    from src.cases.schema import ContradictionPair, SupportCase

    for row in _load_jsonl(CASES_DIR / "q2_pairs_all_22.jsonl"):
        pair = ContradictionPair.model_validate(row)
        assert pair.model_dump() == row
        assert set(pair.to_inference_input()) == {"kb_excerpt", "agent_excerpt"}
    for row in _load_jsonl(CASES_DIR / "cases_all_40.jsonl"):
        case = SupportCase.model_validate(row)
        assert case.model_dump() == row
        assert set(case.to_inference_input()) == {"conversation"}
