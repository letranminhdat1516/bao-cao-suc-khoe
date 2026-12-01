from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from app.rules.models import Issue, Measurement, RawRow, Severity
from app.rules.spec import INDICATORS, accepted_units, convert, normalize_unit

_NUM = re.compile(r"^\d+(\.\d+)?$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATE_LABELS = {"dob": "Ngày sinh", "sample_date": "Ngày lấy mẫu"}


def _fmt(d: Decimal) -> str:
    """Số kiểu Việt Nam: dấu phẩy, không số 0 thừa (chỉ để hiển thị)."""
    if d.as_tuple().exponent < -2:
        d = d.quantize(Decimal("0.01"))
    s = format(d.normalize(), "f")
    return s.replace(".", ",")


def _parse_date(raw: str, key: str, issues: list[Issue]) -> date | None:
    label = _DATE_LABELS[key]
    if not raw:
        issues.append(Issue(Severity.MISSING, "missing_value", key, f"Thiếu {label}"))
        return None
    try:
        if not _DATE.match(raw):
            raise ValueError
        return date.fromisoformat(raw)
    except ValueError:
        issues.append(Issue(Severity.INVALID, "date_invalid", key,
                            f"{label} '{raw}' không đúng dạng YYYY-MM-DD hoặc không có thật"))
        return None


def validate_row(row: RawRow, today: date) -> tuple[dict[str, Measurement], list[Issue]]:
    if row.shape_error:
        return {}, [Issue(Severity.INVALID, "row_shape", None, row.shape_error)]
    c = {k: (v or "").strip() for k, v in row.cells.items()}
    issues: list[Issue] = []

    if not c.get("client_code"):
        issues.append(Issue(Severity.INVALID, "code_missing", "client_code", "Thiếu mã khách hàng"))
    sex = c.get("sex", "")
    if sex not in ("F", "M"):
        issues.append(Issue(Severity.INVALID, "sex_invalid", "sex",
                            f"Giới tính '{sex}' không hợp lệ, chỉ nhận F hoặc M"))

    dob = _parse_date(c.get("dob", ""), "dob", issues)
    sample = _parse_date(c.get("sample_date", ""), "sample_date", issues)
    if sample is not None:
        if dob is not None and sample < dob:
            issues.append(Issue(Severity.INVALID, "sample_before_dob", "sample_date",
                                "Ngày lấy mẫu sớm hơn Ngày sinh"))
        if sample > today:
            issues.append(Issue(Severity.INVALID, "sample_in_future", "sample_date",
                                "Ngày lấy mẫu nằm trong tương lai"))

    measurements: dict[str, Measurement] = {}
    for ind in INDICATORS:
        raw = c.get(ind.key, "")
        if not raw:
            issues.append(Issue(Severity.MISSING, "missing_value", ind.key, f"Thiếu {ind.label}"))
            continue
        if not _NUM.match(raw):
            issues.append(Issue(Severity.INVALID, "not_a_number", ind.key,
                                f"{ind.label} có giá trị '{raw}', không phải số đo cụ thể"))
            continue
        raw_unit = ""
        if ind.unit_col is not None:
            raw_unit = c.get(ind.unit_col, "")
            if not raw_unit:
                issues.append(Issue(Severity.INVALID, "unit_missing", ind.unit_col,
                                    f"{ind.label}: thiếu đơn vị"))
                continue
            if normalize_unit(raw_unit) not in accepted_units(ind):
                issues.append(Issue(Severity.INVALID, "unit_unknown", ind.unit_col,
                                    f"{ind.label}: đơn vị '{raw_unit}' không được nhận"))
                continue
        orig = Decimal(raw)
        value = convert(ind, orig, raw_unit or None)
        if not (ind.low <= value <= ind.high):
            shown = f"{_fmt(value)} {ind.unit}"
            if value != orig:
                shown += f" (gốc {_fmt(orig)} {raw_unit})"
            issues.append(Issue(Severity.INVALID, "out_of_range", ind.key,
                                f"{ind.label} {shown} ngoài miền hợp lý {_fmt(ind.low)}–{_fmt(ind.high)}"))
            continue
        measurements[ind.key] = Measurement(ind.key, raw, raw_unit, value, ind.unit)
    return measurements, issues
