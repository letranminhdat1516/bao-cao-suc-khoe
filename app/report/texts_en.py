"""English wording for the client report (bilingual bonus). Same rules: no diagnosis, no formula name,
no banned words, plain sentences for readers over 50."""
from __future__ import annotations

from app.report.fmt import fmt

EXPLANATIONS: dict[str, str] = {
    "albumin": "A protein in the blood. It partly reflects nutrition and liver health.",
    "creatinine": "A waste product from muscles, filtered by the kidneys. Helps follow kidney function.",
    "glucose": "Blood sugar after fasting. Shows how the body handles sugar.",
    "crp": "Rises when the body has inflammation. Helps follow general inflammation.",
    "lymph_pct": "Share of lymphocytes among white blood cells, a group of cells that defend the body.",
    "mcv_fl": "Average size of red blood cells.",
    "rdw_pct": "How even the size of red blood cells is.",
    "alp_u_l": "An enzyme found in the liver and bones. Helps follow liver and bone health.",
    "wbc_10e3_ul": "Number of white blood cells, the cells that protect the body.",
}
LABELS = {"albumin": "Albumin", "creatinine": "Creatinine", "glucose": "Glucose", "crp": "CRP",
          "lymph_pct": "Lymphocytes", "mcv_fl": "MCV", "rdw_pct": "RDW", "alp_u_l": "ALP",
          "wbc_10e3_ul": "White blood cells"}
FLAGS = {
    "albumin": "Albumin is low, please talk to your doctor",
    "glucose": "Blood sugar is high, please talk to your treating doctor",
    "crp": "Inflammation marker is raised, re-test in 2–4 weeks",
    "rdw_pct": "Your doctor should review your blood count",
}
BIO_AGE_LABEL = "Biological age estimated from blood tests"
DISCLAIMER = ("This report is for reference only and is not a diagnosis. "
              "Please talk to your doctor for advice.")
NO_FLAGS_TEXT = ("Nothing in this report needs special attention. "
                 "Keep up your regular check-ups and ask your doctor if you have questions.")
CAVEAT = "This is an estimate for reference only."


def diff_sentence(diff: float) -> str:
    if abs(diff) < 0.05:
        return f"Your estimated biological age is about the same as your calendar age. {CAVEAT}"
    x = fmt(abs(diff), 1).replace(",", ".")
    if diff < 0:
        return f"Your estimated biological age is about {x} years below your calendar age. {CAVEAT}"
    return (f"Your estimated biological age is about {x} years above your calendar age. {CAVEAT} "
            "You may want to talk it over with your doctor.")


UI = {
    "vi": {"title": "Báo cáo sức khỏe", "name": "Họ tên", "code": "Mã khách", "date": "Ngày lấy mẫu",
           "chrono": "Tuổi theo năm sinh", "years": "tuổi", "scale_end": "100 tuổi", "col_test": "Chỉ số",
           "col_result": "Kết quả", "col_unit": "Đơn vị", "col_meaning": "Ý nghĩa",
           "units_note": "Kết quả đã được quy đổi về đơn vị chuẩn.", "talk": "Điều nên trao đổi với bác sĩ",
           "talk_note": "Mục này lấy từ các chỉ số vượt ngưỡng tham khảo trong bảng trên.",
           "print": "In báo cáo", "back": "Danh sách khách", "other_lang": "English", "other_code": "en",
           "lower": "Thấp hơn {x} năm.", "higher": "Cao hơn {x} năm.", "same": "Gần bằng tuổi theo năm sinh.",
           "ai_title": "Lời nhắn", "ai_note": "Đoạn này do AI viết trên máy phòng khám và đã được kiểm số liệu."},
    "en": {"title": "Health report", "name": "Name", "code": "Client code", "date": "Sample date",
           "chrono": "Calendar age", "years": "years", "scale_end": "100 years", "col_test": "Test",
           "col_result": "Result", "col_unit": "Unit", "col_meaning": "What it means",
           "units_note": "Results are converted to standard units.", "talk": "Things to discuss with your doctor",
           "talk_note": "Taken from the results above the reference thresholds.",
           "print": "Print report", "back": "Client list", "other_lang": "Tiếng Việt", "other_code": "vi",
           "lower": "{x} years lower.", "higher": "{x} years higher.", "same": "About the same as calendar age.",
           "ai_title": "Note", "ai_note": "Written by AI on the clinic's computer and checked against the data."},
}
