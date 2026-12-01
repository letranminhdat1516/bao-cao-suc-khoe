from __future__ import annotations

import csv
import io

from app.rules.models import FileError, RawRow
from app.rules.spec import REQUIRED_COLUMNS

_NO_DATA = "Tệp không có dòng dữ liệu nào."


def parse_csv_with_extras(data: bytes) -> tuple[list[RawRow], list[str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FileError("Tệp không ở mã UTF-8. Hãy lưu lại tệp CSV dạng UTF-8.") from None
    try:
        records = list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error:
        raise FileError("Tệp CSV không đọc được. Hãy kiểm tra lại định dạng.") from None

    if not any(c.strip() for rec in records for c in rec):
        raise FileError(_NO_DATA)
    header = [h.strip().lower() for h in records[0]]
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise FileError("Tệp thiếu cột: " + ", ".join(missing))
    extras = [h for h in header if h not in REQUIRED_COLUMNS]
    width = len(header)

    rows: list[RawRow] = []
    for line_no, rec in enumerate(records[1:], start=2):
        cells = [c.strip() for c in rec]
        if not any(cells):
            continue
        if len(cells) != width:
            rows.append(RawRow(line_no, {}, f"Dòng có {len(cells)} ô, cần {width}"))
            continue
        by_name = dict(zip(header, cells))
        rows.append(RawRow(line_no, {c: by_name[c] for c in REQUIRED_COLUMNS}))
    if not rows:
        raise FileError(_NO_DATA)
    return rows, extras


def parse_csv(data: bytes) -> list[RawRow]:
    return parse_csv_with_extras(data)[0]
