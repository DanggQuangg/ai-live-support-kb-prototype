# RUNBOOK — Thứ tự các lệnh chạy từ đầu trên máy mới

File này liệt kê **đúng thứ tự từng lệnh** để dựng lại toàn bộ môi trường, tải & chốt bộ KB chuẩn, chạy unit test và chạy đánh giá truy vấn Top-5 khi bạn clone project sang một máy khác.

> **Lưu ý:** Bộ KB đã chốt (`data/kb_v1/`), bộ ca Tuần 2 (`data/cases_v1/`) và báo cáo Tuần 1 (`reports/`) hiện **đã được lưu sẵn trong Git** để Mentor có thể kiểm tra trực tiếp. Khi chạy lại các lệnh bên dưới trên môi trường sạch (cùng phiên bản Python 3.11+ và thư viện trong `requirements.txt`, chốt revision SHA của `Wix/WixQA` và `seed=42`), danh sách 100 bài KB, 20 câu hỏi, 40 ca và 22 cặp Câu 2 sẽ tái tạo lại khớp hoàn toàn; sai số dấu phẩy động rất nhỏ (nếu có) ở điểm cosine giữa các CPU/ONNX Runtime khác nhau không làm thay đổi cấu trúc dữ liệu.

---

## Bước 1: Clone repository về máy mới

```powershell
git clone https://github.com/DanggQuangg/ai-live-support-kb-prototype.git
```

---

## Bước 2: Tạo môi trường ảo Python và cài thư viện

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> **Nếu PowerShell chặn `Activate.ps1` (`PSSecurityException` / ExecutionPolicy):** Không cần kích hoạt `.venv`, gọi thẳng `.\.venv\Scripts\python.exe`:
> ```powershell
> .\.venv\Scripts\python.exe -m pip install -r requirements.txt
> ```
> Các bước bên dưới chỉ cần thay `python` bằng `.\.venv\Scripts\python.exe`.

### Linux / macOS (bash/zsh)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Bước 3: Tải WixQA và dựng lại bộ KB chuẩn (100 bài, 6 chủ đề + 20 câu hỏi)

*(Bước này **không cần API key**, cần kết nối Internet để tải `Wix/WixQA` từ HuggingFace. Script tự động đặt `HF_HOME` và `HF_HUB_CACHE` về `.cache/huggingface` trong thư mục dự án để tránh lỗi `PermissionError: Access is denied` với `C:\Users\<user>\.cache` trên máy Windows bị giới hạn quyền.)*

### Windows (PowerShell)
```powershell
$env:PYTHONPATH="."
python scripts/build_kb.py
```

### Linux / macOS
```bash
PYTHONPATH=. python scripts/build_kb.py
```

**Kết quả tạo ra:**
- `data/kb_v1/kb_articles.jsonl` (100 bài KB thuộc 6 chủ đề)
- `data/kb_v1/eval_questions_20.jsonl` (20 câu hỏi từ `wixqa_expertwritten`)
- `data/kb_v1/manifest.json` (metadata phiên bản `wixqa-kb-v1.0` & revision SHA)

---

## Bước 4: Chạy toàn bộ Unit Tests để kiểm tra tính toàn vẹn

*(Bước này **không cần API key**).*

```powershell
python -m pytest -v
```

Kỳ vọng: `24 passed, 1 skipped` khi máy đã có cache BGE cục bộ (`23 passed, 2 skipped` nếu chưa tải cache BGE — tổng 25 test: 9 test Tuần 1 kiểm tra đủ 100 bài KB, 20 câu hỏi có bài đúng nằm trong KB, cấu hình V-LLM an toàn không rò secret, cosine similarity retriever và bộ chấm điểm; 4 test blueprint và 11 test toàn vẹn Tuần 2; 1 test dựng lại ngoại tuyến tự bỏ qua nếu không đặt `RUN_REBUILD=1`).

---

## Bước 5: Tạo file `.env` và điền thông tin V-LLM (Vingroup)

### Windows (PowerShell)
```powershell
Copy-Item .env.example .env
```

### Linux / macOS
```bash
cp .env.example .env
```

Mở file `.env` (file này đã được `.gitignore`, không bao giờ bị đẩy lên Git) và điền 4 thông tin do Mentor cung cấp:
```env
VLLM_BASE_URL=...
VLLM_API_KEY=...
VLLM_CHAT_MODEL=...
VLLM_EMBEDDING_MODEL=...
```

---

## Bước 6: Chạy đánh giá tìm kiếm Top-5 trên 20 câu hỏi WixQA (Tuần 1)

*(Mặc định chạy cục bộ với model embedding **`BAAI/bge-small-en-v1.5`** qua `fastembed`, **không cần API key**. Nếu muốn dùng V-LLM đã cấu hình ở Bước 5, thêm cờ `--provider vllm`.)*

### Windows (PowerShell)
```powershell
$env:PYTHONPATH="."
python scripts/eval_week1_retrieval.py --rebuild-index
```

### Linux / macOS
```bash
PYTHONPATH=. python scripts/eval_week1_retrieval.py --rebuild-index
```

