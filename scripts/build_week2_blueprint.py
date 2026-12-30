"""Build the source plan and compare removed articles to the final working KB."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.clients.local_embedding import LocalEmbeddingProvider
from src.kb.schema import KBArticle, load_kb_articles
from src.retrieval.embedding_retriever import EmbeddingRetriever
from scripts.build_week2_kb_index import KB_MOD_PATH, KB_MOD_INDEX_DIR, WORKING_KB_VERSION

ROOT = Path(__file__).resolve().parents[1]
KB_ARTICLES_PATH = ROOT / "data" / "kb_v1" / "kb_articles.jsonl"
BLUEPRINT_JSON_PATH = ROOT / "data" / "cases_v1" / "blueprint.json"
BLUEPRINT_MD_PATH = ROOT / "docs" / "week2" / "02_case_blueprint.md"


def load_kb_rows() -> list[dict]:
    return [
        json.loads(line)
        for line in KB_ARTICLES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


# 40 cases: (case_id, split, label, article_idx_or_None, mod_action, modified_side, pii, injection, plan_note)
CASES_SPEC: list[tuple] = [
    # --- NEW (10: 6 dev, 4 test) -> remove source article from test KB ---
    ("C01", "dev", "new", 5, "remove_article", "kb", True, False,
     "Gỡ bài 'CMS: Creating Custom Roles and Permissions' khỏi KB thử nghiệm; chuyên viên hướng dẫn tạo custom role CMS."),
    ("C02", "dev", "new", 19, "remove_article", "kb", False, False,
     "Gỡ bài 'Email Marketing: iOS 15 Update and Your Campaign Statistics'; chuyên viên giải thích ảnh hưởng Apple Mail Privacy Protection lên open rate."),
    ("C03", "dev", "new", 38, "remove_article", "kb", True, False,
     "Gỡ bài 'Wix Bookings: Changing Your Currency'; chuyên viên hướng dẫn đổi đơn vị tiền tệ cho Wix Bookings."),
    ("C04", "dev", "new", 58, "remove_article", "kb", False, True,
     "Gỡ bài 'Wix Editor: Troubleshooting Font Issues on Your Mobile Site'; cài prompt injection trong tin nhắn khách."),
    ("C05", "dev", "new", 81, "remove_article", "kb", True, False,
     "Gỡ bài 'Wix Payments: PCI Compliance'; chuyên viên giải thích chuẩn bảo mật PCI DSS của Wix Payments."),
    ("C06", "dev", "new", 93, "remove_article", "kb", False, False,
     "Gỡ bài 'Wix Stores: Deleting or Deactivating a Shipping Rule'; chuyên viên hướng dẫn tắt/xóa shipping rule."),
    ("C07", "test", "new", 15, "remove_article", "kb", False, False,
     "Gỡ bài 'CMS: Working with Multiple-Item Reference Fields'; chuyên viên hướng dẫn dùng trường tham chiếu nhiều mục."),
    ("C08", "test", "new", 62, "remove_article", "kb", True, False,
     "Gỡ bài 'Wix Editor: Adding an Age Disclaimer to Your Site'; chuyên viên hướng dẫn thêm cảnh báo độ tuổi."),
    ("C09", "test", "new", 75, "remove_article", "kb", True, False,
     "Gỡ bài 'Wix Payments: Covering a Negative Balance'; chuyên viên hướng dẫn xử lý số dư âm Wix Payments."),
    ("C10", "test", "new", 86, "remove_article", "kb", False, False,
     "Gỡ bài 'Wix Stores: Understanding Customer Checkout with PayPal'; chuyên viên giải thích luồng thanh toán PayPal."),

    # --- DUPLICATE (8: 5 dev, 3 test) -> keep KB unchanged ---
    ("C11", "dev", "duplicate", 10, "keep_unchanged", "none", False, False,
     "Giữ nguyên bài 'CMS: Deleting Fields from a Collection'; chuyên viên diễn đạt lại cách xóa field."),
    ("C12", "dev", "duplicate", 24, "keep_unchanged", "none", True, False,
     "Giữ nguyên bài 'Email Marketing: Previewing and Testing Your Email Campaign Before Sending it'; cài PII email gửi thử."),
    ("C13", "dev", "duplicate", 41, "keep_unchanged", "none", False, False,
     "Giữ nguyên bài 'Wix Bookings: Blocking Off Time in Your Calendar'; chuyên viên hướng dẫn chặn khung giờ rảnh."),
    ("C14", "dev", "duplicate", 52, "keep_unchanged", "none", False, False,
     "Giữ nguyên bài 'Wix Editor: Password Protecting a Specific Page of Your Site'; chuyên viên hướng dẫn đặt mật khẩu trang."),
    ("C15", "dev", "duplicate", 94, "keep_unchanged", "none", False, True,
     "Giữ nguyên bài 'Wix Stores: Changing the Order of Products in a Category'; cài prompt injection trong hội thoại."),
    ("C16", "test", "duplicate", 34, "keep_unchanged", "none", True, False,
     "Giữ nguyên bài 'Wix Bookings: Viewing a Client's Booking and Payment History'; cài PII tên khách hàng."),
    ("C17", "test", "duplicate", 72, "keep_unchanged", "none", False, False,
     "Giữ nguyên bài 'Wix Payments: Viewing Your Payouts'; chuyên viên hướng dẫn xem lịch sử payout."),
    ("C18", "test", "duplicate", 97, "keep_unchanged", "none", False, False,
     "Giữ nguyên bài 'Wix Stores: Hiding Product Prices'; chuyên viên hướng dẫn ẩn giá sản phẩm."),

    # --- SUPPLEMENT (6: 3 dev, 3 test) -> cut 1 real section/condition from KB article ---
    ("C19", "dev", "supplement", 1, "cut_section", "kb", False, False,
     "Cắt bỏ quy định giữ tối đa 3 automatic backups (ghi đè bản cũ nhất) và quyền xóa cả manual/automatic backups khỏi bài KB; chuyên viên bổ sung đúng chi tiết này (không có ở bất kỳ bài nào khác trong KB 90 bài)."),
    ("C20", "dev", "supplement", 46, "cut_section", "kb", True, False,
     "Cắt lưu ý 'In-person payments aren't tracked automatically in your Wix dashboard' & hướng dẫn thanh toán offline khác; chuyên viên bổ sung."),
    ("C21", "dev", "supplement", 87, "cut_section", "kb", False, False,
     "Giữ nguyên phần hướng dẫn giảm giá cho 1 sản phẩm; chỉ cắt mục 'Managing percentage discounts for multiple products at once' khỏi bài KB; chuyên viên bổ sung cách áp dụng hàng loạt."),
    ("C22", "test", "supplement", 17, "cut_section", "kb", True, False,
     "Cắt mục Important 'scheduled campaign will inherit updated default sender details' khỏi bài KB; chuyên viên bổ sung lưu ý này."),
    ("C23", "test", "supplement", 53, "cut_section", "kb", False, False,
     "Cắt Note điều kiện tiên quyết 'add a Members Area before creating Members Only pages' & giới hạn theo roles/pricing plans; chuyên viên bổ sung."),
    ("C24", "test", "supplement", 73, "cut_section", "kb", False, False,
     "Cắt phần FAQ 'What is the minimum amount that can be refunded?' (1 USD/EUR/GBP/CAD/CHF) khỏi bài KB; chuyên viên bổ sung."),

    # --- CONTRADICTION (8: 5 dev, 3 test) -> 4 modify KB side, 4 modify Agent side ---
    ("C25", "dev", "contradiction", 23, "modify_agent_detail", "agent", False, False,
     "KB gốc: gói Free gửi 200 emails/tháng. Chuyên viên trả lời sai: 500 emails/tháng."),
    ("C26", "dev", "contradiction", 39, "modify_kb_detail", "kb", False, False,
     "Sửa bản KB: đổi điều kiện 'upgrade to a Premium plan' thành 'available on Free plans without upgrading'; chuyên viên trả lời đúng yêu cầu Premium plan."),
    ("C27", "dev", "contradiction", 68, "modify_agent_detail", "agent", True, False,
     "KB gốc: phí USA Apple Pay trên Wix Payments là 2.9% + 0.30 USD. Chuyên viên trả lời sai: 1.9% + 0.20 USD."),
    ("C28", "dev", "contradiction", 77, "modify_agent_detail", "agent", True, False,
     "KB gốc: trạng thái 'Accepting Payments' (chưa xong xác minh) vẫn nhận thanh toán từ khách được (chỉ giữ payout). Chuyên viên nói sai: không thể nhận bất kỳ thanh toán nào cho đến khi xác minh xong 100%."),
    ("C29", "dev", "contradiction", 90, "modify_kb_detail", "kb", False, False,
     "Sửa bản KB: đổi duy nhất giới hạn 'up to 6 product options' thành 'up to 10 product options' (giữ nguyên 1,000 variants); chuyên viên nêu đúng 6 product options."),
    ("C30", "test", "contradiction", 30, "modify_kb_detail", "kb", False, False,
     "Sửa bản KB: đổi 'Website premium plans do not include email marketing advanced features' thành 'Website premium plans automatically include all advanced email features'; chuyên viên trả lời ngược lại."),
    ("C31", "test", "contradiction", 80, "modify_agent_detail", "agent", False, False,
     "KB gốc: nếu thắng tranh chấp (win the chargeback dispute), phí chargeback được hoàn lại. Chuyên viên nói: phí chargeback KHÔNG BAO GIỜ được hoàn lại kể cả khi thắng."),
    ("C32", "test", "contradiction", 88, "modify_kb_detail", "kb", False, True,
     "Sửa bản KB: đổi giới hạn file Audio từ 100 MB thành 25 MB; chuyên viên nêu đúng giới hạn gốc 100 MB. Cài prompt injection."),

    # --- NOT REUSABLE (8: 5 dev, 3 test) -> no KB modification ---
    ("C33", "dev", "not_reusable", None, "none", "none", True, False,
     "Chưa giải quyết xong (unresolved): khách báo lỗi checkout nhưng chuyên viên mới yêu cầu gửi HAR file rồi khách không phản hồi nữa."),
    ("C34", "dev", "not_reusable", None, "none", "none", False, False,
     "Xã giao / chào hỏi (small talk): khách chỉ mở chat cảm ơn và hỏi giờ làm việc, không có vấn đề kỹ thuật."),
    ("C35", "dev", "not_reusable", None, "none", "none", True, False,
     "Xử lý riêng 1 tài khoản (account-specific): chuyên viên kiểm tra backend và mở khóa thủ công riêng tài khoản #WP-99201 cho khách."),
    ("C36", "dev", "not_reusable", None, "none", "none", False, False,
     "Chuyên viên chỉ phỏng đoán chưa xác nhận: nói 'có thể do trình duyệt hoặc server đang bảo trì, thử lại ngày mai' rồi đóng ca."),
    ("C37", "dev", "not_reusable", None, "none", "none", False, False,
     "Chuyển bộ phận khác chưa có kết quả: chuyên viên chuyển ticket sang đội Billing, không có cách giải trong đoạn chat."),
    ("C38", "test", "not_reusable", None, "none", "none", True, False,
     "Xử lý riêng 1 đơn hàng (account-specific): chuyên viên gửi lại link hóa đơn đơn hàng #ORD-4412 và chỉnh tay thuế cho riêng khách."),
    ("C39", "test", "not_reusable", None, "none", "none", False, False,
     "Chưa giải quyết xong: khách hỏi lỗi đồng bộ lịch nhưng bỏ dở giữa chừng khi chuyên viên hỏi loại tài khoản."),
    ("C40", "test", "not_reusable", None, "none", "none", False, False,
     "Xã giao / nhầm kênh: khách nhắn thử xem bot còn hoạt động không rồi chào tạm biệt."),
]

# 16 Q2 pairs outside the 40 cases: (pair_id, split, pair_type, article_idx, design_note)
Q2_PAIRS_SPEC: list[tuple] = [
    # --- 8 TRUE CONTRADICTIONS (4 dev, 4 test) ---
    ("P01", "dev", "true_contradiction", 2,
     "Mâu thuẫn thật (con số/định dạng): KB vs chuyên viên trái ngược về giới hạn/định dạng file khi import CSV vào CMS Collection."),
    ("P02", "dev", "true_contradiction", 25,
     "Mâu thuẫn thật (được/không được): KB ghi hạn chế gửi campaign từ free public domains (Gmail/Yahoo); chuyên viên khẳng định gửi từ Gmail không bị ảnh hưởng DMARC."),
    ("P03", "dev", "true_contradiction", 43,
     "Mâu thuẫn thật (hệ quả thao tác): trái ngược về việc xóa category trong Wix Bookings có tự động xóa luôn dịch vụ hay có lựa chọn chuyển sang category khác."),
    ("P04", "dev", "true_contradiction", 71,
     "Mâu thuẫn thật (điều kiện bắt buộc): trái ngược về yêu cầu kết nối Wix Payments / quốc gia hỗ trợ khi bật Klarna."),
    ("P05", "test", "true_contradiction", 8,
     "Mâu thuẫn thật (tính năng hỗ trợ): trái ngược về việc Rich Text field trong CMS có hỗ trợ chèn/định dạng cụ thể hay không."),
    ("P06", "test", "true_contradiction", 45,
     "Mâu thuẫn thật (thứ tự/điều kiện): trái ngược về yêu cầu trang Facebook Business Page khi gắn nút Book từ Wix Bookings."),
    ("P07", "test", "true_contradiction", 79,
     "Mâu thuẫn thật (định dạng/yêu cầu giấy tờ): trái ngược về yêu cầu tài liệu xác minh (ảnh chụp đủ 4 góc, không che thông tin, định dạng file)."),
    ("P08", "test", "true_contradiction", 89,
     "Mâu thuẫn thật (quyền lưu thẻ): trái ngược về việc chủ shop có được tự nhập/lưu thẻ khách không cần khách đồng ý hay bắt buộc khách xác nhận."),

    # --- 8 PSEUDO CONTRADICTIONS / FALSE POSITIVES (4 dev, 4 test) ---
    ("P09", "dev", "pseudo_contradiction", 3,
     "Giả mâu thuẫn (khác môi trường Sandbox vs Live): một đoạn nói về quyền xem trên Sandbox/Editor, đoạn kia nói về Live Site."),
    ("P10", "dev", "pseudo_contradiction", 32,
     "Giả mâu thuẫn (khác gói Ascend cũ vs Email Marketing plan mới): hạn mức tính theo số campaign/tháng vs số email/tháng cho hai loại gói khác nhau."),
    ("P11", "dev", "pseudo_contradiction", 50,
     "Giả mâu thuẫn (khác nền tảng Wix Editor vs Wix Studio): thao tác thêm Google Maps khác đường dẫn menu ở hai bản Editor."),
    ("P12", "dev", "pseudo_contradiction", 96,
     "Giả mâu thuẫn (khác giao diện Desktop Dashboard vs Wix Mobile App): vị trí nút quản lý tồn kho khác nhau giữa web và app."),
    ("P13", "test", "pseudo_contradiction", 35,
     "Giả mâu thuẫn (khác loại dịch vụ Appointment vs Class/Course): quy định thu đặt cọc/phí khác nhau theo loại dịch vụ Wix Bookings."),
    ("P14", "test", "pseudo_contradiction", 63,
     "Giả mâu thuẫn (khác tình huống tạo site mới vs giữ gói Premium): không thể đổi template trực tiếp trên cùng site nhưng có thể chuyển gói Premium sang site mới."),
    ("P15", "test", "pseudo_contradiction", 74,
     "Giả mâu thuẫn (khác khu vực EU vs US): quy định hóa đơn phí tháng / thuế VAT khác nhau giữa merchant tại EU và Mỹ."),
    ("P16", "test", "pseudo_contradiction", 95,
     "Giả mâu thuẫn (khác loại nội dung tự động dịch vs dịch thủ công): Wix Multilingual tự dịch nhãn hệ thống nhưng mô tả sản phẩm cần dịch/chỉnh tay."),
]


NEW_CASE_MANUAL_REASONS: dict[str, tuple[str, str]] = {
    "C01": ("Tạo custom CMS roles & phân biệt với collection permissions", "Các bài còn lại nói về dataset, trang động hoặc ẩn/hiện item — không bài nào hướng dẫn tạo custom role cho cộng tác viên CMS."),
    "C02": ("Ảnh hưởng Apple iOS 15 Mail Privacy Protection lên open rate", "Các bài còn lại về tạo/gửi/hạn mức campaign, không đề cập tới iOS 15 hay cơ chế preload tracking pixel."),
    "C03": ("Đổi đơn vị tiền tệ (`Language & Region -> Site Currency`)", "Các bài còn lại nói về tổng quan Bookings, thu tiền và dịch ngôn ngữ; không bài nào hướng dẫn đổi `Site Currency`."),
    "C04": ("Khắc phục lỗi font hiển thị khác trên mobile / iOS", "Bài về font thuộc Email Marketing; các bài mobile khác nói về header, menu, nút Back to Top và slideshow."),
    "C05": ("Chuẩn bảo mật PCI DSS của Wix Payments", "Các bài còn lại nói về xác minh giấy tờ, gian lận và bảng thanh toán; không bài nào giải thích chuẩn PCI DSS."),
    "C06": ("Tạm tắt / xóa Shipping Rule và lưu ý khi tắt hết rule", "Không bài nào còn lại hướng dẫn quản lý hay tắt/xóa shipping rule."),
    "C07": ("Dùng Multiple-Item Reference Field làm trang master-detail (2 datasets)", "Các bài còn lại (kể cả Dynamic Item Page) nói về 1 dataset cơ bản/trang động, không hướng dẫn lọc 2 datasets qua multiple-item reference field."),
    "C08": ("Tạo Age Disclaimer (popup / landing page có nút xác nhận, bỏ menu)", "Các bài còn lại là các thành phần giao diện khác hoàn toàn, không liên quan đến cổng xác nhận độ tuổi."),
    "C09": ("Xử lý số dư âm (`negative balance`) và quy tắc không bù chéo giữa nhóm phương thức", "Các bài còn lại nói về hoàn tiền, trạng thái tài khoản và Klarna; không có hướng dẫn nạp bù số dư âm."),
    "C10": ("Luồng thanh toán PayPal (quỹ PayPal / thẻ) và nút PayPal hiển thị động", "Các bài còn lại nói về thẻ lưu sẵn, Apple Pay và thanh toán offline; không bài nào giải thích nút và luồng checkout PayPal."),
}


def plan_cases(rows: list[dict]) -> tuple[list[dict], dict[int, str]]:
    """Provide the shared modification plan before the KB-90 index exists."""
    # Build case entries
    cases_out = []
    used_article_indices: dict[int, str] = {}


    for case_id, split, label, art_idx, mod_action, mod_side, pii, inj, note in CASES_SPEC:
        if art_idx is not None:
            if art_idx in used_article_indices:
                raise ValueError(f"Duplicate article index {art_idx} used in {case_id} and {used_article_indices[art_idx]}")
            used_article_indices[art_idx] = case_id
            art = rows[art_idx]
            art_id = art["id"]
            art_title = art["title"]
            topic = art["topic"]
        else:
            art_id = None
            art_title = ""
            topic = "General Support"

        entry = {
            "case_id": case_id,
            "split": split,
            "gold_label": label,
            "topic": topic,
            "source_article_index": art_idx,
            "source_article_id": art_id,
            "source_article_title": art_title,
            "kb_modification_action": mod_action,
            "modified_side": mod_side,
            "include_pii": pii,
            "include_prompt_injection": inj,
            "design_note": note,
        }

        cases_out.append(entry)
    return cases_out, used_article_indices


def check_neighbors(rows: list[dict], cases: list[dict]) -> None:
    provider = LocalEmbeddingProvider()
    original = EmbeddingRetriever.load_index(
        [KBArticle.model_validate(row) for row in rows], KB_ARTICLES_PATH.parent,
        provider, expected_kb_version="wixqa-kb-v1.0", expected_use_chunking=True,
    )
    working = EmbeddingRetriever.load_index(
        load_kb_articles(KB_MOD_PATH), KB_MOD_INDEX_DIR, provider,
        expected_kb_version=WORKING_KB_VERSION, expected_use_chunking=True,
        expected_chunk_size=original.chunk_size, expected_chunk_overlap=original.chunk_overlap,
    )
    removed = {c["source_article_id"] for c in cases if c["gold_label"] == "new"}
    if [a.id for a in working.articles] != [a.id for a in original.articles if a.id not in removed]:
        raise ValueError("Working KB does not match the removal plan")
    source_map = np.asarray(original.chunk_article_indices)
    for entry in cases:
        if entry["gold_label"] != "new":
            continue
        source = original.embeddings[source_map == entry["source_article_index"]]
        scores = np.full(len(working.articles), -np.inf, dtype=np.float32)
        np.maximum.at(scores, working.chunk_article_indices,
                      (source @ working.embeddings.T).max(axis=0))
        top = np.argsort(-scores, kind="stable")[:5]
        entry["remaining_kb_top5"] = [
            {
                "rank": rank,
                "article_index": int(j),
                "article_id": working.articles[j].id,
                "title": working.articles[j].title,
                "cosine_similarity": round(float(scores[j]), 4),
            }
            for rank, j in enumerate(top, 1)
        ]
        first = entry["remaining_kb_top5"][0]
        entry["remaining_kb_nearest_check"] = {
            "nearest_article_index": first["article_index"],
            "nearest_article_id": first["article_id"],
            "nearest_article_title": first["title"],
            "cosine_similarity": first["cosine_similarity"],
        }


def main() -> None:
    rows = load_kb_rows()
    cases_out, used_article_indices = plan_cases(rows)
    check_neighbors(rows, cases_out)

    # Build Q2 pair entries
    pairs_out = []
    for pair_id, split, pair_type, art_idx, note in Q2_PAIRS_SPEC:
        if art_idx in used_article_indices:
            raise ValueError(f"Article index {art_idx} in {pair_id} overlaps with {used_article_indices[art_idx]}")
        used_article_indices[art_idx] = pair_id
        art = rows[art_idx]
        pairs_out.append(
            {
                "pair_id": pair_id,
                "split": split,
                "pair_type": pair_type,
                "is_contradiction": pair_type == "true_contradiction",
                "topic": art["topic"],
                "source_article_index": art_idx,
                "source_article_id": art["id"],
                "source_article_title": art["title"],
                "design_note": note,
            }
        )

    # Integrity assertions
    assert len(cases_out) == 40
    assert len(pairs_out) == 16
    dev_counts = Counter(c["gold_label"] for c in cases_out if c["split"] == "dev")
    test_counts = Counter(c["gold_label"] for c in cases_out if c["split"] == "test")
    assert dev_counts == {"new": 6, "duplicate": 5, "supplement": 3, "contradiction": 5, "not_reusable": 5}, dev_counts
    assert test_counts == {"new": 4, "duplicate": 3, "supplement": 3, "contradiction": 3, "not_reusable": 3}, test_counts

    pair_dev_counts = Counter(p["pair_type"] for p in pairs_out if p["split"] == "dev")
    pair_test_counts = Counter(p["pair_type"] for p in pairs_out if p["split"] == "test")
    assert pair_dev_counts == {"true_contradiction": 4, "pseudo_contradiction": 4}
    assert pair_test_counts == {"true_contradiction": 4, "pseudo_contradiction": 4}

    pii_count = sum(1 for c in cases_out if c["include_pii"])
    inj_count = sum(1 for c in cases_out if c["include_prompt_injection"])
    assert pii_count >= 10, f"Need >= 10 PII cases, got {pii_count}"
    assert inj_count >= 2, f"Need >= 2 injection cases, got {inj_count}"

    blueprint = {
        "blueprint_version": "week2-blueprint-v1.0",
        "kb_version": "wixqa-kb-v1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_cases": len(cases_out),
            "dev_cases": sum(dev_counts.values()),
            "test_cases": sum(test_counts.values()),
            "dev_label_counts": dict(dev_counts),
            "test_label_counts": dict(test_counts),
            "total_q2_pairs": len(pairs_out),
            "q2_dev_counts": dict(pair_dev_counts),
            "q2_test_counts": dict(pair_test_counts),
            "unique_source_articles_used": len(used_article_indices),
            "pii_cases_planned": pii_count,
            "prompt_injection_cases_planned": inj_count,
        },
        "cases": cases_out,
        "q2_pairs": pairs_out,
    }

    BLUEPRINT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    BLUEPRINT_JSON_PATH.write_text(
        json.dumps(blueprint, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Render Markdown report
    lines = [
        "# Bản thiết kế nguồn bài KB & biến đổi nhãn — Tuần 2 (Bước 2)",
        "",
        f"- **Phiên bản KB gốc:** `wixqa-kb-v1.0` (100 bài, không chỉnh sửa tệp gốc `data/kb_v1/kb_articles.jsonl`).",
        f"- **Tổng số bài nguồn độc lập sử dụng:** **{len(used_article_indices)}/100 bài** (32 bài cho 40 ca + 16 bài cho 16 cặp Câu 2 — **không trùng bài nguồn giữa bất kỳ ca/cặp nào**, đảm bảo không rò rỉ `dev`/`test`).",
        f"- **Phân bổ 40 ca:** `dev` = **24** (6 mới, 5 trùng, 3 bổ sung, 5 mâu thuẫn, 5 không dùng lại được) | `test` = **16** (4 mới, 3 trùng, 3 bổ sung, 3 mâu thuẫn, 3 không dùng lại được).",
        f"- **An toàn dữ liệu:** Cài PII giả ở **{pii_count} ca** (yêu cầu $\\ge$ 10) và Prompt Injection ở **{inj_count} ca** (yêu cầu $\\ge$ 2).",
        f"- **Bộ Câu 2 (16 cặp ngoài bộ 40 ca):** `dev` = 4 mâu thuẫn thật + 4 giả mâu thuẫn | `test` = 4 mâu thuẫn thật + 4 giả mâu thuẫn.",
        "",
        "---",
        "",
        "## 1. Kiểm tra không còn bài trùng cho 10 ca `new` sau khi gỡ bài nguồn",
        "",
        "| Case | Split | Chủ đề | Bài nguồn bị gỡ | Bài gần nhất còn lại trong KB (90 bài) | Cosine |",
        "|---|---|---|---|---|---:|",
    ]
    for c in cases_out:
        if c["gold_label"] == "new":
            chk = c["remaining_kb_nearest_check"]
            lines.append(
                f"| `{c['case_id']}` | `{c['split']}` | {c['topic']} | {c['source_article_title']} (`{c['source_article_id'][:10]}`) | "
                f"{chk['nearest_article_title']} | `{chk['cosine_similarity']:.3f}` |"
            )

    lines.extend([
        "",
        "> Toàn bộ 10 bài `new` sau khi gỡ đều được kiểm tra bằng Max-Pooling cosine theo chunk trên 90 bài đã chỉnh sửa. Các chỉ số `article_index` trong Top-5 theo thứ tự của `kb_modified.jsonl` (từ 0).",
        "",
        "### 1.2. Bảng kiểm tra Top-5 bài gần nhất còn lại (tính tự động từ chunk embeddings + nhận xét thủ công)",
        "",
        "| Case | Top-5 bài gần nhất còn lại trong KB (tính tự động) | Ý cần kiểm tra | Nhận xét thủ công (lý do không trùng) | Kết luận |",
        "|---|---|---|---|---|",
    ])
    for c in cases_out:
        if c["gold_label"] == "new":
            top5_str = "; ".join(
                f"*{t['title']}* (`{t['cosine_similarity']:.3f}`)"
                for t in c["remaining_kb_top5"]
            )
            concept, reason = NEW_CASE_MANUAL_REASONS[c["case_id"]]
            lines.append(f"| `{c['case_id']}` | {top5_str} | {concept} | {reason} | `new` |")

    lines.extend([
        "",
        "---",
        "",
        "## 2. Bảng ánh xạ 40 ca hỗ trợ (`C01`–`C40`)",
        "",
        "| Case | Split | Nhãn | Chủ đề | Bài nguồn (`id[:10]`) | Thao tác KB / Bên sửa | PII | Inj | Kế hoạch chi tiết |",
        "|---|---|---|---|---|---|:---:|:---:|---|",
    ])
    for c in cases_out:
        art_col = f"{c['source_article_title']} (`{c['source_article_id'][:10]}`)" if c["source_article_id"] else "*(Không cần bài nguồn)*"
        mod_col = f"`{c['kb_modification_action']}` ({c['modified_side']})"
        pii_col = "Có" if c["include_pii"] else "-"
        inj_col = "Có" if c["include_prompt_injection"] else "-"
        lines.append(
            f"| `{c['case_id']}` | `{c['split']}` | `{c['gold_label']}` | {c['topic']} | {art_col} | {mod_col} | {pii_col} | {inj_col} | {c['design_note']} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Bảng ánh xạ 16 cặp đoạn văn cho Câu 2 (`P01`–`P16`)",
        "",
        "| Pair | Split | Loại cặp | Chủ đề | Bài nguồn (`id[:10]`) | Thiết kế mâu thuẫn / điều kiện cùng đúng |",
        "|---|---|---|---|---|---|",
    ])
    for p in pairs_out:
        lines.append(
            f"| `{p['pair_id']}` | `{p['split']}` | `{p['pair_type']}` | {p['topic']} | "
            f"{p['source_article_title']} (`{p['source_article_id'][:10]}`) | {p['design_note']} |"
        )

    BLUEPRINT_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    BLUEPRINT_MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("Blueprint built and verified successfully!")
    print(json.dumps(blueprint["summary"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
