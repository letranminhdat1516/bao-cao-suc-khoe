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
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        records: list[tuple[int, list[str]]] = []
        prev_end = 0
        for rec in reader:
            records.append((prev_end + 1, rec))
            prev_end = reader.line_num
    except csv.Error:
        raise FileError("Tệp CSV không đọc được. Hãy kiểm tra lại định dạng.") from None

    if not any(c.strip() for _, rec in records for c in rec):
        raise FileError(_NO_DATA)
    while records and not any(c.strip() for c in records[0][1]):
        records.pop(0)
    header = [h.strip().lower() for h in records[0][1]]
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise FileError("Tệp thiếu cột: " + ", ".join(missing))
    dup_required = [c for c in REQUIRED_COLUMNS if header.count(c) > 1]
    if dup_required:
        raise FileError("Tệp có cột trùng tên: " + ", ".join(dup_required))
    extras = list(dict.fromkeys(h for h in header if h not in REQUIRED_COLUMNS))
    width = len(header)

    rows: list[RawRow] = []
    for line_no, rec in records[1:]:
        cells = [c.strip() for c in rec]
        if not any(cells):
            continue
        if len(cells) != width:
            rows.append(RawRow(line_no, {"client_code": rec[0].strip()} if rec else {},
                              f"Dòng có {len(cells)} ô, cần {width}"))
            continue
        by_name = dict(zip(header, cells))
        rows.append(RawRow(line_no, {c: by_name[c] for c in REQUIRED_COLUMNS}))
    if not rows:
        raise FileError(_NO_DATA)
    return rows, extras


def parse_csv(data: bytes) -> list[RawRow]:
    return parse_csv_with_extras(data)[0]
