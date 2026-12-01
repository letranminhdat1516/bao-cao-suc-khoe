from __future__ import annotations

import csv
import io

from app.rules.models import FileError, RawRow
from app.rules.spec import REQUIRED_COLUMNS

_NO_DATA = "Tệp không có dòng dữ liệu nào."


NOT_CSV = "Tệp này không phải tệp CSV kết quả xét nghiệm"
_PICK_RIGHT_FILE = "Hãy chọn đúng tệp .csv do phòng xét nghiệm gửi về."
_MAGIC = [
    (b"%PDF", "tệp PDF"),
    (b"PK\x03\x04", "tệp Excel, Word hoặc tệp nén"),
    (b"\xd0\xcf\x11\xe0", "tệp Excel hoặc Word đời cũ"),
    (b"\x89PNG", "ảnh"),
    (b"\xff\xd8\xff", "ảnh"),
    (b"GIF8", "ảnh"),
]


def reject_non_csv(data: bytes) -> None:
    """Raise FileError naming the problem when the bytes are clearly not a CSV (PDF, Excel, image, UTF-16...).

    Only looks at the first bytes, so callers can run it before any size check."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise FileError("Tệp CSV đang lưu ở mã UTF-16. Hãy lưu lại tệp dạng CSV UTF-8 rồi nhập lại.")
    for magic, kind in _MAGIC:
        if data.startswith(magic):
            raise FileError(f"{NOT_CSV} (có vẻ là {kind}). {_PICK_RIGHT_FILE}")
    if b"\x00" in data[:4096]:
        raise FileError(f"{NOT_CSV}. {_PICK_RIGHT_FILE}")


def parse_csv_with_extras(data: bytes) -> tuple[list[RawRow], list[str]]:
    reject_non_csv(data)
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
    if len(missing) > len(REQUIRED_COLUMNS) // 2:
        # Most columns absent: this is another file, not a lab file with a few columns dropped.
        raise FileError(f"{NOT_CSV}: không có các cột như mã khách, ngày lấy mẫu, albumin. {_PICK_RIGHT_FILE}")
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
