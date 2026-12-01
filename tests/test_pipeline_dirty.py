from datetime import date
from pathlib import Path

from app.rules.models import Status
from app.rules.pipeline import process_batch
from tests.helpers import BASE_ROW, make_csv

TODAY = date(2026, 12, 1)
FX = Path(__file__).parent / "fixtures"
DATA = (Path(__file__).resolve().parent.parent / "data" / "lab_batch.csv").read_bytes()


def load(name):
    return process_batch((FX / name).read_bytes(), TODAY)


def test_dirty_bom_crlf_same_as_sample():
    a, b = process_batch(DATA, TODAY), load("dirty_bom_crlf.csv")
    assert b.file_error is None
    assert [(r.client_code, r.status, r.bio_age) for r in a.records] == [
        (r.client_code, r.status, r.bio_age) for r in b.records
    ]


def test_two_dates_two_records():
    b = load("two_dates.csv")
    assert [(r.client_code, r.sample_date, r.status) for r in b.records] == [
        ("BGT-001", "2026-11-20", Status.READY), ("BGT-001", "2026-11-22", Status.READY)]


def test_identical_dup_merged():
    b = load("identical_dup.csv")
    assert len(b.records) == 1 and b.records[0].status == Status.READY
    assert b.records[0].notes


def test_identity_conflict():
    b = load("identity_conflict.csv")
    assert len(b.records) == 2
    assert all(r.status == Status.CHECK for r in b.records)
    assert all(any(i.code == "identity_conflict" for i in r.issues) for r in b.records)


def test_file_error_batch():
    b = process_batch(b"", TODAY)
    assert b.records == [] and b.file_error


def test_extra_columns_note():
    csv = make_csv([BASE_ROW]).decode().split("\n")
    csv[0] += ",note,x"
    csv[1] += ",hi,1"
    b = process_batch("\n".join(csv).encode(), TODAY)
    assert b.notes == ["Tệp có cột không dùng đến: note, x — đã bỏ qua."]


def test_missing_and_invalid_lists_both():
    row = {**BASE_ROW, "rdw_pct": "", "glucose": "52"}
    r = process_batch(make_csv([row]), TODAY).records[0]
    assert r.status == Status.CHECK
    codes = {(i.code, i.field) for i in r.issues}
    assert ("missing_value", "rdw_pct") in codes and ("out_of_range", "glucose") in codes
    assert r.bio_age is None


def test_blank_code_rows_separate_records():
    rows = [{**BASE_ROW, "client_code": "", "full_name": "A"},
            {**BASE_ROW, "client_code": "", "full_name": "B"}]
    recs = process_batch(make_csv(rows), TODAY).records
    assert [r.full_name for r in recs] == ["A", "B"]
    for r in recs:
        assert r.status == Status.CHECK
        assert any(i.code == "code_missing" for i in r.issues)
        assert not any(i.code == "duplicate_conflict" for i in r.issues)


def test_calc_error():
    row = {**BASE_ROW, "dob": "1926-01-01", "sex": "M", "sample_date": "2026-11-20",
           "albumin": "20", "creatinine": "1000", "glucose": "30", "crp": "300",
           "lymph_pct": "1", "mcv_fl": "130", "rdw_pct": "30", "alp_u_l": "1000",
           "wbc_10e3_ul": "50"}
    r = process_batch(make_csv([row]), TODAY).records[0]
    assert r.status == Status.CHECK
    [i] = [i for i in r.issues if i.code == "calc_error"]
    assert i.message == ("Không tính được tuổi sinh học từ các giá trị này — "
                         "cần kiểm tra lại số liệu.")
    assert r.bio_age is None and r.flags == []


def test_trailing_comma_header_no_empty_extra_note():
    lines = make_csv([BASE_ROW]).decode().split("\n")
    lines[0] += ","
    lines[1] += ","
    b = process_batch("\n".join(lines).encode(), TODAY)
    assert b.file_error is None and b.notes == []


def _one(**over):
    return process_batch(make_csv([{**BASE_ROW, **over}]), TODAY).records[0]


def test_dob_equals_sample_date_is_implausible():
    r = _one(dob="2026-11-20")
    assert r.status is Status.CHECK and r.bio_age is None
    i = next(i for i in r.issues if i.code == "age_implausible")
    assert i.field == "dob" and "(0,0)" in i.message


def test_dob_1900_is_implausible():
    r = _one(dob="1900-01-01")
    assert r.status is Status.CHECK and r.bio_age is None
    assert any(i.code == "age_implausible" for i in r.issues)


def test_bio_age_not_positive_is_calc_error():
    low = {"albumin": "20", "creatinine": "20", "glucose": "2", "crp": "0.1",
           "lymph_pct": "1", "mcv_fl": "50", "rdw_pct": "9", "alp_u_l": "10",
           "wbc_10e3_ul": "1"}
    r = _one(dob="2000-01-01", **low)
    assert r.status is Status.CHECK and r.bio_age is None
    assert any(i.code == "calc_error" for i in r.issues)


def test_normal_age_still_ready():
    r = _one()
    assert r.status is Status.READY and abs(r.bio_age - 48.4) < 0.05


def test_shape_error_row_shows_code_in_list():
    header = ",".join(BASE_ROW)
    data = (header + "\nBGT-009,x,y\n").encode()
    b = process_batch(data, TODAY)
    r = b.records[0]
    assert r.client_code == "BGT-009" and r.status is Status.CHECK
    assert [i.code for i in r.issues] == ["row_shape"]
