# Tóm tắt tài liệu tham khảo: AI Knowledge Assist & Nghiên cứu của Fin (Intercom)

Tài liệu này tổng hợp cách hai hệ thống tiêu biểu — **AI Knowledge Assist** (bài báo nghiên cứu, EMNLP Industry Track) và **Fin AI Agent của Intercom** (kinh nghiệm sản phẩm thực tế) — giải quyết ba bài toán cốt lõi: **lọc nhiễu**, **khử trùng lặp**, và **đánh giá chất lượng**, cùng bài học rút ra cho bản mẫu AI Live Support.

---

## 1. AI Knowledge Assist (EMNLP Industry Track)

**Bối cảnh:** Giải quyết bài toán "khởi động lạnh" (cold-start) khi doanh nghiệp muốn triển khai chatbot RAG hỗ trợ khách hàng nhưng chưa có sẵn kho KB chuẩn, trong khi lại có rất nhiều lịch sử hội thoại tổng đài/chat.

- **Cách lọc (Filtering):**
  - Dùng LLM đọc toàn bộ hội thoại thô giữa khách hàng và tổng đài viên để tách riêng các câu hỏi mang tính tìm kiếm thông tin (information-seeking) đã có hướng giải quyết rõ ràng.
  - Tự động loại bỏ nhiễu hội thoại: lời chào hỏi xã giao, câu cảm ơn, nội dung ngắt quãng, câu hỏi chưa giải quyết hoặc thông tin riêng tư không dùng lại được.
  - Đồng thời viết lại (rewrite) cặp hỏi–đáp thành dạng **độc lập (stand-alone)** để người đọc hiểu ngay mà không cần xem lại đoạn chat gốc.
- **Cách khử trùng lặp (Deduplication):**
  - Khách hàng thường hỏi cùng một vấn đề theo hàng chục cách diễn đạt khác nhau.
  - Hệ thống chuyển toàn bộ câu hỏi đã rút trích thành vector bằng mô hình embedding (ví dụ `BGE-Large`), sau đó chạy thuật toán phân cụm theo mật độ **DBSCAN** dựa trên khoảng cách cosine để gom các cặp hỏi–đáp cùng ngữ nghĩa vào từng cụm.
  - Ở mỗi cụm, LLM tổng hợp/chọn ra **1 cặp hỏi–đáp đại diện duy nhất (canonical QA)** để đề xuất đưa vào KB (qua bước con người duyệt).
- **Cách đánh giá (Evaluation):**
  - Đánh giá trên dữ liệu thực tế của **20 công ty** khác nhau.
  - Đo chất lượng bằng cả đánh giá tự động và đánh giá của con người trên chất lượng cặp QA rút ra, độ chính xác khi dùng KB mới tạo để trả lời các truy vấn hỗ trợ (>90% độ chính xác trên câu hỏi tìm thông tin), đồng thời so sánh hiệu quả giữa LLM mã nguồn mở fine-tune (như LLaMA-3.1-8B) với các LLM đóng lớn hơn.

---

## 2. Nghiên cứu và sản phẩm Fin (Intercom)

**Bối cảnh:** Fin là AI Agent vận hành thực tế trên hàng nghìn doanh nghiệp, kết nối trực tiếp giữa luồng hội thoại khách hàng và kho tri thức (Knowledge Hub) từ nhiều nguồn (Help Center, Notion, Confluence, ...).

- **Cách lọc (Filtering):**
  - Tập trung phân tích các hội thoại mà **bot không trả lời được / phải chuyển sang chuyên viên (handoff)** rồi so sánh với cách chuyên viên đã giải quyết thành công để tìm đúng "khoảng trống tri thức" (knowledge gaps).
  - Hỗ trợ phân tách theo **nhóm đối tượng (audience segmentation)** (ví dụ khu vực, gói dịch vụ) để không trộn lẫn quy định của nhóm này sang nhóm khác.
