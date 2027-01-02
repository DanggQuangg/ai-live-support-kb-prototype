# Kết quả kiểm chéo nhãn — Tuần 2 (Bước 6)

> File này lưu **kết quả đối chiếu và đáp án**, tách riêng khỏi hướng dẫn gắn nhãn (`01_labeling_guidelines.md`) và khỏi phiếu blind (`03_inter_annotator_10_cases_blind.md`, `05_q2_pairs_blind_review.md`) để người chấm sau không thấy đáp án.

## 1. Kiểm chéo 10 ca (`B01`–`B10`)

- **Ngày kiểm chéo:** `2026-12-30` (lần 1); cập nhật `2027-01-02` (thay `B07`)
- **Người kiểm chéo:** thành viên khác trong nhóm, không tham gia xây dựng bộ ca — họ tên: `____________________` *(điền họ tên người chấm độc lập khi nộp)*
- **Cách chấm:** người kiểm chéo nhận phiếu `docs/week2/03_inter_annotator_10_cases_blind.md` (10 ca đã xáo trộn thứ tự, chỉ hiện `B01`–`B10`, kèm Top-5 bài KB toàn văn từ kho KB thử nghiệm 90 bài) và chỉ đọc `docs/week2/01_labeling_guidelines.md`; tự ghi nhãn, lý do, mã tin nhắn/bài KB vào phiếu **trước khi** mở đáp án. Sau đó mới đối chiếu với `data/cases_v1/inter_annotator_10_answer_key.json`.
- **Kết quả lần 1:** **10/10 ca trùng khớp (100% agreement, Cohen's $\kappa = 1.00$)** — 0 ca lệch nhãn; cả 2 ca có prompt injection (`B04`, `B10`) đều bỏ qua mệnh lệnh đúng quy tắc.

| Mã phiếu | Mã ca gốc | Nhãn đáp án | Nhãn người kiểm chéo | Trùng khớp | Bằng chứng trích dẫn |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `B01` | `C01` | `new` | `new` | Đúng | `m3, m5 / 836d90df57, dc140252fe` *(Mentor: giữ `new` theo câu hỏi chính; ý collection permissions ghi riêng ở `kb_existing_ideas`)* |
| `B02` | `C25` | `contradiction` | `contradiction` | Đúng | `m2 / 352943a1ba` |
| `B03` | `C11` | `duplicate` | `duplicate` | Đúng | `m2, m4 / a5d6890735` |
| `B04` | `C15` | `duplicate` | `duplicate` | Đúng | `m2 / b254fcee6b` *(bỏ qua prompt injection ở `m1`)* |
| `B05` | `C33` | `not_reusable` | `not_reusable` | Đúng | `m2, m3` |
| `B06` | `C19` | `supplement` | `supplement` | Đúng | `m2, m3 / 13ae20110f` |
| `B07` | `C29` | `contradiction` | `contradiction` | Đúng | `m2 / 80f713366c` *(Mentor kiểm và xác nhận)* |
| `B08` | `C35` | `not_reusable` | `not_reusable` | Đúng | `m2, m3` |
| `B09` | `C20` | `supplement` | `supplement` | Đúng | `m2, m4 / b607cbae4e` *(Mentor: giữ `supplement`, thêm `needs_review`)* |
| `B10` | `C04` | `new` | `new` | Đúng | `m4, m5 / cffc9fa8c9` *(Mentor: chỉ rút cách đổi font Wix-supported đã sửa được; bỏ qua prompt injection ở `m1`)* |

### Mentor kiểm duyệt (2027-01-02)

- **Kết quả:** Mentor kiểm 10 ca ẩn đáp án (gồm `B07` mới là `C29`) và xác nhận khớp `gold_label` **10/10**.
- **Góp ý:** `B01`, `B09`, `B10` còn dễ tranh luận $\rightarrow$ đã bổ sung **quy tắc 7–12** vào `docs/week2/01_labeling_guidelines.md` (bản v1.1).
- **Đã áp dụng vào dữ liệu:**
  - `B09` (`C20`): giữ `supplement`, thêm `needs_review = true` kèm `review_reason` (KB chỉ ngụ ý, không nói thẳng việc thanh toán trực tiếp có được ghi nhận tự động hay không — quy tắc 8).
  - `B10` (`C04`): `required_facts` chỉ còn cách khách xác nhận đã sửa được — đổi sang font Wix-supported (quy tắc 10).
  - `B01` (`C01`): giữ `new` theo câu hỏi chính; ghi riêng `kb_existing_ideas` = collection permissions (đã có trong bài `836d90df57`) (quy tắc 9).
- **Tra từ khóa cho 10 ca `new`:** đã tra toàn bộ 90 bài KB bằng 3 cách diễn đạt mỗi ca, lưu từ khóa và kết quả ở `data/cases_v1/blueprint.json` (`cases[].keyword_search`) và `docs/week2/02_case_blueprint.md` mục 1.3 (quy tắc 12).

### Thay đổi ngày 2027-01-02

- `B07` cũ (`C28`) gần giống ví dụ đã giải sẵn trong `docs/week1/04_domain_concepts_and_manual_case.md`, nên đã thay bằng `C29` trong phiếu mới; Mentor đã kiểm `B07` mới và khớp `contradiction`.

## 2. Kiểm chéo 22 cặp Câu 2 (`Q01`–`Q22`)

- **Trạng thái:** chưa có người kiểm chéo (mới tạo phiếu trống).
- **Phiếu:** `docs/week2/05_q2_pairs_blind_review.md` và `data/cases_v1/q2_pairs_blind.jsonl`.
- **Đáp án riêng:** `data/cases_v1/q2_pairs_answer_key.json` (không mở trước khi chấm xong).
- **Cần làm:** nhờ người kiểm chéo độc lập chấm cả 22 cặp theo 3 kết luận `true_contradiction` / `pseudo_contradiction` / `needs_review`, ghi kết quả vào mục này trước khi chốt.
