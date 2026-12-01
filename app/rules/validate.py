from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, InvalidOperation

from app.rules.models import Issue, Measurement, RawRow, Severity
from app.rules.spec import INDICATORS, accepted_units, convert, normalize_unit

_NUM = re.compile(r"^[0-9]+(\.[0-9]+)?$")
_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_DATE_LABELS = {"dob": "Ngày sinh", "sample_date": "Ngày lấy mẫu"}


def _fmt(d: Decimal) -> str:
    """Số kiểu Việt Nam: dấu phẩy, không số 0 thừa (chỉ để hiển thị)."""
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


def _fmt_outside(value: Decimal, low: Decimal, high: Decimal) -> str:
    """Hiển thị giá trị đã quy đổi, làm tròn LỆCH RA XA miền để không tự mâu thuẫn."""
    rounding = ROUND_FLOOR if value < low else ROUND_CEILING
    for places in range(2, 30):
        shown = value.quantize(Decimal(1).scaleb(-places), rounding=rounding)
        if shown < low or shown > high:
            return _fmt(shown)
    return _fmt(value)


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
    if not c.get("full_name"):
        issues.append(Issue(Severity.MISSING, "missing_value", "full_name", "Thiếu Họ tên"))
    sex = c.get("sex", "")
    if not sex:
        issues.append(Issue(Severity.MISSING, "missing_value", "sex", "Thiếu Giới tính"))
    elif sex not in ("F", "M"):
        issues.append(Issue(Severity.INVALID, "sex_invalid", "sex",
                            f"Giới tính '{sex}' không hợp lệ (chỉ nhận F hoặc M)"))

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
            if ind.unit_col is not None:
                bad_unit = c.get(ind.unit_col, "")
                if bad_unit and normalize_unit(bad_unit) not in accepted_units(ind):
                    issues.append(Issue(Severity.INVALID, "unit_unknown", ind.unit_col,
                                        f"{ind.label}: đơn vị '{bad_unit}' không được nhận"))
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
            if ind.unit_col is not None and normalize_unit(raw_unit) != normalize_unit(ind.unit):
                try:
                    conv = _fmt_outside(value, ind.low, ind.high)
                except InvalidOperation:
                    conv = None
                orig = f"{raw.replace('.', ',')} {raw_unit}"
                shown = f"{conv} {ind.unit} (gốc {orig})" if conv is not None else orig
            else:
                shown = f"{raw.replace('.', ',')} {ind.unit}".rstrip()
            issues.append(Issue(Severity.INVALID, "out_of_range", ind.key,
                                f"{ind.label} {shown} ngoài miền hợp lý {_fmt(ind.low)}–{_fmt(ind.high)}"))
            continue
        measurements[ind.key] = Measurement(ind.key, raw, raw_unit, value, ind.unit)
    return measurements, issues
