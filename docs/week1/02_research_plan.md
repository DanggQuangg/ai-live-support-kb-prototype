# Kế hoạch nghiên cứu (1 trang) — AI Live Support

## 1. Câu hỏi nghiên cứu đã chọn
- **Câu 1 (Bắt buộc):** *Nội dung rút ra từ hội thoại hỗ trợ có đáng đưa vào KB không, và nó thuộc loại nào so với KB hiện có?* (Phân biệt 5 nhãn: **mới**, **trùng**, **bổ sung**, **mâu thuẫn**, **không dùng lại được**; chú ý trường hợp nâng cao: hai nội dung khác nhau nhưng cùng đúng vì khác phiên bản hoặc nhóm người dùng).
- **Câu 2 (Hướng cải tiến chính được chọn):** *Làm sao để phát hiện mâu thuẫn mà không báo thừa (false positive)?*

## 2. Lý do chọn Câu 2
1. **Đánh trúng rủi ro nghiêm trọng nhất của bài toán:** Theo đặc tả nghiệp vụ, lỗi nguy hiểm nhất của AI Live Support là bài nháp đọc rất trôi chảy nhưng **trái ngược với tài liệu KB hiện có** mà không có cảnh báo (ví dụ: KB ghi 90 ngày, chuyên viên trả lời 60 ngày). Nếu duyệt nhầm, kho KB bị nhiễm thông tin trái chiều và bot sẽ trả lời mỗi lúc một kiểu.
2. **Thách thức kỹ thuật rõ ràng và có giá trị ứng dụng cao:** Mâu thuẫn thực tế thường ẩn trong một chi tiết rất nhỏ (con số, giới hạn gói cước, thứ tự thao tác, điều kiện áp dụng), trong khi phần lớn câu chữ còn lại giống hệt nhau. Ngược lại, hai đoạn khác phiên bản (ví dụ Wix Editor vs Studio Editor) hoặc khác đối tượng người dùng rất dễ bị LLM báo nhầm là mâu thuẫn.
3. **Nguyên tắc an toàn rõ ràng:** Hệ thống **không tự kết luận bên nào đúng** và **không tự sửa KB**, mà chỉ khoanh vùng chính xác hai đoạn/chi tiết trái nhau để người phụ trách KB duyệt.
4. **Dễ kiểm chứng khoa học trên quy mô thực tập:** Có thể thiết kế đối chứng sạch (chỉ thay đổi đúng 1 yếu tố ở Bước 4) và đo bằng các chỉ số định lượng rõ ràng, không cần mở rộng KB lên 500 bài như Câu 5.

## 3. Thiết kế dữ liệu & Thực nghiệm đối chứng
- **Mô hình sử dụng:**
  - **Embedding (tìm Top-5 bài KB):** Do Tuần 1 chưa được cấp khóa API V-LLM, hiện đang chạy cục bộ bằng **`BAAI/bge-small-en-v1.5`** (MIT, qua `fastembed` ONNX CPU, đạt Hit@5 = 19/20). Mã nguồn vẫn hỗ trợ chuyển sang V-LLM embedding (`--provider vllm`) nếu Mentor chốt dùng chung API ở các tuần sau.
  - **LLM chính (lọc, rút tri thức, so sánh KB, soạn nháp):** **V-LLM (Vingroup)**, cấu hình hoàn toàn qua biến môi trường `.env` sau khi được Mentor cấp khóa API.
- **Dữ liệu chuẩn (chốt từ Tuần 1–2):**
  - **KB chuẩn `wixqa-kb-v1.0`:** 100 bài thuộc 6 chủ đề từ `Wix/WixQA` (MIT).
  - **40 ca hỗ trợ giả lập:** 10 mới, 8 trùng, 6 bổ sung, 8 mâu thuẫn, 8 không dùng lại được; chia **24 ca cải tiến (dev)** và **16 ca nghiệm thu (test)** (các ca cùng bài nguồn nằm cùng tập; có cài PII giả ở $\ge$ 10 ca và prompt injection ở $\ge$ 2 ca).
  - **Bộ chuyên biệt cho Câu 2 (22 cặp đoạn văn ngoài bộ 40 ca):** **10 cặp mâu thuẫn thật** (gồm cặp lệch đúng một con số và cặp khác thứ tự bước), **8 cặp giả mâu thuẫn** (cùng thuộc tính nhưng khác điều kiện như khu vực, chế độ, loại menu — đều đúng) và **4 cặp cần người duyệt** (một bên không nêu phiên bản/gói); đánh dấu rõ chi tiết trái nhau; chia thành 2 tập dev/test.
