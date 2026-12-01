from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import date

from app.rules.models import CalcError

_G = 0.0076927


def chrono_age(dob: date, sample: date) -> float:
    return (sample - dob).days / 365.25


def bio_age(v: Mapping[str, float], age: float) -> float:
    try:
        crp = float(v["crp"])
        if crp <= 0:
            raise CalcError("CRP phải lớn hơn 0 để tính tuổi sinh học")
        xb = (-19.9067 - 0.0336 * v["albumin"] + 0.0095 * v["creatinine"]
              + 0.1953 * v["glucose"] + 0.0954 * math.log(crp / 10)
              - 0.0120 * v["lymph_pct"] + 0.0268 * v["mcv_fl"]
              + 0.3306 * v["rdw_pct"] + 0.00188 * v["alp_u_l"]
              + 0.0554 * v["wbc_10e3_ul"] + 0.0804 * age)
        m = 1 - math.exp(-math.exp(xb) * (math.exp(120 * _G) - 1) / _G)
        if m >= 1 or m <= 0:
            raise CalcError("Không tính được tuổi sinh học: giá trị nằm ngoài miền công thức")
        arg = -0.00553 * math.log(1 - m)
        if arg <= 0:
            raise CalcError("Không tính được tuổi sinh học: đối số logarit không hợp lệ")
        result = 141.50225 + math.log(arg) / 0.090165
        if result <= 0:
            raise CalcError("Không tính được tuổi sinh học: kết quả không dương")
        return result
    except (OverflowError, ValueError, ZeroDivisionError) as e:
        raise CalcError("Không tính được tuổi sinh học: lỗi số học") from e
