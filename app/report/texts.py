"""Lời văn báo cáo cho khách hàng (xưng Anh/Chị, không chẩn đoán)."""
from __future__ import annotations

EXPLANATIONS: dict[str, str] = {
    "albumin": "Một loại đạm trong máu, phản ánh tình trạng dinh dưỡng và chức năng gan.",
    "creatinine": "Chất thải từ cơ bắp, được thận lọc ra. Giúp theo dõi hoạt động của thận.",
    "glucose": "Lượng đường trong máu lúc lấy mẫu. Cho biết cơ thể đang dùng đường thế nào.",
    "crp": "Chất cho biết cơ thể có phản ứng viêm hay không.",
    "lymph_pct": "Tỷ lệ một loại bạch cầu giúp cơ thể phòng vệ.",
    "mcv_fl": "Kích thước trung bình của hồng cầu.",
    "rdw_pct": "Mức độ đồng đều về kích thước của các hồng cầu.",
    "alp_u_l": "Một loại men có ở gan và xương. Giúp theo dõi gan và xương.",
    "wbc_10e3_ul": "Số lượng bạch cầu, các tế bào bảo vệ cơ thể.",
}

BIO_AGE_LABEL = "Tuổi sinh học ước tính từ xét nghiệm máu"
DISCLAIMER = ("Báo cáo này là thông tin tham khảo, không phải chẩn đoán. "
              "Anh/Chị vui lòng trao đổi với bác sĩ để được tư vấn.")
NO_FLAGS_TEXT = ("Các chỉ số trong báo cáo không có điểm nào cần lưu ý thêm. "
                 "Anh/Chị tiếp tục khám định kỳ theo hẹn.")
BANNED_WORDS = ["phenoage", "trẻ hóa", "trẻ hoá", "đảo ngược tuổi",
                "chống lão hóa", "chống lão hoá", "anti-aging"]

REASSURE = "Đây là ước tính; bác sĩ sẽ cùng Anh/Chị xem các chỉ số cụ thể."


def _num(x: float) -> str:
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(str(x)).quantize(Decimal("0.1"), ROUND_HALF_UP)
    return str(q).replace(".", ",")


def diff_sentence(diff: float) -> str:
    """diff = tuổi sinh học trừ tuổi theo ngày sinh."""
    if abs(diff) < 0.05:
        return "Tuổi sinh học ước tính tương đương với tuổi theo ngày sinh của Anh/Chị."
    word = "thấp hơn" if diff < 0 else "cao hơn"
    s = (f"Tuổi sinh học ước tính {word} tuổi theo ngày sinh của Anh/Chị "
         f"khoảng {_num(abs(diff))} năm.")
    return s if diff < 0 else f"{s} {REASSURE}"
