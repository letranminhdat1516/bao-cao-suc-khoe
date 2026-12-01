import csv
import io
from pathlib import Path

import pytest

from app.rules.models import FileError
from app.rules.parse import parse_csv, parse_csv_with_extras
from app.rules.spec import REQUIRED_COLUMNS
from tests.helpers import BASE_ROW, make_csv

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "lab_batch.csv"


def test_sample_file_8_rows():
    rows = parse_csv(SAMPLE.read_bytes())
    assert len(rows) == 8
    assert [r.line_no for r in rows] == list(range(2, 10))
    assert all(r.shape_error is None for r in rows)
    assert rows[0].cells["client_code"] == "BGT-001"
    assert set(rows[0].cells) == set(REQUIRED_COLUMNS)


def test_bom_crlf_whitespace_same_as_clean():
    clean = parse_csv(make_csv([BASE_ROW]))
    spaced = {k: f"  {v} " for k, v in BASE_ROW.items()}
    dirty = parse_csv(make_csv([spaced], bom=True, crlf=True))
    assert [r.cells for r in dirty] == [r.cells for r in clean]


def test_header_case_space_and_order():
    cols = list(reversed(REQUIRED_COLUMNS))
    header = ",".join(f" {c.upper()} " for c in cols)
    line = ",".join(BASE_ROW[c] for c in cols)
    rows = parse_csv((header + "\n" + line + "\n").encode())
    assert rows[0].cells == BASE_ROW


def test_missing_column_message():
    cols = [c for c in REQUIRED_COLUMNS if c != "rdw_pct"]
    data = (",".join(cols) + "\n" + ",".join(BASE_ROW[c] for c in cols) + "\n").encode()
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert "rdw_pct" in str(e.value)
    assert str(e.value).startswith("Tệp thiếu cột: ")


def test_not_utf8():
    data = make_csv([BASE_ROW]).replace("Trần".encode(), "Tr\u00e2\u0300n".encode("cp1258"))
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert "UTF-8" in str(e.value)


def test_empty_and_header_only():
    for data in (b"", make_csv([]), b"\n\n"):
        with pytest.raises(FileError) as e:
            parse_csv(data)
        assert str(e.value) == "Tệp không có dòng dữ liệu nào."


def test_blank_lines_skipped():
    text = make_csv([BASE_ROW]).decode()
    header, row = text.strip().split("\n")
    data = f"{header}\n\n{row}\n \n,,,\n{row}\n".encode()
    rows = parse_csv(data)
    assert [r.line_no for r in rows] == [3, 6]


def test_blank_lines_only_after_header_is_empty():
    header = ",".join(REQUIRED_COLUMNS)
    with pytest.raises(FileError):
        parse_csv(f"{header}\n\n,,,\n".encode())


def test_short_row_shape_error():
    header = ",".join(REQUIRED_COLUMNS)
    data = f"{header}\na,b,c\n".encode()
    rows = parse_csv(data)
    assert rows[0].line_no == 2
    assert rows[0].shape_error == "Dòng có 3 ô, cần 19"


def test_long_row_shape_error():
    header = ",".join(REQUIRED_COLUMNS)
    data = f"{header}\n{','.join(['x'] * 20)}\n".encode()
    assert parse_csv(data)[0].shape_error == "Dòng có 20 ô, cần 19"


def test_extra_column_reported():
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(REQUIRED_COLUMNS + ["Ghi chu"])
    w.writerow([BASE_ROW[c] for c in REQUIRED_COLUMNS] + ["hi"])
    rows, extras = parse_csv_with_extras(buf.getvalue().encode())
    assert extras == ["ghi chu"]
    assert "ghi chu" not in rows[0].cells
    assert rows[0].cells == BASE_ROW
    assert rows[0].shape_error is None


def test_multiline_quoted_cell_keeps_physical_line_numbers():
    header = ",".join(REQUIRED_COLUMNS)
    r1 = dict(BASE_ROW, full_name="Trần\nThị")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=REQUIRED_COLUMNS, lineterminator="\n")
    w.writerow(r1)
    w.writerow(BASE_ROW)
    data = (header + "\n" + buf.getvalue()).encode()
    rows = parse_csv(data)
    assert [r.line_no for r in rows] == [2, 4]


def test_duplicate_required_column_rejected():
    header = ",".join(REQUIRED_COLUMNS + ["Albumin"])
    data = (header + "\n" + ",".join([BASE_ROW[c] for c in REQUIRED_COLUMNS] + ["1"]) + "\n").encode()
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert str(e.value) == "Tệp có cột trùng tên: albumin"


def test_duplicate_extra_column_listed_once():
    header = ",".join(REQUIRED_COLUMNS + ["note", "NOTE"])
    data = (header + "\n" + ",".join([BASE_ROW[c] for c in REQUIRED_COLUMNS] + ["a", "b"]) + "\n").encode()
    rows, extras = parse_csv_with_extras(data)
    assert extras == ["note"]
    assert rows[0].cells == BASE_ROW


def test_shape_error_row_keeps_first_cell():
    header = ",".join(REQUIRED_COLUMNS)
    rows = parse_csv(f"{header}\n BGT-009 ,b,c\n".encode())
    assert rows[0].shape_error and rows[0].cells == {"client_code": "BGT-009"}


def test_leading_blank_lines_before_header_skipped():
    text = make_csv([BASE_ROW]).decode()
    rows = parse_csv(("\n \n" + text).encode())
    assert len(rows) == 1 and rows[0].line_no == 4 and rows[0].shape_error is None


# --- Wrong file chosen: the message must say "not a CSV", not blame the encoding ---

NOT_CSV_MSG = "Tệp này không phải tệp CSV kết quả xét nghiệm"


@pytest.mark.parametrize("kind, data", [
    ("PDF", b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n"),
    ("Excel/Word (zip)", b"PK\x03\x04\x14\x00\x06\x00" + b"\x00" * 40),
    ("PNG", b"\x89PNG\r\n\x1a\n" + b"\x00" * 40),
    ("JPEG", b"\xff\xd8\xff\xe0" + b"\x00" * 40),
    ("binary with NUL bytes", b"abc\x00\x01\x02def"),
])
def test_binary_file_says_not_csv(kind, data):
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert str(e.value).startswith(NOT_CSV_MSG), kind
    assert "UTF-8" not in str(e.value), kind


def test_cp1258_text_csv_still_says_utf8():
    # a real CSV saved in the wrong encoding keeps the actionable UTF-8 message
    data = make_csv([BASE_ROW]).replace("Trần".encode(), "Trần".encode("cp1258"))
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert "UTF-8" in str(e.value)


def test_unrelated_csv_says_wrong_file_not_19_columns():
    for data in (b"a,b,c\n1,2,3\n", b"hello world\nthis is not csv\n"):
        with pytest.raises(FileError) as e:
            parse_csv(data)
        msg = str(e.value)
        assert msg.startswith(NOT_CSV_MSG)
        assert "client_code" not in msg  # no wall of technical column names


def test_utf16_csv_says_save_as_utf8():
    # Excel "Unicode Text" export: a real lab CSV in the wrong encoding, not a wrong file
    data = make_csv([BASE_ROW]).decode("utf-8").encode("utf-16")
    with pytest.raises(FileError) as e:
        parse_csv(data)
    assert "UTF-8" in str(e.value)
    assert not str(e.value).startswith(NOT_CSV_MSG)
