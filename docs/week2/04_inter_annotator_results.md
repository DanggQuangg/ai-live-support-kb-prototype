# Kết quả kiểm chéo nhãn — Tuần 2 (Bước 6)

> File này lưu **kết quả đối chiếu và đáp án**, tách riêng khỏi hướng dẫn gắn nhãn (`01_labeling_guidelines.md`) và khỏi phiếu blind (`03_inter_annotator_10_cases_blind.md`, `05_q2_pairs_blind_review.md`) để người chấm sau không thấy đáp án.

## 1. Kiểm chéo 10 ca (`B01`–`B10`)

- **Ngày kiểm chéo:** `2026-12-30` (lần 1); cập nhật `2027-01-02` (thay `B07`)
- **Người kiểm chéo:** thành viên khác trong nhóm, không tham gia xây dựng bộ ca — họ tên: `Trần Xuân Trường`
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

- **Ngày kiểm chéo:** `2027-01-02`
- **Người kiểm chéo:** `Trần Xuân Trường` (độc lập, không xem đáp án hay tiêu đề bài nguồn)
- **Cách chấm:** người kiểm chéo chỉ nhận `docs/week2/01_labeling_guidelines.md` và phiếu trống `docs/week2/05_q2_pairs_blind_review.md` (22 cặp xáo trộn `Q01`–`Q22`, chỉ gồm Đoạn A và Đoạn B), chọn 1 trong 3 kết luận (`true_contradiction`, `pseudo_contradiction`, `needs_review`) kèm lý do, rồi mới đối chiếu với `data/cases_v1/q2_pairs_answer_key.json`.
- **Kết quả lần 1:** **15/22 cặp trùng khớp** (Cohen's $\kappa = 0.5032$), **7/22 cặp lệch**:
  - `pseudo_contradiction`: **8/8** trùng khớp
  - `true_contradiction`: **6/10** trùng khớp (4 cặp lệch sang `needs_review`: `Q04`, `Q16`, `Q19`, `Q22`)
  - `needs_review`: **1/4** trùng khớp (3 cặp lệch sang `true_contradiction`: `Q01`, `Q06`, `Q14`)

| Mã phiếu | Mã cặp | Split | Đáp án | Người kiểm chéo | Khớp | Lý do người kiểm chéo ghi |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `Q01` | `P22` | `test` | `needs_review` | `true_contradiction` | Lệch | Bắt buộc bật Velo Dev Mode hay không. |
| `Q02` | `P08` | `test` | `true_contradiction` | `true_contradiction` | Đúng | Có cần sự đồng ý của chủ thẻ hay không. |
| `Q03` | `P19` | `dev` | `needs_review` | `needs_review` | Đúng | Thiếu loại Editor và phiên bản giao diện. |
| `Q04` | `P17` | `dev` | `true_contradiction` | `needs_review` | Lệch | KB chưa xác định rõ thứ tự bắt buộc giữa hai thao tác. |
| `Q05` | `P16` | `test` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Văn bản mặc định chưa sửa và đã sửa. |
| `Q06` | `P21` | `test` | `needs_review` | `true_contradiction` | Lệch | Courses có hỗ trợ membership và package hay không. |
| `Q07` | `P15` | `test` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Khác khu vực Mỹ và EU. |
| `Q08` | `P02` | `dev` | `true_contradiction` | `true_contradiction` | Đúng | Thay đổi hay giữ nguyên địa chỉ email gửi. |
| `Q09` | `P10` | `dev` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Khác thời lượng buffer. |
| `Q10` | `P05` | `test` | `true_contradiction` | `true_contradiction` | Đúng | Rich Text có lưu và hiển thị định dạng hay không. |
| `Q11` | `P12` | `dev` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Khác chế độ quản lý tồn kho. |
| `Q12` | `P18` | `test` | `true_contradiction` | `true_contradiction` | Đúng | Thời gian tối đa 48 giờ so với 24 giờ. |
| `Q13` | `P14` | `test` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Thêm Bookings và nhận booking là hai thao tác khác nhau. |
| `Q14` | `P20` | `dev` | `needs_review` | `true_contradiction` | Lệch | Có cần nâng cấp để đồng bộ lịch hay không. |
| `Q15` | `P07` | `test` | `true_contradiction` | `true_contradiction` | Đúng | Yêu cầu trùng khớp danh tính chủ tài khoản. |
| `Q16` | `P06` | `test` | `true_contradiction` | `needs_review` | Lệch | KB chưa khẳng định Facebook business page là điều kiện bắt buộc. |
| `Q17` | `P11` | `dev` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Khác loại menu: in-page và advanced menu. |
| `Q18` | `P09` | `dev` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Cùng giới hạn 1.000 mục. |
| `Q19` | `P01` | `dev` | `true_contradiction` | `needs_review` | Lệch | Chưa xác định giới hạn 1 GB của KB có áp dụng cho nhập CSV hay không. |
| `Q20` | `P03` | `dev` | `true_contradiction` | `true_contradiction` | Đúng | Có thể chuyển dịch vụ sang danh mục khác hay không. |
| `Q21` | `P13` | `test` | `pseudo_contradiction` | `pseudo_contradiction` | Đúng | Khác đối tượng thanh toán: dịch vụ và membership plan. |
| `Q22` | `P04` | `dev` | `true_contradiction` | `needs_review` | Lệch | Chưa xác định đoạn KB có nói về Klarna hay không. |

### Phân tích 7 cặp lệch và hướng xử lý trước khi chốt

Cả 7 cặp lệch rơi vào đúng 2 nguyên nhân rõ ràng (cả hai đều là phản hồi hữu ích cho việc hoàn thiện bộ cặp Câu 2):

1. **Đoạn trích KB quá ngắn, thiếu chủ thể hoặc bước đối chiếu (`Q04/P17`, `Q16/P06`, `Q19/P01`, `Q22/P04` — đáp án `true_contradiction`, người chấm chọn `needs_review`):**
   - `Q19` (`P01`): `kb_excerpt` chỉ ghi *"The file size cannot be larger than 1 GB."* — không có chữ CSV/import nên khi đọc ẩn tiêu đề bài không rõ có cùng đối tượng không.
   - `Q22` (`P04`): `kb_excerpt` ghi *"You get fully paid upfront..."* — không nhắc tên Klarna trong đoạn trích.
   - `Q04` (`P17`): `kb_excerpt` cắt dừng ở bước chọn dataset, chưa bao gồm câu về `Click action connects to` ở bước sau.
   - `Q16` (`P06`): `kb_excerpt` là câu giới thiệu *"Add a 'Book' button to your Facebook business page..."*, chưa nói thẳng bắt buộc phải là business page (KB chỉ ngụ ý).
   - **Hướng xử lý:** Mở rộng `kb_excerpt` (vẫn cắt nguyên văn từ bài KB) hoặc đính kèm ngữ cảnh tiêu đề bài nguồn cho 4 cặp này để hai vế cùng chỉ rõ một đối tượng.
2. **Cặp `needs_review` chưa thể hiện dấu hiệu thiếu phiên bản/gói (`Q01/P22`, `Q06/P21`, `Q14/P20` — đáp án `needs_review`, người chấm chọn `true_contradiction`):**
   - Cả hai vế trong 3 cặp này phủ định thẳng nhau (*need to enable* vs *without enabling*; *not available* vs *can offer*; *upgrade* vs *without upgrading*) mà không bên nào nhắc tới phiên bản/gói hay thời điểm, nên khi đọc độc lập người chấm nhận định là `true_contradiction` (khác với `Q03/P19` có từ khóa *responsive section* gợi ý khác loại editor nên khớp `needs_review`).
   - **Hướng xử lý:** Bàn với Mentor trước khi chốt — một là chỉnh 3 cặp `P20`, `P21`, `P22` để một bên nêu rõ điều kiện phiên bản/gói (ví dụ Wix Studio / gói cụ thể) còn bên kia bỏ trống; hai là chuyển nhãn phù hợp và bổ sung cặp `needs_review` mới rõ ràng hơn.
