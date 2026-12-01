from decimal import Decimal as D

from app.rules.flags import evaluate_flags
from app.rules.spec import INDICATOR_BY_KEY, convert


def keys(values):
    return {f.key for f in evaluate_flags({k: D(str(v)) for k, v in values.items()})}


def test_bgt004_three_flags():
    v = dict(albumin=39, creatinine=115, glucose=7.8, crp=8.0, lymph_pct=20, mcv_fl=96,
             rdw_pct=14.6, alp_u_l=104, wbc_10e3_ul=8.4)
    assert keys(v) == {"glucose", "crp", "rdw_pct"}


def test_flag_boundaries():
    assert keys({"albumin": 35}) == set()
    assert keys({"albumin": 34.9}) == {"albumin"}
    assert keys({"glucose": 7}) == {"glucose"}
    assert keys({"glucose": 6.99}) == set()
    assert keys({"crp": 5}) == set()
    assert keys({"crp": 5.01}) == {"crp"}
    assert keys({"rdw_pct": 14.5}) == {"rdw_pct"}
    assert keys({"rdw_pct": 14.4}) == set()


def test_flags_on_converted_decimal():
    g = convert(INDICATOR_BY_KEY["glucose"], D("126.112"), "mg/dl")
    assert [f.key for f in evaluate_flags({"glucose": g})] == ["glucose"]
    c = convert(INDICATOR_BY_KEY["crp"], D("0.5"), "mg/dl")
    assert evaluate_flags({"crp": c}) == []
    assert [f.key for f in evaluate_flags({"rdw_pct": D("0.145") * 100})] == ["rdw_pct"]
