# RUNBOOK — Thứ tự các lệnh chạy từ đầu trên máy mới

File này liệt kê **đúng thứ tự từng lệnh** để dựng lại toàn bộ môi trường, tải & chốt bộ KB chuẩn, chạy unit test và chạy đánh giá truy vấn Top-5 khi bạn clone project sang một máy khác.

> **Lưu ý:** Bộ KB đã chốt (`data/kb_v1/`) và báo cáo kết quả Tuần 1 (`reports/`) hiện **đã được lưu sẵn trong Git** để Mentor có thể kiểm tra trực tiếp mà không cần tải lại. Tuy nhiên, nếu muốn dựng lại từ đầu trên máy mới, chỉ cần chạy các lệnh bên dưới theo đúng thứ tự — kết quả sẽ tái tạo lại 100% giống hệt (nhờ chốt revision SHA của `Wix/WixQA` và `seed=42`).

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

Kỳ vọng: `4 passed` (kiểm tra đủ 100 bài KB, 20 câu hỏi có bài đúng nằm trong KB, cấu hình V-LLM an toàn không rò secret, cosine similarity retriever và bộ chấm điểm).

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
