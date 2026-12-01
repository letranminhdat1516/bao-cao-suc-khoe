from datetime import date
from decimal import Decimal as D

import pytest

from app.rules.models import RawRow, Severity
from app.rules.spec import INDICATORS
from app.rules.validate import validate_row
from tests.helpers import BASE_ROW

TODAY = date(2026, 12, 1)


def run(**over):
    cells = {**BASE_ROW, **over}
    return validate_row(RawRow(line_no=2, cells=cells), TODAY)


def codes(issues):
    return [i.code for i in issues]


def test_clean_row_no_issues_9_measurements():
    m, issues = run()
    assert issues == []
    assert len(m) == len(INDICATORS) == 9


def test_shape_error_only():
    m, issues = validate_row(RawRow(3, {}, "Dòng có 5 ô, cần 19"), TODAY)
    assert m == {}
    assert codes(issues) == ["row_shape"]
    assert issues[0].severity is Severity.INVALID and issues[0].field is None


def test_empty_rdw_missing():
    m, issues = run(rdw_pct="")
    assert "rdw_pct" not in m
    assert len(issues) == 1
    i = issues[0]
    assert (i.severity, i.code, i.field) == (Severity.MISSING, "missing_value", "rdw_pct")
    assert "RDW" in i.message


def test_less_than_value_invalid():
    m, issues = run(crp="<0.2")
    assert "crp" not in m
    assert codes(issues) == ["not_a_number"]
    assert "'<0.2'" in issues[0].message
    assert issues[0].severity is Severity.INVALID


@pytest.mark.parametrize("v", ["5,2", "-1", "abc", "1e3", "NaN", "5.2.1", ">300"])
def test_not_a_number(v):
    m, issues = run(glucose=v)
    assert "glucose" not in m
    assert codes(issues) == ["not_a_number"]
    assert f"'{v}'" in issues[0].message


@pytest.mark.parametrize("u", [" G/DL ", "g/dl"])
def test_unit_case_space(u):
    m, issues = run(albumin="4.4", albumin_unit=u)
    assert issues == []
    assert m["albumin"].value == D("44")
    assert m["albumin"].raw_unit == u.strip()


@pytest.mark.parametrize("u", ["μmol/L", "µmol/L"])
def test_unit_case_space_mu(u):
    m, issues = run(creatinine_unit=u)
    assert issues == []
    assert m["creatinine"].unit == "µmol/L"


def test_unit_unknown():
    m, issues = run(albumin_unit="mg%")
    assert "albumin" not in m
    assert codes(issues) == ["unit_unknown"]
    assert "Albumin" in issues[0].message and "'mg%'" in issues[0].message


def test_unit_missing():
    m, issues = run(albumin_unit="")
    assert "albumin" not in m
    assert codes(issues) == ["unit_missing"]
    assert issues[0].severity is Severity.INVALID


def test_crp_mg_dl_converted():
    m, issues = run(crp="0.4", crp_unit="mg/dL")
    assert issues == []
    assert m["crp"].value == D("4.0")
    assert (m["crp"].raw_value, m["crp"].raw_unit, m["crp"].unit) == ("0.4", "mg/dL", "mg/L")


def test_glucose_52_out_of_range():
    m, issues = run(glucose="52", glucose_unit="mmol/L")
    assert "glucose" not in m
    assert codes(issues) == ["out_of_range"]
    assert issues[0].message == "Glucose 52 mmol/L ngoài miền hợp lý 2–30"


def test_out_of_range_converted_message():
    _, issues = run(albumin="1.5", albumin_unit="g/dL")
    assert issues[0].message == "Albumin 15 g/L (gốc 1,5 g/dL) ngoài miền hợp lý 20–60"


def test_out_of_range_decimal_range():
    _, issues = run(crp="0.05")
    assert issues[0].message == "CRP 0,05 mg/L ngoài miền hợp lý 0,1–300"


def test_zero_out_of_range():
    _, issues = run(mcv_fl="0")
    assert codes(issues) == ["out_of_range"]


def test_range_bounds_inclusive():
    for v in ("20", "60"):
        m, issues = run(albumin=v)
        assert issues == [] and "albumin" in m
    m, issues = run(albumin="19.9")
    assert codes(issues) == ["out_of_range"]


@pytest.mark.parametrize("over,code", [
    ({"dob": "2026-02-30"}, "date_invalid"),
    ({"dob": "20261120"}, "date_invalid"),
    ({"sample_date": "2026-13-01"}, "date_invalid"),
    ({"sample_date": "1960-01-01"}, "sample_before_dob"),
    ({"sample_date": "2026-12-02"}, "sample_in_future"),
])
def test_dates_invalid(over, code):
    _, issues = run(**over)
    assert codes(issues) == [code]
    assert issues[0].severity is Severity.INVALID


