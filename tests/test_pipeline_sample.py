import logging
from datetime import date
from pathlib import Path

from app.report.fmt import fmt
from app.rules.models import Status
from app.rules.pipeline import process_batch

TODAY = date(2026, 12, 1)
ROOT = Path(__file__).resolve().parent.parent
DATA = (ROOT / "data" / "lab_batch.csv").read_bytes()


def by_code(b):
    return {r.client_code: r for r in b.records}


def test_sample_statuses():
    b = process_batch(DATA, TODAY)
    assert len(b.records) == 7
    assert {(r.client_code, r.status) for r in b.records} == {
        ("BGT-001", Status.READY), ("BGT-002", Status.CHECK),
        ("BGT-003", Status.READY), ("BGT-004", Status.READY),
        ("BGT-005", Status.CHECK), ("BGT-006", Status.MISSING),
        ("BGT-007", Status.CHECK),
    }


def test_sample_numbers():
    r = by_code(process_batch(DATA, TODAY))
    assert abs(r["BGT-001"].bio_age - 48.4) < 0.05
    assert round(r["BGT-001"].chrono_age, 2) == 58.61
    assert abs(r["BGT-003"].bio_age - 41.0) < 0.05
    assert abs(r["BGT-004"].bio_age - 86.4) < 0.05
    assert [fmt(r[k].bio_age, 1) for k in ("BGT-001", "BGT-003", "BGT-004")] == ["48,4", "41,0", "86,4"]
    assert {f.key for f in r["BGT-004"].flags} == {"glucose", "crp", "rdw_pct"}


def test_bgt002_no_bio_age():
    r = by_code(process_batch(DATA, TODAY))["BGT-002"]
    assert r.bio_age is None
    assert any(i.code == "duplicate_conflict" for i in r.issues)


def test_other_issue_codes():
    r = by_code(process_batch(DATA, TODAY))
    assert any(i.code == "not_a_number" and i.field == "crp" for i in r["BGT-005"].issues)
    assert any(i.code == "missing_value" and i.field == "rdw_pct" for i in r["BGT-006"].issues)
    assert any(i.code == "out_of_range" and i.field == "glucose" for i in r["BGT-007"].issues)


def test_deterministic():
    a, b = process_batch(DATA, TODAY), process_batch(DATA, TODAY)
    assert a.records == b.records and a.notes == b.notes and a.file_error == b.file_error


def test_log_has_no_pii(caplog):
    with caplog.at_level(logging.INFO, logger="app.pipeline"):
        process_batch(DATA, TODAY)
    assert "import: " in caplog.text
    assert "Trần" not in caplog.text and "+84" not in caplog.text
