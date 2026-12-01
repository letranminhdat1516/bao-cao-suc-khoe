import csv
import io

from app.rules.spec import REQUIRED_COLUMNS

# Dòng BGT-001 của data/lab_batch.csv
BASE_ROW: dict[str, str] = {
    "client_code": "BGT-001",
    "full_name": "Trần Thị Mẫu",
    "phone": "+84-000-000-001",
    "dob": "1968-04-12",
    "sex": "F",
    "sample_date": "2026-11-20",
    "albumin": "44",
    "albumin_unit": "g/L",
    "creatinine": "70",
    "creatinine_unit": "umol/L",
    "glucose": "5.2",
    "glucose_unit": "mmol/L",
    "crp": "1.2",
    "crp_unit": "mg/L",
    "lymph_pct": "32",
    "mcv_fl": "90",
    "rdw_pct": "12.8",
    "alp_u_l": "70",
    "wbc_10e3_ul": "5.8",
}


def make_csv(rows: list[dict], *, bom: bool = False, crlf: bool = False) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=REQUIRED_COLUMNS, lineterminator="\r\n" if crlf else "\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    data = buf.getvalue().encode("utf-8")
    return (b"\xef\xbb\xbf" + data) if bom else data
