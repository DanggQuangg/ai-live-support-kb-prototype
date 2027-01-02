# AI Live Support — Knowledge Extraction & Contradiction Detection Prototype

Dự án thực tập 6 tuần nghiên cứu bài toán: **làm sao rút tri thức dùng lại được từ hội thoại hỗ trợ, phân loại nội dung so với kho tri thức (KB) hiện có (`mới`, `trùng`, `bổ sung`, `mâu thuẫn`, `không dùng lại được`), và phát hiện mâu thuẫn mà không báo thừa (Câu hỏi nghiên cứu 2).**

- **Mô hình sử dụng:**
  - **Embedding (mặc định Tuần 1):** `BAAI/bge-small-en-v1.5` chạy cục bộ qua `fastembed` (ONNX CPU, không cần API key); có hỗ trợ chuyển sang V-LLM qua `--provider vllm`.
  - **LLM chính:** V-LLM (Vingroup), cấu hình hoàn toàn qua biến môi trường `.env`, không lưu API key trong repo.
- **Dữ liệu sử dụng:** 100% dữ liệu công khai (`Wix/WixQA`, giấy phép MIT, cố định revision `d662dc42479c14e202eccd832f8c4b66a035c4cc`) và dữ liệu giả lập.

---

## Cấu trúc thư mục

```text
.
├── .env.example                                  # Mẫu biến môi trường V-LLM (để trống key/endpoint)
├── .gitignore                                    # Chặn .env, key, cache, binary index
├── requirements.txt                              # Thư viện Python cần thiết
├── pyproject.toml                                # Cấu hình pytest & project
├── data/
│   └── kb_v1/                                    # KB chuẩn 100 bài (6 chủ đề) + 20 câu hỏi WixQA
│       ├── kb_articles.jsonl
│       ├── eval_questions_20.jsonl
│       └── manifest.json
├── docs/
│   └── week1/                                    # Toàn bộ tài liệu Deliverable Tuần 1
│       ├── 01_source_description_table.md        # Bảng mô tả nguồn dữ liệu & công cụ
│       ├── 02_research_plan.md                   # Kế hoạch nghiên cứu 1 trang (Câu 1 + Câu 2)
│       ├── 03_literature_summary.md              # Tóm tắt AI Knowledge Assist & Fin (Intercom)
│       └── 04_domain_concepts_and_manual_case.md # 9 khái niệm, luồng, 5 nhãn, 1 ca làm tay, câu hỏi mentor
├── scripts/
│   ├── build_kb.py                               # Dựng lại từ đầu KB 100 bài + 20 câu hỏi (deterministic)
│   ├── eval_week1_retrieval.py                   # Chạy đánh giá Top-5 embedding trên 20 câu WixQA
│   └── search_kb.py                              # Tìm kiếm Top-5 bài KB cho câu hỏi bất kỳ
├── src/
│   ├── config.py                                 # Đọc & kiểm tra biến môi trường V-LLM
│   ├── clients/vllm_client.py                    # Client gọi V-LLM (Embedding & Chat Completion)
│   ├── kb/schema.py                              # Pydantic schema & JSONL I/O
│   ├── retrieval/embedding_retriever.py          # Cosine similarity Top-K retriever + lưu/tải index
│   └── evaluation/retrieval_eval.py              # Bộ chấm điểm Hit@5, All-Gold@5, MRR@5 & xuất báo cáo
└── tests/
    └── test_week1.py                             # Unit test cho KB manifest, retriever, evaluator, config
```

---

## Hướng dẫn cài đặt và chạy lại từ đầu

> Xem hướng dẫn chi tiết từng lệnh theo đúng thứ tự (cho cả Windows & Linux/macOS) tại **[RUNBOOK.md](RUNBOOK.md)**.

### 1. Cài đặt môi trường
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Cấu hình V-LLM (Vingroup)
Tạo file `.env` từ mẫu `.env.example` (file `.env` đã được đưa vào `.gitignore`):
```powershell
Copy-Item .env.example .env
```
Điền thông tin do Mentor cung cấp vào `.env`:
```env
VLLM_BASE_URL=
VLLM_API_KEY=
VLLM_CHAT_MODEL=
VLLM_EMBEDDING_MODEL=
```

### 3. Dựng lại KB chuẩn 100 bài + 20 câu hỏi từ đầu (không cần API key)
```powershell
$env:PYTHONPATH="."
python scripts/build_kb.py
```
Kết quả được lưu tại `data/kb_v1/` với đúng 100 bài thuộc 6 chủ đề (`Wix Editor`, `Wix Stores`, `Wix Bookings`, `CMS`, `Email Marketing`, `Wix Payments`) và 20 câu hỏi kiểm thử từ `wixqa_expertwritten`.

### 4. Chạy Unit Tests (không cần API key)
```powershell
python -m pytest -v
```

