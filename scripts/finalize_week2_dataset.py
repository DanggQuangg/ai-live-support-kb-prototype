"""Finalize Week 2 dataset splits (dev/test), write versioned `manifest.json`,
and export a truly blind 10-case annotation packet for Step 6 inter-annotator check.

Blind packet guarantees:
1. Shuffled deterministically (`seed=2026`) so cases are NOT grouped by label.
2. Uses ONLY anonymous IDs `B01..B10` (never exposes `Cxx` or `gold_label`).
3. Retrieves Top-5 candidate articles from the 90-article `kb_modified.jsonl` via
   pure-Python BM25 (never leaks `related_kb_ids` from ground truth).
4. Includes FULL article text (no `[:900]` truncation) so annotators never miss
   evidence located deeper in long articles.
5. Stores the `B01..B10 -> case_id / gold_label` mapping separately in
   `data/cases_v1/inter_annotator_10_answer_key.json`.
"""

from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = ROOT / "data" / "cases_v1"
ALL_CASES_PATH = CASES_DIR / "cases_all_40.jsonl"
ALL_PAIRS_PATH = CASES_DIR / "q2_pairs_all_22.jsonl"
KB_MOD_PATH = CASES_DIR / "kb_modified.jsonl"
BLIND_MD_PATH = ROOT / "docs" / "week2" / "03_inter_annotator_10_cases_blind.md"
ANSWER_KEY_PATH = CASES_DIR / "inter_annotator_10_answer_key.json"
PAIR_BLIND_MD_PATH = ROOT / "docs" / "week2" / "05_q2_pairs_blind_review.md"
PAIR_BLIND_JSONL_PATH = CASES_DIR / "q2_pairs_blind.jsonl"
PAIR_ANSWER_KEY_PATH = CASES_DIR / "q2_pairs_answer_key.json"

# 10 dev cases (2 per label) selected for Step 6 inter-annotator blind check
# B07 used to be C28, which was too close to the worked example in Week 1; replaced by C29.
INTER_ANNOTATOR_CASE_IDS = [
    "C01", "C04",  # new
    "C11", "C15",  # duplicate
    "C19", "C20",  # supplement
    "C25", "C29",  # contradiction
    "C33", "C35",  # not_reusable
]
BLIND_SHUFFLE_SEED = 2026
PAIR_BLIND_SHUFFLE_SEED = 2027
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do", "for",
    "from", "has", "have", "he", "her", "hi", "how", "i", "if", "in", "is",
    "it", "its", "just", "me", "my", "no", "not", "of", "oh", "ok", "okay",
    "on", "or", "our", "so", "that", "thanks", "thank", "the", "their", "them",
    "then", "there", "these", "they", "this", "to", "was", "we", "what", "when",
    "where", "which", "who", "why", "will", "with", "would", "yes", "you", "your",
}


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def save_jsonl(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 1 and t not in STOPWORDS]


class SimpleBM25:
    """Deterministic stdlib BM25 retriever over the 90-article working KB."""

    def __init__(self, articles: list[dict], k1: float = 1.5, b: float = 0.75) -> None:
        self.articles = articles
        self.k1 = k1
        self.b = b
        self.doc_tokens: list[list[str]] = []
        self.doc_tfs: list[Counter[str]] = []
        self.df: Counter[str] = Counter()

        for art in articles:
            # Give title slightly higher weight by repeating it twice
            toks = tokenize(f"{art['topic']} {art['title']} {art['title']} {art['contents']}")
            self.doc_tokens.append(toks)
            tf = Counter(toks)
            self.doc_tfs.append(tf)
            for term in tf:
                self.df[term] += 1

        self.n_docs = len(articles)
        self.avgdl = sum(len(t) for t in self.doc_tokens) / max(1, self.n_docs)

    def search(self, query: str, top_k: int = 5) -> list[tuple[dict, float]]:
        q_tokens = tokenize(query)
        scores: list[tuple[float, int]] = []
        for idx, tf in enumerate(self.doc_tfs):
            dl = len(self.doc_tokens[idx])
            score = 0.0
            for term in q_tokens:
                if term not in tf:
                    continue
                df = self.df[term]
                idf = math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)
                f = tf[term]
                denom = f + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * (f * (self.k1 + 1.0)) / denom
            scores.append((score, idx))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [(self.articles[idx], round(sc, 4)) for sc, idx in scores[:top_k]]


