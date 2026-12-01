from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal as D


@dataclass(frozen=True)
class Indicator:
    key: str
    label: str
    unit: str  # đơn vị chuẩn
    unit_col: str | None
    accepted: dict[str, D]  # đơn vị đã normalize -> hệ số nhân (chỉ hệ số chính xác)
    low: D
    high: D
    flag_op: str | None = None  # "lt" | "ge" | "gt"
    flag_at: D | None = None
    flag_message: str | None = None
    # đơn vị đã normalize -> số chia (ưu tiên hơn hệ số nhân, tránh sai số 1/x)
    divisors: dict[str, D] = field(default_factory=dict)


INDICATORS: list[Indicator] = [
    Indicator("albumin", "Albumin", "g/L", "albumin_unit",
              {"g/l": D(1), "g/dl": D(10)}, D("20"), D("60"),
              "lt", D("35"), "Albumin thấp, nên trao đổi với bác sĩ"),
    Indicator("creatinine", "Creatinine", "µmol/L", "creatinine_unit",
              {"umol/l": D(1), "mg/dl": D("88.42")}, D("20"), D("1000")),
    Indicator("glucose", "Glucose", "mmol/L", "glucose_unit",
              {"mmol/l": D(1)}, D("2"), D("30"),
              "ge", D("7.0"), "Đường huyết cao, nên trao đổi với bác sĩ điều trị",
              divisors={"mg/dl": D("18.016")}),
    Indicator("crp", "CRP", "mg/L", "crp_unit",
              {"mg/l": D(1), "mg/dl": D(10)}, D("0.1"), D("300"),
              "gt", D("5"), "Chỉ số viêm tăng, nên đo lại sau 2–4 tuần"),
    Indicator("lymph_pct", "Lympho", "%", None, {}, D("1"), D("80")),
    Indicator("mcv_fl", "MCV", "fL", None, {}, D("50"), D("130")),
    Indicator("rdw_pct", "RDW", "%", None, {}, D("9"), D("30"),
              "ge", D("14.5"), "Bác sĩ nên xem lại công thức máu"),
    Indicator("alp_u_l", "ALP", "U/L", None, {}, D("10"), D("1000")),
    Indicator("wbc_10e3_ul", "Bạch cầu", "10³/µL", None, {}, D("1"), D("50")),
]

INDICATOR_BY_KEY: dict[str, Indicator] = {i.key: i for i in INDICATORS}

IDENTITY_COLUMNS = ["client_code", "full_name", "phone", "dob", "sex", "sample_date"]

REQUIRED_COLUMNS: list[str] = IDENTITY_COLUMNS + [
    c for i in INDICATORS for c in (i.key, i.unit_col) if c
]


def normalize_unit(u: str) -> str:
    return u.strip().lower().replace("µ", "u").replace("μ", "u")


def accepted_units(ind: Indicator) -> set[str]:
    """Mọi đơn vị (đã normalize) mà convert() chấp nhận cho chỉ số này."""
    return set(ind.accepted) | set(ind.divisors)


def convert(ind: Indicator, value: D, unit: str | None) -> D:
    """Đường quy đổi DUY NHẤT về đơn vị chuẩn (đừng tự nhân/chia ở nơi khác).

    Chỉ số không có cột đơn vị: trả nguyên giá trị.
    Raise ValueError nếu chỉ số có cột đơn vị mà unit rỗng/None,
    KeyError nếu đơn vị không được chấp nhận.
    """
    if ind.unit_col is None:
        return value
    if unit is None or not unit.strip():
        raise ValueError(f"thiếu đơn vị cho {ind.key}")
    u = normalize_unit(unit)
    if u in ind.divisors:
        return value / ind.divisors[u]
    return value * ind.accepted[u]