### 5. Chạy đánh giá tìm kiếm Top-5 trên 20 câu hỏi WixQA (mặc định dùng `BAAI/bge-small-en-v1.5`, không cần API key)
```powershell
$env:PYTHONPATH="."
python scripts/eval_week1_retrieval.py --rebuild-index
```
*(Nếu muốn dùng embedding từ V-LLM trong `.env`, thêm cờ `--provider vllm`.)*

Báo cáo chi tiết (`Hit@5` dạng `X/20`, `MRR@5`, và kết quả từng câu) sẽ được xuất ra tại:
- `reports/week1_retrieval_eval.json` (đã tổng hợp vào `reports/TUAN1_PHAM-DANG-QUANG.md` — Phần 4)
- `reports/week1_retrieval_eval.md` (tự động sinh khi chạy lại script trên)

### 6. Tìm kiếm nhanh Top-5 bài KB cho 1 câu hỏi bất kỳ
```powershell
$env:PYTHONPATH="."
python scripts/search_kb.py "Can I start accepting payments while my Wix Payments account is under verification?"
```

---

## Checklist hoàn thành Tuần 1

- [x] Script dựng lại KB nhỏ (~100 bài, 6 chủ đề) từ `Wix/WixQA` có chốt phiên bản (`scripts/build_kb.py`, `data/kb_v1/manifest.json`).
- [x] Hàm tìm 5 bài gần nhất bằng embedding `BAAI/bge-small-en-v1.5` (`src/clients/local_embedding.py`, `src/retrieval/embedding_retriever.py`) và script đánh giá trên 20 câu hỏi WixQA (`scripts/eval_week1_retrieval.py`).
- [x] Bảng mô tả nguồn đầy đủ (`docs/week1/01_source_description_table.md`).
- [x] Kế hoạch nghiên cứu 1 trang chốt Câu 2: Phát hiện mâu thuẫn (`docs/week1/02_research_plan.md`).
- [x] Tóm tắt AI Knowledge Assist & Fin Intercom (`docs/week1/03_literature_summary.md`).
- [x] Giải thích 9 khái niệm, luồng hỗ trợ, 5 nhãn, 1 ca làm bằng tay chi tiết và bộ câu hỏi họp Mentor (`docs/week1/04_domain_concepts_and_manual_case.md`).
- [x] Unit test cho phần chấm điểm, truy vấn và cấu hình (`tests/test_week1.py`).
- [x] Chạy đánh giá Top-5 trên 20 câu hỏi WixQA bằng `BAAI/bge-small-en-v1.5` (Chunking `1200/200` + Max-Pooling, 451 chunks, 0 chunk vượt 512 tokens): **Hit@5 = 19/20 (95.0%)**, **All-gold-found@5 = 16/20**, **MRR@5 = 0.8292** — số liệu hiện hành tại `reports/week1_retrieval_eval.json`. Bản gốc không chunking (Hit@5 = 19/20, All-gold = 17/20, MRR@5 = 0.8417) được lưu riêng tại `reports/week1_retrieval_eval_no_chunking_legacy.json`; chia đoạn làm All-gold-found và MRR@5 giảm nhẹ (17/20 → 16/20; 0.8417 → 0.8292), đổi lại 0/451 chunk vượt 512 token.
- [x] Đã trao đổi với Mentor về luồng hỗ trợ (mức khái niệm) và chốt Câu 2 làm hướng nghiên cứu chính.

---

## Tuần 2 — Bộ 40 ca hỗ trợ, 22 cặp Câu 2 & Kiểm chéo nhãn (`cases-v1.0`)

### Cấu trúc dữ liệu Tuần 2 (`data/cases_v1/`)
- **Phân biệt 2 kho KB:**
  - `data/kb_v1/kb_articles.jsonl` (**100 bài gốc, cố định**): không bao giờ sửa đè.
  - `data/cases_v1/kb_modified.jsonl` (**90 bài KB thực nghiệm**): tạo từ `kb_v1` bằng cách gỡ 10 bài `new`, cắt đoạn 6 bài `supplement` (C24 chỉ cắt đúng FAQ hoàn tiền tối thiểu), và sửa 4 bài `contradiction` phía KB (C26/C30 sửa đồng bộ cả bài đi kèm để KB không tự mâu thuẫn).
- **Bộ 40 ca hỗ trợ (`cases-v1.0`):**
  - `cases_dev.jsonl` (**24 ca** cải tiến: 6 mới, 5 trùng, 3 bổ sung, 5 mâu thuẫn, 5 không dùng lại được).
  - `cases_test.jsonl` (**16 ca** nghiệm thu: 4 mới, 3 trùng, 3 bổ sung, 3 mâu thuẫn, 3 không dùng lại được) — **giữ kín, tuyệt đối không dùng để chỉnh prompt trước Tuần 5**.
  - Cài **14 ca có PII giả** (gồm loại `PASSWORD`/`TOKEN` giả ở C09/C35) và **3 ca có Prompt Injection** (`C04`, `C15`, `C32`); không trùng `source_article_id` giữa `dev` và `test`.
  - Hội thoại có vai `customer`, `agent`, `bot`, `system`, timestamp từng tin, `closed_at`, `kb_updated_at` và cờ `needs_review`; 3 ca (`C02`, `C28`, `C30`) có bot trả lời sai rồi chuyên viên sửa — chỉ lời chuyên viên được dùng làm căn cứ.
  - Theo quy tắc v1.1: `C20` có `needs_review = true` kèm `review_reason` (KB chỉ ngụ ý); `C01`/`C20` ghi riêng `kb_existing_ideas`; `C04` chỉ giữ cách khách xác nhận đã sửa được.