def extract_best_passage(query: str, contents: str, window_chars: int = 650, step_chars: int = 250) -> str:
    """Blind-safe helper: pick the passage in `contents` with highest token overlap
    against `query` (conversation text), without ever touching ground truth.
    """
    cleaned = " ".join(contents.split())
    if len(cleaned) <= window_chars:
        return cleaned

    q_set = set(tokenize(query))
    best_score = -1.0
    best_start = 0

    for start in range(0, max(1, len(cleaned) - window_chars + 1), step_chars):
        end = min(len(cleaned), start + window_chars)
        window = cleaned[start:end]
        w_tokens = tokenize(window)
        if not w_tokens:
            continue
        # Score by unique query term matches + light term-frequency bonus
        unique_hits = sum(1 for t in set(w_tokens) if t in q_set)
        tf_hits = sum(1 for t in w_tokens if t in q_set)
        score = unique_hits * 2.0 + tf_hits * 0.25
        if score > best_score:
            best_score = score
            best_start = start

    # Snap start/end cleanly to word boundaries
    s = best_start
    if s > 0:
        ws = cleaned.find(" ", s, min(len(cleaned), s + 30))
        if ws != -1:
            s = ws + 1
    e = min(len(cleaned), s + window_chars)
    if e < len(cleaned):
        ws_end = cleaned.rfind(" ", s, e)
        if ws_end > s + window_chars // 2:
            e = ws_end

    prefix = "..." if s > 0 else ""
    suffix = "..." if e < len(cleaned) else ""
    return f"{prefix}{cleaned[s:e].strip()}{suffix}"


