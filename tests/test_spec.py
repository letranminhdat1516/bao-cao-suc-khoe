from decimal import Decimal as D

import pytest

from app.rules.spec import (
    IDENTITY_COLUMNS,
    INDICATOR_BY_KEY,
    INDICATORS,
    REQUIRED_COLUMNS,
    convert,
    normalize_unit,
)
from tests.helpers import BASE_ROW, make_csv

KEYS = ["albumin", "creatinine", "glucose", "crp", "lymph_pct", "mcv_fl",
        "rdw_pct", "alp_u_l", "wbc_10e3_ul"]


def test_nine_indicators_in_order():
    assert [i.key for i in INDICATORS] == KEYS
    assert set(INDICATOR_BY_KEY) == set(KEYS)


def test_columns():
    assert len(REQUIRED_COLUMNS) == 19
    assert REQUIRED_COLUMNS[:6] == IDENTITY_COLUMNS
    assert list(BASE_ROW) == REQUIRED_COLUMNS


def test_normalize_unit():
    assert normalize_unit(" μmol/L ") == normalize_unit("µmol/l") == normalize_unit("UMOL/L") == "umol/l"


def test_convert_exact():
    b = INDICATOR_BY_KEY
    assert convert(b["glucose"], D("126.112"), "mg/dl") == D(7)
    assert convert(b["crp"], D("0.4"), "mg/dl") == D("4.0")
    assert convert(b["creatinine"], D("1.1"), "mg/dl") == D("97.262")
    assert convert(b["albumin"], D("4.1"), "g/dl") == D(41)


def test_convert_standard_unit_and_no_unit_column():
    b = INDICATOR_BY_KEY
    assert convert(b["albumin"], D("44"), "g/l") == D(44)
    assert convert(b["creatinine"], D("70"), "µmol/L") == D(70)
    assert convert(b["mcv_fl"], D("90"), None) == D(90)
    assert b["mcv_fl"].unit_col is None and b["mcv_fl"].accepted == {}


def test_convert_unknown_unit_raises():
    with pytest.raises(KeyError):
        convert(INDICATOR_BY_KEY["albumin"], D(4), "kg")


@pytest.mark.parametrize("key,low,high,op,at,msg", [
    ("albumin", "20", "60", "lt", "35", "Albumin thấp, nên trao đổi với bác sĩ"),
    ("creatinine", "20", "1000", None, None, None),
    ("glucose", "2", "30", "ge", "7.0", "Đường huyết cao, nên trao đổi với bác sĩ điều trị"),
    ("crp", "0.1", "300", "gt", "5", "Chỉ số viêm tăng, nên đo lại sau 2–4 tuần"),
    ("lymph_pct", "1", "80", None, None, None),
    ("mcv_fl", "50", "130", None, None, None),
    ("rdw_pct", "9", "30", "ge", "14.5", "Bác sĩ nên xem lại công thức máu"),
    ("alp_u_l", "10", "1000", None, None, None),
    ("wbc_10e3_ul", "1", "50", None, None, None),
])
def test_ranges_and_flags_match_brief(key, low, high, op, at, msg):
    i = INDICATOR_BY_KEY[key]
    assert (i.low, i.high) == (D(low), D(high))
    assert i.flag_op == op
    assert i.flag_at == (D(at) if at else None)
    assert i.flag_message == msg


def test_units_and_labels():
    assert [i.unit for i in INDICATORS] == ["g/L", "µmol/L", "mmol/L", "mg/L", "%", "fL", "%", "U/L", "10³/µL"]
    assert [i.label for i in INDICATORS] == ["Albumin", "Creatinine", "Glucose", "CRP", "Lympho", "MCV", "RDW", "ALP", "Bạch cầu"]


def test_make_csv_roundtrip():
    data = make_csv([BASE_ROW], bom=True, crlf=True)
    assert data.startswith(b"\xef\xbb\xbfclient_code,")
    assert b"\r\n" in data
    assert BASE_ROW["client_code"] == "BGT-001"
