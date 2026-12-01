"""Lời văn báo cáo cho khách hàng (xưng Anh/Chị, không chẩn đoán)."""
from __future__ import annotations

from app.report.fmt import fmt

EXPLANATIONS: dict[str, str] = {
    "albumin": "Một loại đạm trong máu. Cho biết phần nào tình trạng dinh dưỡng và gan.",
    "creatinine": "Chất thải từ cơ bắp, được thận lọc ra. Giúp theo dõi hoạt động của thận.",
    "glucose": "Lượng đường trong máu lúc đói. Cho biết cơ thể xử lý đường ra sao.",
    "crp": "Chất trong máu tăng lên khi cơ thể có phản ứng viêm. Giúp theo dõi mức viêm chung.",
    "lymph_pct": "Tỷ lệ bạch cầu lympho trong các bạch cầu. Đây là nhóm tế bào giúp cơ thể phòng vệ.",
    "mcv_fl": "Kích thước trung bình của hồng cầu.",
    "rdw_pct": "Mức độ đồng đều về kích thước của các hồng cầu.",
    "alp_u_l": "Một loại men có ở gan và xương. Giúp theo dõi gan và xương.",
    "wbc_10e3_ul": "Số lượng bạch cầu trong máu. Đây là các tế bào giúp bảo vệ cơ thể.",
}

BIO_AGE_LABEL = "Tuổi sinh học ước tính từ xét nghiệm máu"
DISCLAIMER = ("Báo cáo này là thông tin tham khảo, không phải chẩn đoán. "
              "Anh/Chị vui lòng trao đổi với bác sĩ để được tư vấn.")
NO_FLAGS_TEXT = ("Báo cáo này chưa có chỉ số nào cần nhắc riêng. "
                 "Anh/Chị nên tiếp tục khám sức khỏe định kỳ và hỏi bác sĩ nếu có thắc mắc.")
BANNED_WORDS = ["phenoage", "trẻ hóa", "trẻ hoá", "đảo ngược tuổi",
                "chống lão hóa", "chống lão hoá", "anti-aging"]

CAVEAT = "Đây chỉ là ước tính để tham khảo."


def diff_sentence(diff: float) -> str:
    """diff = tuổi sinh học trừ tuổi theo năm sinh (theo số đã hiển thị)."""
    if abs(diff) < 0.05:
        return (f"Tuổi sinh học ước tính của Anh/Chị gần bằng tuổi theo năm sinh. {CAVEAT}")
    x = fmt(abs(diff), 1)
    if diff < 0:
        return (f"Tuổi sinh học ước tính của Anh/Chị thấp hơn tuổi theo năm sinh "
                f"khoảng {x} năm. {CAVEAT}")
    return (f"Tuổi sinh học ước tính của Anh/Chị cao hơn tuổi theo năm sinh "
            f"khoảng {x} năm. {CAVEAT} Anh/Chị có thể trao đổi thêm với bác sĩ.")
