from datetime import date

import pytest

from app.rules.models import CalcError
from app.rules.phenoage import bio_age, chrono_age

V1 = dict(albumin=44, creatinine=70, glucose=5.2, crp=1.2, lymph_pct=32, mcv_fl=90,
          rdw_pct=12.8, alp_u_l=70, wbc_10e3_ul=5.8)


def test_bgt001():
    age = chrono_age(date(1968, 4, 12), date(2026, 11, 20))
    assert round(age, 2) == 58.61
    assert abs(bio_age(V1, age) - 48.4) < 0.05


def test_bgt002_glucose112():
    v = dict(albumin=41, creatinine=1.1 * 88.42, glucose=112 / 18.016, crp=3.5,
             lymph_pct=25, mcv_fl=93, rdw_pct=13.9, alp_u_l=88, wbc_10e3_ul=7.1)
    age = chrono_age(date(1959, 9, 30), date(2026, 11, 21))
    assert round(age, 2) == 67.14
    assert abs(bio_age(v, age) - 70.4) < 0.05


def test_extreme_raises_calcerror():
    with pytest.raises(CalcError):
        bio_age({**V1, "glucose": 52}, 58.61)