**Kết quả tạo ra:**
- `data/kb_v1/embeddings.npy` & `data/kb_v1/index_meta.json` (vector index đã lưu cache)
- `reports/week1_retrieval_eval.json` (dữ liệu chi tiết từng câu hỏi kèm cấu hình lượt chạy — đã được tổng hợp vào `reports/TUAN1_PHAM-DANG-QUANG.md`, Phần 4)
- `reports/week1_retrieval_eval.md` (báo cáo Markdown tự động xuất ra khi chạy lệnh trên)

---

## Bước 7 (Tùy chọn): Tìm kiếm nhanh Top-5 bài KB cho 1 câu hỏi bất kỳ

### Windows (PowerShell)
```powershell
$env:PYTHONPATH="."
python scripts/search_kb.py "Can I start accepting payments while my Wix Payments account is under verification?"
```

### Linux / macOS
```bash
PYTHONPATH=. python scripts/search_kb.py "Can I start accepting payments while my Wix Payments account is under verification?"
```

---

## Bước 8 (Tuần 2): Dựng lại bộ 40 ca, 22 cặp Câu 2, KB thực nghiệm 90 bài và phiếu kiểm chéo

Hoàn tất bước 6 trước khi chạy. Cần FastEmbed và NumPy. Phiếu blind luôn được sinh lại ở trạng thái trống; kết quả ghi vào `docs/week2/04_inter_annotator_results.md` nên không bị ghi đè.

```powershell
python -m scripts.build_week2_cases
python -m scripts.build_week2_kb_index
python -m scripts.build_week2_blueprint
python -m scripts.build_week2_q2_pairs
python -m scripts.finalize_week2_dataset
```

**Kết quả tạo ra trong `data/cases_v1/`:**
- `kb_modified.jsonl`: KB thực nghiệm **90 bài** (gỡ 10 bài `new`, cắt đoạn 6 bài `supplement`, sửa 4 bài `contradiction` phía KB kèm bài đồng bộ).
- `cases_dev.jsonl` (24 ca) & `cases_test.jsonl` (16 ca — **giữ kín tới Tuần 5**).
- `q2_pairs_dev.jsonl` (11 cặp) & `q2_pairs_test.jsonl` (11 cặp — **giữ kín tới Tuần 5**); tổng 22 cặp gồm 10 thật, 8 giả, 4 cần người duyệt.
- `manifest.json`: phiên bản `cases-v1.0`, bảng đếm phân bổ nhãn và số ca/cặp `needs_review` báo riêng.
- `inter_annotator_10_blind.jsonl` & `docs/week2/03_inter_annotator_10_cases_blind.md`: phiếu 10 ca ẩn đáp án (đã xáo trộn, chỉ hiện `B01`–`B10`, kèm toàn văn Top-5 bài từ `kb_modified.jsonl`).
- `q2_pairs_blind.jsonl` & `docs/week2/05_q2_pairs_blind_review.md`: phiếu 22 cặp ẩn đáp án (chỉ hiện `Q01`–`Q22`).
- `inter_annotator_10_answer_key.json` & `q2_pairs_answer_key.json`: bảng ánh xạ đáp án lưu tách riêng (không mở trước khi kiểm chéo xong).

---

## Bước 9 (Tuần 2): Chạy toàn bộ Unit Tests kiểm tra toàn vẹn Tuần 2

```powershell
python -m pytest tests/test_week2_blueprint.py tests/test_week2_cases.py -v
```

**Quy trình kiểm chéo (Bước 6):** Gửi `docs/week2/01_labeling_guidelines.md` cùng `docs/week2/03_inter_annotator_10_cases_blind.md` và `docs/week2/05_q2_pairs_blind_review.md` cho người kiểm chéo độc lập; sau khi nhận kết quả mới đối chiếu với `data/cases_v1/inter_annotator_10_answer_key.json` / `data/cases_v1/q2_pairs_answer_key.json` và ghi kết quả vào `docs/week2/04_inter_annotator_results.md`.

## Kiểm thử dựng lại từ thư mục trống

Trên Windows với Python 3.10, dùng `python -m pip install -r requirements.lock.txt` để tái lập môi trường đã kiểm tra. Sau khi đã tải WixQA và model ở các bước trên, chạy trong PowerShell tại thư mục gốc.

```powershell
$env:RUN_REBUILD = "1"
python -m pytest -q tests/test_pipeline_rebuild.py
Remove-Item Env:RUN_REBUILD
```

Test chạy ngoại tuyến, dựng cả hai index trong thư mục tạm và so sánh dữ liệu, vector, Top-5 và các chỉ số truy xuất với bản lưu. Với schema 3, khi đổi nội dung, chủ đề, cấu hình hoặc revision model, hãy dựng lại index tương ứng và chạy lại các bước phụ thuộc.

BGE dùng cửa sổ 1.200 ký tự với phần chồng tối đa 200 ký tự. Tokenizer của model đếm cả tiêu đề và token đặc biệt, rồi chia tiếp để mỗi đoạn có tối đa 420 token. Truy vấn vượt giới hạn model sẽ báo lỗi trước khi nhúng. Chế độ một vector mỗi bài chỉ dùng được nếu toàn bộ bài vừa giới hạn. Với V-LLM cần kiểm tra giới hạn theo tokenizer của dịch vụ.

Dùng ID ca và cặp để nối kết quả ở ngoài prompt. Giữ trạng thái `pending_review` cho tới khi có người kiểm tra các cặp giả lập.