- **Cách khử trùng lặp (Deduplication):**
  - **Bài học thực tế rất quan trọng:** Ở phiên bản đầu, việc so sánh từng cặp hỏi–đáp đơn lẻ với KB và bỏ cặp trùng vẫn sinh ra quá nhiều gợi ý trùng lặp gây quá tải cho người quản trị KB.
  - Ở phiên bản sau, Fin chuyển sang **gom cụm nhiều hội thoại cùng ý định (clustering conversations)** và **chỉ đề xuất tạo/sửa bài khi có bằng chứng lặp lại từ nhiều hội thoại**, kèm tính năng quét trùng lặp và cảnh báo **mâu thuẫn giữa các tài liệu** trong Knowledge Hub.
  - Mọi đề xuất đều hiển thị dạng **diff (so sánh cũ – mới)** kèm trích dẫn đoạn hội thoại nguồn để **con người luôn là người duyệt**.
- **Cách đánh giá (Evaluation):**
  - Gắn trực tiếp với chỉ số sản phẩm thực tế: tỷ lệ tự giải quyết được câu hỏi (resolution rate), tỷ lệ chuyển chuyên viên (escalation rate), tỷ lệ đề xuất bài nháp được người quản trị KB chấp nhận (acceptance rate), và mức độ giảm câu hỏi lặp lại sau khi cập nhật KB.

---

## 3. Bảng so sánh & Bài học áp dụng cho bản mẫu AI Live Support

| Khía cạnh | AI Knowledge Assist | Fin (Intercom) | Áp dụng vào bản mẫu của chúng ta |
|---|---|---|---|
| **Lọc đầu vào** | LLM lọc bỏ xã giao/nhiễu và viết lại thành QA độc lập | Ưu tiên ca bot trượt nhưng chuyên viên giải quyết thành công; tách theo đối tượng | **Bước 2 (Lọc)** kiểm tra rõ 2 điều kiện: *đã giải quyết chưa* và *có dùng lại được cho người khác không*; **Bước 3** viết lại độc lập kèm *điều kiện áp dụng*. |
| **Khử trùng lặp & đối chiếu KB** | Embedding + DBSCAN gom cụm câu hỏi tương tự -> chọn 1 đại diện | Gom nhiều hội thoại + đối chiếu KB để phát hiện cả *trùng* và *mâu thuẫn* | **Bước 4** tìm Top-5 bài KB gần nhất bằng embedding (Tuần 1 chạy cục bộ bằng `BAAI/bge-small-en-v1.5` do chưa được cấp API V-LLM; hỗ trợ chuyển sang V-LLM qua `.env` khi có API), đối chiếu phân loại 4 nhãn (`mới`, `trùng`, `bổ sung`, `mâu thuẫn`). Đặc biệt nhấn mạnh **Câu 2: phát hiện mâu thuẫn theo từng ý nhỏ** và chú ý phân biệt điều kiện/đối tượng áp dụng (giống audience segmentation của Fin). |
| **Kiểm soát an toàn & duyệt** | Đề xuất QA đại diện cho người quản trị duyệt | Human-in-the-loop bắt buộc, hiển thị diff + trích dẫn nguồn | **Bước 1** che PII trước khi xử lý; **Bước 5** chỉ soạn nháp hoặc đặt 2 đoạn mâu thuẫn cạnh nhau kèm dẫn nguồn tin nhắn & đoạn KB — **không bao giờ tự sửa KB**. |
| **Cách đánh giá** | Đánh giá chất lượng QA & độ chính xác trả lời trên 20 công ty | Đo tỷ lệ duyệt bài, giảm handoff, độ chính xác câu trả lời | Đo định lượng từng bước trên bộ 40 ca + 16 cặp mâu thuẫn (chạy 3 lượt kiểm tra độ dao động), kèm chấm tay đối chiếu 30 ý ở Tuần 5 để kiểm chứng độ tin cậy của AI chấm điểm. |
