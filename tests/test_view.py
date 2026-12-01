import unicodedata
from datetime import date
from decimal import Decimal

import pytest

from app.report import texts
from app.report.texts import BANNED_WORDS, NO_FLAGS_TEXT, diff_sentence
from app.report.fmt import fmt
from app.report.view import build_report_view
from app.rules.models import Flag, Measurement, Record, Status
from app.rules.spec import INDICATORS

STD = {"albumin": "44", "creatinine": "70", "glucose": "5.2", "crp": "1.2",
       "lymph_pct": "32", "mcv_fl": "90", "rdw_pct": "12.8", "alp_u_l": "70",
       "wbc_10e3_ul": "5.8"}


def make_rec(status=Status.READY, flags=None):
    ms = {i.key: Measurement(i.key, STD[i.key], i.unit, Decimal(STD[i.key]), i.unit)
          for i in INDICATORS}
    return Record("BGT-001", "2026-11-20", "Trần Thị Mẫu", "+84-000-000-001",
                  "1968-04-12", "F", [2], ms, [], status,
                  chrono_age=(date(2026, 11, 20) - date(1968, 4, 12)).days / 365.25,
                  bio_age=48.389, flags=flags or [])


def test_view_bgt001_numbers():
    v = build_report_view(make_rec())
    assert v.bio_text == "48,4" and v.chrono_text == "58,6"
    assert v.diff_text == "10,2"
    assert v.sample_date_text == "20/11/2026"
    assert [r.label for r in v.rows] == [i.label for i in INDICATORS]
    assert [r.unit for r in v.rows] == [i.unit for i in INDICATORS]
    assert v.rows[2].value_text == "5,2" and v.rows[0].value_text == "44"
    assert v.rows[6].value_text == "12,8"
    assert 48 < v.bar_bio_pct < 49 and 58 < v.bar_chrono_pct < 59
    assert "thấp hơn" in v.diff_sentence


def test_fmt():
    assert fmt(97.262, 2) == "97,26" and fmt(Decimal("0.25"), 1) == "0,3"
    assert fmt(48.389, 1) == "48,4"


def test_talk_points_from_flags_or_neutral():
    assert build_report_view(make_rec()).talk_points == [NO_FLAGS_TEXT]
    f = [Flag("rdw_pct", "Bác sĩ nên xem lại công thức máu")]
    assert build_report_view(make_rec(flags=f)).talk_points == [f[0].message]


def test_all_texts_free_of_banned_words():
    strings = [v for v in vars(texts).values() if isinstance(v, str)]
    strings += list(texts.EXPLANATIONS.values())
    strings += [diff_sentence(15), diff_sentence(-15), diff_sentence(0)]
    low = unicodedata.normalize("NFC", " ".join(strings)).lower()
    for w in BANNED_WORDS:
        assert unicodedata.normalize("NFC", w).lower() not in low
    assert len(texts.EXPLANATIONS) == 9
    assert set(texts.EXPLANATIONS) == {i.key for i in INDICATORS}


def test_not_ready_raises():
    with pytest.raises(ValueError):
        build_report_view(make_rec(status=Status.CHECK))


def test_explanations_plain():
    for t in texts.EXPLANATIONS.values():
        assert not any(c.isdigit() for c in t)
        assert "bệnh" not in t.lower() and "chẩn đoán" not in t.lower()


def test_diff_sentence_caveat_all_branches():
    for d in (-10.2, 0.0, 5.0):
        assert "Đây chỉ là ước tính để tham khảo." in diff_sentence(d)
        assert "bác sĩ sẽ" not in diff_sentence(d)
    assert "gần bằng" in diff_sentence(0.04) and "gần bằng" in diff_sentence(-0.04)
    assert "cao hơn" in diff_sentence(0.05) and "thấp hơn" in diff_sentence(-0.06)
    assert "bác sĩ" in diff_sentence(5.0)


def test_equal_by_displayed_values():
    rec = make_rec()
    rec.chrono_age, rec.bio_age = 50.04, 49.96  # hiển thị 50,0 và 50,0
    v = build_report_view(rec)
    assert v.diff_text == "0,0" and "gần bằng" in v.diff_sentence
    rec.chrono_age, rec.bio_age = 50.04, 49.94  # 50,0 và 49,9
    assert build_report_view(rec).diff_text == "0,1"


def test_fmt_edges():
    assert fmt(Decimal("5.20"), 1) == "5,2" and fmt(100, 2) == "100,00"
    assert fmt(0.05, 1) == "0,1" and fmt(100, 0) == "100"