def test_sample_today_ok():
    assert run(sample_date="2026-12-01")[1] == []


def test_date_missing():
    _, issues = run(dob="")
    assert [(i.severity, i.code, i.field) for i in issues] == [(Severity.MISSING, "missing_value", "dob")]
    assert "Ngày sinh" in issues[0].message


@pytest.mark.parametrize("s", ["Nam", "f"])
def test_sex_invalid(s):
    _, issues = run(sex=s)
    assert codes(issues) == ["sex_invalid"]


def test_code_missing():
    _, issues = run(client_code="  ")
    assert codes(issues) == ["code_missing"]


def test_collects_all_issues():
    _, issues = run(rdw_pct="", glucose="52")
    assert sorted(codes(issues)) == ["missing_value", "out_of_range"]


def test_messages_have_no_pii():
    _, issues = run(
        full_name="Trần Thị Mẫu", phone="+84-000-000-001", sex="x", client_code="",
        dob="bad", crp="<0.2", glucose="52", albumin_unit="mg%", rdw_pct="",
    )
    assert len(issues) >= 5
    for i in issues:
        assert "Trần" not in i.message and "+84" not in i.message


def test_out_of_range_never_rounds_into_range():
    _, issues = run(glucose="36", glucose_unit="mg/dL")
    assert issues[0].message == "Glucose 1,99 mmol/L (gốc 36 mg/dL) ngoài miền hợp lý 2–30"
    assert run(albumin="19.999")[1][0].message == "Albumin 19,999 g/L ngoài miền hợp lý 20–60"
    assert run(crp="0.096")[1][0].message == "CRP 0,096 mg/L ngoài miền hợp lý 0,1–300"
    assert run(crp="0.001")[1][0].message.startswith("CRP 0,001 mg/L")


def test_non_ascii_digits_rejected():
    _, issues = run(glucose="٥٢")
    assert codes(issues) == ["not_a_number"]
    _, issues = run(dob="１９６８-04-12")
    assert codes(issues) == ["date_invalid"]


def test_converted_zero_shows_original():
    _, issues = run(glucose="0", glucose_unit="mg/dL")
    assert "gốc 0 mg/dL" in issues[0].message


def test_empty_value_empty_unit_only_missing():
    _, issues = run(albumin="", albumin_unit="")
    assert codes(issues) == ["missing_value"]


@pytest.mark.parametrize("over", [{"sample_date": ""}, {"sample_date": "2026-02-30"}])
def test_bad_sample_date_skips_comparisons(over):
    _, issues = run(**over)
    assert len(issues) == 1
    assert not {"sample_before_dob", "sample_in_future"} & set(codes(issues))


def test_creatinine_mg_dl_happy():
    m, issues = run(creatinine="1.1", creatinine_unit="mg/dL")
    assert issues == []
    assert m["creatinine"].value == D("97.262")


def test_huge_converted_value_does_not_crash():
    _, issues = run(glucose="1" + "0" * 30, glucose_unit="mg/dL")
    assert codes(issues) == ["out_of_range"]
    assert "E+" not in issues[0].message
    _, issues = run(glucose="1" + "0" * 30, glucose_unit="mmol/L")
    assert "E+" not in issues[0].message


def test_blank_name_is_missing():
    _, issues = run(full_name="  ")
    assert [(i.severity, i.code, i.field, i.message) for i in issues] == [
        (Severity.MISSING, "missing_value", "full_name", "Thiếu Họ tên")]


def test_blank_sex_is_missing():
    _, issues = run(sex="")
    assert [(i.severity, i.code, i.field, i.message) for i in issues] == [
        (Severity.MISSING, "missing_value", "sex", "Thiếu Giới tính")]


def test_bad_sex_message_never_empty_quotes():
    _, issues = run(sex="Nam")
    assert issues[0].message == "Giới tính 'Nam' không hợp lệ (chỉ nhận F hoặc M)"


def test_blank_value_with_bad_unit_reports_both():
    m, issues = run(glucose="", glucose_unit="xyz")
    assert "glucose" not in m
    assert sorted(codes(issues)) == ["missing_value", "unit_unknown"]


def test_blank_value_blank_unit_only_missing():
    _, issues = run(glucose="", glucose_unit="")
    assert codes(issues) == ["missing_value"]


def test_blank_value_good_unit_only_missing():
    _, issues = run(glucose="")
    assert codes(issues) == ["missing_value"]