- **Phép so sánh đối chứng (Tuần 4–5 — chỉ thay đổi đúng 1 yếu tố ở Bước 4):**
  - **Baseline (Single-pass):** Đưa toàn bộ tri thức rút ra và Top-5 bài KB (hoặc cả hai đoạn văn) cho V-LLM hỏi 1 lần để phân loại và phát hiện mâu thuẫn.
  - **Cải tiến (Atomic Claim Decomposition + Pairwise Check):** Tách tri thức hội thoại và đoạn KB liên quan thành từng ý nhỏ (atomic claims kèm điều kiện/phạm vi áp dụng), sau đó đối chiếu từng cặp ý tương ứng để phát hiện xung đột chi tiết và loại trừ trường hợp khác phạm vi/phiên bản.
- **Số đo chính:**
  - Bộ tổng quát (40 ca, chạy 3 lượt/ca): số ca gắn đúng nhãn theo từng loại (`X/N`), số ca mâu thuẫn bị bỏ lọt không cảnh báo, số PII bị lọt (mục tiêu = `0`), tỷ lệ ý có căn cứ trong bài nháp, độ ổn định giữa 3 lượt.
  - Bộ chuyên biệt Câu 2 (22 cặp): **số mâu thuẫn tìm đúng (TP)**, **số mâu thuẫn bỏ sót (FN)**, **số lần báo thừa trên cặp giả mâu thuẫn (FP)**, **số cặp cần người duyệt được gắn đúng (X/N)**, và **số lần chỉ đúng chi tiết trái nhau**.
  - Bổ sung cho phát hiện báo thừa vì tập test chỉ có 4 cặp giả: đếm thêm **số lần báo mâu thuẫn sai trên 24 ca `new`/`duplicate`/`supplement`** (10 mới + 8 trùng + 6 bổ sung) — báo dạng **X/N**, không dùng %.

## 4. Lộ trình 6 tuần tóm tắt
| Tuần | Mục tiêu chính | Đầu ra cốt lõi |
|---|---|---|
| **Tuần 1** | Hiểu nghiệp vụ, chốt KB 100 bài, dựng hàm tìm Top-5 bằng embedding cục bộ (`BAAI/bge-small-en-v1.5` do chưa có API V-LLM), chốt câu hỏi nghiên cứu | KB `wixqa-kb-v1.0` + script dựng lại, báo cáo Hit@5 trên 20 câu WixQA (`19/20`), bảng nguồn, kế hoạch 1 trang |
| **Tuần 2** | Tạo 40 ca giả lập (24 dev / 16 test) + 22 cặp mâu thuẫn thật/giả/cần duyệt, kiểm chéo nhãn | Bộ 40 ca + 22 cặp có phiên bản, hướng dẫn gắn nhãn 1 trang |
| **Tuần 3** | Viết bản mẫu 5 bước (JSON schema cố định) và đo baseline trên 24 ca dev (3 lượt/ca) | Code bản mẫu + unit test + báo cáo baseline chạy lại bằng 1 lệnh |
| **Tuần 4** | Phân loại lỗi theo bước gây lỗi đầu tiên; cài cải tiến tách ý nhỏ & đối chiếu từng cặp trên tập dev | Bảng phân loại lỗi + sơ đồ trước/sau + kết quả cải tiến trên dev |
| **Tuần 5** | Đánh giá đối chứng trên 16 ca test + phần test của 16 cặp; thử nghiệm 10 ca tiếng Việt + chấm tay 30 ý | Báo cáo trước/sau (kèm ca kém đi), bảng lỗi tiếng Việt, đối chiếu người vs AI |
| **Tuần 6** | Chạy lại toàn bộ trên môi trường sạch, viết báo cáo cuối & đề xuất cho Live Support thật, demo 2 ca | Báo cáo cuối, tag release, hướng dẫn chạy lại, 1 trang đề xuất áp dụng |