- **Bộ 22 cặp Câu 2 (ngoài bộ 40 ca):**
  - `q2_pairs_dev.jsonl` (5 mâu thuẫn thật + 4 giả mâu thuẫn + 2 cần người duyệt) & `q2_pairs_test.jsonl` (5 + 4 + 2 — giữ kín tới Tuần 5).
  - Mọi `kb_excerpt` là trích nguyên văn từ bài KB nguồn; cặp giả mâu thuẫn có thêm `supporting_kb_article_id`/`supporting_kb_excerpt` chứng minh vế chuyên viên cũng đúng.
- **Phiếu kiểm chéo ẩn đáp án (luôn để trống khi sinh lại):**
  - `docs/week2/01_labeling_guidelines.md` (hướng dẫn gắn nhãn 1 trang, **v1.1** — cây quyết định 3 bước + 12 quy tắc ca khó phân định; không chứa bảng đáp án).
  - `docs/week2/03_inter_annotator_10_cases_blind.md` & `data/cases_v1/inter_annotator_10_blind.jsonl` (10 ca đã xáo trộn, `B07` đã thay bằng `C29`).
  - `docs/week2/05_q2_pairs_blind_review.md` & `data/cases_v1/q2_pairs_blind.jsonl` (22 cặp ẩn đáp án, chỉ hiện `Q01`–`Q22`).
  - Kết quả kiểm chéo 10 ca lưu tách riêng tại `docs/week2/04_inter_annotator_results.md`; đáp án tại `data/cases_v1/inter_annotator_10_answer_key.json` và `data/cases_v1/q2_pairs_answer_key.json`.

### Thứ tự chạy lại dữ liệu & unit test Tuần 2

Dựng index tuần 1 trước theo mục 5. Index trong `data/cases_v1/kb_index/` chứa 90 bài sau chỉnh sửa. Phiếu blind luôn được sinh lại ở trạng thái trống; kết quả ghi vào `docs/week2/04_inter_annotator_results.md`.

```powershell
python -m scripts.build_week2_cases
python -m scripts.build_week2_kb_index
python -m scripts.build_week2_blueprint
python -m scripts.build_week2_q2_pairs
python -m scripts.finalize_week2_dataset
python -m pytest tests/test_week2_blueprint.py tests/test_week2_cases.py -v
```

### Checklist Tuần 2
- [x] Schema dữ liệu (`src/cases/schema.py`) & Hướng dẫn gắn nhãn 1 trang (`docs/week2/01_labeling_guidelines.md`).
- [x] Bản thiết kế 54 bài nguồn tách biệt + kiểm tra thủ công Top-5 và tra từ khóa toàn bộ KB (≥ 3 cách diễn đạt) cho 10 ca `new` (`docs/week2/02_case_blueprint.md`).
- [x] Bộ 40 ca (24 `dev` / 16 `test`) + 22 cặp Câu 2 (11 `dev` / 11 `test`) + KB thực nghiệm 90 bài + `manifest.json`.
- [x] Unit test toàn vẹn dữ liệu & chống rò đáp án (`tests/test_week2_blueprint.py`, `tests/test_week2_cases.py`), gồm test `kb_excerpt` nguyên văn và supporting KB cho cặp giả.
- [x] Người khác gắn nhãn độc lập 10 ca theo phiếu blind lần 1 (`10/10` đồng thuận, Cohen's $\kappa = 1.00$ — ghi tại `docs/week2/04_inter_annotator_results.md`).
- [x] Mentor kiểm 10 ca (gồm `B07` mới là `C29`): khớp `gold_label` **10/10**; góp ý `B01`, `B09`, `B10` → bổ sung quy tắc 7–12 (hướng dẫn **v1.1**) và áp dụng vào `C01`, `C04`, `C20`.
- [x] Người kiểm chéo độc lập (`Trần Xuân Trường`) chấm 22 cặp Câu 2 theo phiếu `docs/week2/05_q2_pairs_blind_review.md` (**15/22** trùng khớp, Cohen's $\kappa = 0.50$; `pseudo_contradiction` 8/8; 7 cặp lệch đã phân tích tại `docs/week2/04_inter_annotator_results.md`).
- [ ] Mentor xác nhận chốt `cases-v1.0` sau khi áp dụng quy tắc v1.1 và thống nhất hướng xử lý 7 cặp lệch Câu 2.
