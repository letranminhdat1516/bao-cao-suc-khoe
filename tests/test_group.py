from pathlib import Path

from app.rules.group import group_rows
from app.rules.models import RawRow, Severity
from app.rules.parse import parse_csv
from tests.helpers import BASE_ROW


def row(line_no, **over):
    return RawRow(line_no, {**BASE_ROW, **over})


def test_bgt002_conflict_lists_glucose_112_118():
    rows = parse_csv(Path("data/lab_batch.csv").read_bytes())
    groups = [g for g in group_rows(rows) if g.client_code == "BGT-002"]
    assert len(groups) == 1
    g = groups[0]
    assert len(g.rows) == 2
    [issue] = [i for i in g.issues if i.code == "duplicate_conflict"]
    assert issue.severity is Severity.INVALID
    assert issue.message == (
        "Có 2 dòng cho cùng mã và ngày nhưng số liệu khác nhau: glucose 112 / 118 (dòng 3, 9)"
    )


def test_identical_rows_merged_with_note():
    groups = group_rows([row(3), row(9)])
    assert len(groups) == 1
    g = groups[0]
    assert len(g.rows) == 1 and g.issues == []
    assert g.notes == ["Có 2 dòng trùng y hệt trong tệp (dòng 3, 9) — đã gộp."]


def test_same_client_two_dates_two_groups():
    groups = group_rows([row(2), row(3, sample_date="2026-11-21")])
    assert [(g.client_code, g.sample_date) for g in groups] == [
        ("BGT-001", "2026-11-20"),
        ("BGT-001", "2026-11-21"),
    ]
    assert all(g.issues == [] for g in groups)


def test_identity_conflict_flags_all_groups():
    groups = group_rows([row(2), row(3, sample_date="2026-11-21", dob="1970-01-01")])
    for g in groups:
        [i] = [i for i in g.issues if i.code == "identity_conflict"]
        assert i.severity is Severity.INVALID
        assert i.message == (
            "Mã khách BGT-001 có thông tin cá nhân (họ tên/ngày sinh/giới) khác nhau giữa các dòng"
        )


def test_conflict_message_no_name_phone():
    groups = group_rows([row(2), row(3, full_name="Người Khác", phone="0999", glucose="9")])
    [i] = [i for i in groups[0].issues if i.code == "duplicate_conflict"]
    assert "họ tên khác nhau" in i.message and "số điện thoại khác nhau" in i.message
    assert "glucose 5.2 / 9" in i.message
    for g in groups:
        for x in g.issues:
            for secret in ("Trần Thị Mẫu", "Người Khác", "0999", "+84-000-000-001"):
                assert secret not in x.message


def test_shape_error_rows_own_group_and_order():
    bad = RawRow(4, {}, "Dòng có 3 ô, cần 19")
    groups = group_rows([row(2, client_code="BGT-009"), bad, row(5)])
    assert [g.client_code for g in groups] == ["BGT-009", "", "BGT-001"]
    assert groups[1].rows == [bad] and groups[1].sample_date == "" and groups[1].issues == []


def test_blank_code_rows_never_merged():
    groups = group_rows([
        row(2, client_code="", full_name="A"),
        row(3, client_code="", full_name="B"),
        row(4, client_code="", full_name="A"),
    ])
    assert len(groups) == 3
    assert all(g.client_code == "" and g.sample_date == "2026-11-20" for g in groups)
    assert all(len(g.rows) == 1 and g.issues == [] and g.notes == [] for g in groups)


def test_shape_error_row_with_code_still_own_group():
    bad = RawRow(4, {"client_code": "BGT-001"}, "Dòng có 3 ô, cần 19")
    groups = group_rows([row(2), bad, row(5, sample_date="2026-11-22")])
    assert len(groups) == 3
    shape = next(g for g in groups if g.rows == [bad])
    assert shape.sample_date == "" and shape.issues == []
    ok = [g for g in groups if g.rows != [bad]]
    assert all(g.issues == [] for g in ok)