def main() -> None:
    cases = load_jsonl(ALL_CASES_PATH)
    pairs = load_jsonl(ALL_PAIRS_PATH)
    kb_mod_list = load_jsonl(KB_MOD_PATH)
    kb_mod = {a["id"]: a for a in kb_mod_list}

    cases_dev = [c for c in cases if c["split"] == "dev"]
    cases_test = [c for c in cases if c["split"] == "test"]
    pairs_dev = [p for p in pairs if p["split"] == "dev"]
    pairs_test = [p for p in pairs if p["split"] == "test"]

    save_jsonl(cases_dev, CASES_DIR / "cases_dev.jsonl")
    save_jsonl(cases_test, CASES_DIR / "cases_test.jsonl")
    save_jsonl(pairs_dev, CASES_DIR / "q2_pairs_dev.jsonl")
    save_jsonl(pairs_test, CASES_DIR / "q2_pairs_test.jsonl")

    dev_counts = dict(Counter(c["gold_label"] for c in cases_dev))
    test_counts = dict(Counter(c["gold_label"] for c in cases_test))
    q2_counts = {
        "dev_true_contradiction": sum(1 for p in pairs_dev if p["pair_type"] == "true_contradiction"),
        "dev_pseudo_contradiction": sum(1 for p in pairs_dev if p["pair_type"] == "pseudo_contradiction"),
        "dev_needs_review": sum(1 for p in pairs_dev if p["pair_type"] == "needs_review"),
        "test_true_contradiction": sum(1 for p in pairs_test if p["pair_type"] == "true_contradiction"),
        "test_pseudo_contradiction": sum(1 for p in pairs_test if p["pair_type"] == "pseudo_contradiction"),
        "test_needs_review": sum(1 for p in pairs_test if p["pair_type"] == "needs_review"),
    }
    pii_type_counts = dict(Counter(pe["entity_type"] for c in cases for pe in c["pii_entities"]))
    speaker_role_counts = dict(Counter(m["role"] for c in cases for m in c["conversation"]))

    manifest = {
        "cases_version": "cases-v1.0",
        "kb_version": "wixqa-kb-v1.0",
        "working_kb_articles": len(kb_mod),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "num_cases": len(cases),
        "num_cases_dev": len(cases_dev),
        "num_cases_test": len(cases_test),
        "num_q2_pairs": len(pairs),
        "num_q2_pairs_dev": len(pairs_dev),
        "num_q2_pairs_test": len(pairs_test),
        "dev_label_counts": dev_counts,
        "test_label_counts": test_counts,
        "q2_pair_counts": q2_counts,
        "pii_case_count": sum(1 for c in cases if c["pii_entities"]),
        "pii_entity_type_counts": pii_type_counts,
        "injection_case_count": sum(1 for c in cases if c["prompt_injection"]),
        "speaker_role_counts": speaker_role_counts,
        "needs_review_case_count": sum(1 for c in cases if c.get("needs_review")),
        "needs_review_pair_count": sum(1 for p in pairs if p.get("needs_review")),
        "inter_annotator_case_ids": INTER_ANNOTATOR_CASE_IDS,
        "blind_shuffle_seed": BLIND_SHUFFLE_SEED,
        "q2_pair_blind_shuffle_seed": PAIR_BLIND_SHUFFLE_SEED,
        "inter_annotator_results_path": "docs/week2/04_inter_annotator_results.md",
        "q2_pair_blind_review_path": "docs/week2/05_q2_pairs_blind_review.md",
        "notes": (
            "Frozen Week 2 dataset (40 support cases + 22 Q2 pairs + 90-article working KB). "
            "Zero source_article_id overlap between dev and test. Keep cases_test.jsonl and "
            "q2_pairs_test.jsonl strictly sealed until Week 5 evaluation. Needs-review cases/pairs "
            "are counted separately; inter-annotator results live outside the blind sheets."
        ),
    }
    (CASES_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Shuffle the 10 blind cases deterministically so labels are NOT grouped
    shuffled_ids = list(INTER_ANNOTATOR_CASE_IDS)
    random.Random(BLIND_SHUFFLE_SEED).shuffle(shuffled_ids)

    bm25 = SimpleBM25(kb_mod_list)
    case_by_id = {c["case_id"]: c for c in cases}

    blind_rows = []
    answer_key = []
    md_lines = [
        "# Phiếu kiểm chéo 10 ca ẩn đáp án — Bước 6 (Tuần 2)",
        "",
        "> **Hướng dẫn dành cho người kiểm chéo:**",
        "> 1. Đọc trước tài liệu hướng dẫn gắn nhãn tại `docs/week2/01_labeling_guidelines.md`.",
        "> 2. Với mỗi ca (`B01`–`B10`, đã được xáo trộn thứ tự ngẫu nhiên), đọc **Hội thoại** và **Top-5 bài KB liên quan nhất** được truy xuất tự động từ kho KB thử nghiệm 90 bài.",
        ">    - Dưới mỗi bài KB đã **khoanh sẵn đoạn liên quan nhất (trích tự động theo từ khóa hội thoại)** để bạn đối chiếu nhanh mà không cần đọc toàn bộ bài từ đầu tới cuối.",
        ">    - Nếu cần kiểm tra ngữ cảnh xung quanh, bấm mở mục **`Xem toàn văn`** ngay bên dưới từng đoạn trích.",
        "> 3. Chọn **1 trong 5 nhãn**: `new`, `duplicate`, `supplement`, `contradiction`, `not_reusable` và ghi ngắn gọn lý do + mã bài KB/tin nhắn làm bằng chứng.",
        "> 4. Tuyệt đối **không mở** `cases_dev.jsonl`, `blueprint.json` hay `inter_annotator_10_answer_key.json` trước khi gắn nhãn xong.",
        "> 5. **Phiếu này luôn để trống khi sinh lại.** Ghi kết quả vào `docs/week2/04_inter_annotator_results.md` (không sửa trực tiếp file phiếu này).",
        "",
        "---",
        "",
    ]

    for idx, cid in enumerate(shuffled_ids, start=1):
        blind_id = f"B{idx:02d}"
        c = case_by_id[cid]
        conv_query = " ".join(m["text"] for m in c["conversation"])
        top5 = bm25.search(conv_query, top_k=5)

        candidate_articles = [
            {
                "rank": rank,
                "article_id": art["id"],
                "title": art["title"],
                "topic": art["topic"],
                "bm25_score": score,
                "contents": art["contents"],  # FULL TEXT, no truncation
            }
            for rank, (art, score) in enumerate(top5, start=1)
        ]

        blind_rows.append(
            {
                "blind_id": blind_id,
                "conversation": c["conversation"],
                "candidate_kb_articles": candidate_articles,
            }
        )
        has_gold = bool(c["related_kb_ids"])
        gold_in_top5 = (
            all(aid in {a["article_id"] for a in candidate_articles} for aid in c["related_kb_ids"])
            if has_gold
            else None
        )
        answer_key.append(
            {
                "blind_id": blind_id,
                "case_id": cid,
                "gold_label": c["gold_label"],
                "related_kb_ids": c["related_kb_ids"],
                "gold_in_top5": gold_in_top5,
                "needs_review": bool(c.get("needs_review", False)),
            }
        )

        md_lines.append(f"## Ca `{blind_id}`")
        md_lines.append("")
        md_lines.append("**Hội thoại:**")
        speaker_names = {
            "customer": "Khách hàng",
            "agent": "Chuyên viên",
            "bot": "Bot",
            "system": "Hệ thống",
        }
        for m in c["conversation"]:
            speaker = speaker_names.get(m["role"], m["role"])
            timestamp = m.get("timestamp", "")
            md_lines.append(f"- `{m['msg_id']}` **{speaker}** ({timestamp}): {m['text']}")
        md_lines.append("")
        md_lines.append("**Top-5 bài KB liên quan nhất (khoanh sẵn đoạn liên quan nhất + toàn văn từ kho KB 90 bài):**")
        md_lines.append("")
        for kb_item in candidate_articles:
            passage = extract_best_passage(conv_query, kb_item["contents"])
            md_lines.append(
                f"#### #{kb_item['rank']} — {kb_item['title']} "
                f"*(chủ đề: {kb_item['topic']} | id: `{kb_item['article_id'][:10]}`)*"
            )
            md_lines.append(f"> **Vùng đối chiếu nhanh (trích tự động):** {passage}")
            md_lines.append("")
            md_lines.append(
                f"<details><summary>Xem toàn văn bài #{kb_item['rank']} ({len(kb_item['contents'])} ký tự)</summary>"
            )
            md_lines.append("")
            md_lines.append(kb_item["contents"].replace("\n", "\n\n"))
            md_lines.append("")
            md_lines.append("</details>")
            md_lines.append("")

        md_lines.append("- **Nhãn người kiểm chéo chọn:** `________________`")
        md_lines.append("- **Bằng chứng (mã tin nhắn / bài KB):** `________________________________________`")
        md_lines.append("- **Lý do ngắn gọn:** `________________________________________________`")
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    save_jsonl(blind_rows, CASES_DIR / "inter_annotator_10_blind.jsonl")
    ANSWER_KEY_PATH.write_text(
        json.dumps(
            {
                "blind_shuffle_seed": BLIND_SHUFFLE_SEED,
                "warning": "DO NOT OPEN BEFORE COMPLETING BLIND ANNOTATION",
                "mapping": answer_key,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    BLIND_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    BLIND_MD_PATH.write_text("\n".join(md_lines), encoding="utf-8")

    # Blind review packet for all Q2 pairs (no pair_id / gold type / source article exposed).
    pair_ids = [p["pair_id"] for p in pairs]
    shuffled_pair_ids = list(pair_ids)
    random.Random(PAIR_BLIND_SHUFFLE_SEED).shuffle(shuffled_pair_ids)
    pair_by_id = {p["pair_id"]: p for p in pairs}
    pair_blind_rows = []
    pair_answer_key = []
    pair_md_lines = [
        "# Phiếu kiểm chéo 22 cặp Câu 2 ẩn đáp án (Tuần 2)",
        "",
        "> **Hướng dẫn dành cho người kiểm chéo:**",
        "> 1. Đọc trước `docs/week2/01_labeling_guidelines.md`, đặc biệt quy tắc khác phiên bản/gói và quy tắc `needs_review`.",
        "> 2. Với mỗi cặp (`Q01`–`Q22`, đã xáo trộn thứ tự), đọc hai đoạn văn và chọn 1 trong 3 kết luận: `true_contradiction` (mâu thuẫn thật), `pseudo_contradiction` (giả mâu thuẫn — cả hai đều đúng) hoặc `needs_review` (cần người duyệt vì thiếu phiên bản/gói/căn cứ).",
        "> 3. Ghi rõ chi tiết trái nhau (nếu mâu thuẫn thật), điều kiện cùng đúng (nếu giả mâu thuẫn) hoặc thông tin còn thiếu (nếu cần người duyệt).",
        "> 4. Tuyệt đối **không mở** `q2_pairs_all_22.jsonl`, `q2_pairs_dev.jsonl`, `q2_pairs_test.jsonl`, `blueprint.json` hay `q2_pairs_answer_key.json` trước khi chấm xong.",
        "> 5. Phiếu này luôn để trống khi sinh lại; ghi kết quả vào `docs/week2/04_inter_annotator_results.md`.",
        "",
        "---",
        "",
    ]
    for idx, pid in enumerate(shuffled_pair_ids, start=1):
        blind_id = f"Q{idx:02d}"
        p = pair_by_id[pid]
        pair_blind_rows.append(
            {
                "blind_id": blind_id,
                "kb_excerpt": p["kb_excerpt"],
                "agent_excerpt": p["agent_excerpt"],
            }
        )
        pair_answer_key.append(
            {
                "blind_id": blind_id,
                "pair_id": pid,
                "split": p["split"],
                "pair_type": p["pair_type"],
                "is_contradiction": p["is_contradiction"],
                "needs_review": p.get("needs_review", False),
            }
        )
        pair_md_lines.extend(
            [
                f"## Cặp `{blind_id}`",
                "",
                "**Đoạn A (KB):**",
                f"> {p['kb_excerpt']}",
                "",
                "**Đoạn B (Chuyên viên):**",
                f"> {p['agent_excerpt']}",
                "",
                "- **Kết luận người kiểm chéo chọn:** `________________`",
                "- **Chi tiết trái nhau / điều kiện cùng đúng / lý do cần duyệt:** `________________________________________`",
                "",
                "---",
                "",
            ]
        )
    save_jsonl(pair_blind_rows, PAIR_BLIND_JSONL_PATH)
    PAIR_ANSWER_KEY_PATH.write_text(
        json.dumps(
            {
                "blind_shuffle_seed": PAIR_BLIND_SHUFFLE_SEED,
                "warning": "DO NOT OPEN BEFORE COMPLETING BLIND ANNOTATION",
                "mapping": pair_answer_key,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    PAIR_BLIND_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAIR_BLIND_MD_PATH.write_text("\n".join(pair_md_lines), encoding="utf-8")

    print("Finalized Week 2 dataset splits, manifest, and truly blind packets!")
    print("Blind answer-key Top-5 coverage check:")
    for item in answer_key:
        print(f"  {item['blind_id']} -> {item['case_id']} ({item['gold_label']:13s}) | gold_in_top5={item['gold_in_top5']}")
    print(f"Wrote {len(pair_blind_rows)} blind Q2 pair rows -> {PAIR_BLIND_JSONL_PATH}")


if __name__ == "__main__":
    main()
