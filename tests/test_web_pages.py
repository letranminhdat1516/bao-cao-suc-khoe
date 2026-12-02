from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.rules.models import Batch, Issue, Record, Severity, Status
from app.web import store
from app.web.main import app


def rec(code, status, issues=(), notes=()):
    return Record(
        client_code=code, sample_date="2026-11-20", full_name="Trần Thị Mẫu",
        phone="+84-000-000-001", dob="1968-04-12", sex="F", line_numbers=[2],
        measurements={}, issues=list(issues), status=status, notes=list(notes),
    )


@pytest.fixture(autouse=True)
def _reset():
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    return TestClient(app)


def test_upload_form(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Nhập tệp kết quả xét nghiệm" in r.text
    assert 'type="file"' in r.text and 'name="file"' in r.text
    assert 'accept=".csv"' in r.text
    assert "Nhập tệp" in r.text
    assert 'enctype="multipart/form-data"' in r.text and 'action="/import"' in r.text
    assert "<nav" in r.text and 'href="/"' in r.text and 'href="/clients"' in r.text


def test_clients_empty_state(client):
    r = client.get("/clients")
    assert r.status_code == 200
    assert "Danh sách khách" in r.text
    assert "Chưa nhập tệp nào. Hãy nhập tệp CSV." in r.text
    assert "<nav" in r.text and 'href="/"' in r.text and 'href="/clients"' in r.text


def test_clients_rows_and_report_link_only_ready(client):
    store.set_batch(Batch(
        imported_at=datetime(2026, 11, 21),
        records=[
            rec("BGT-001", Status.READY, notes=["ghi chú <b>x</b>"]),
            rec("BGT-002", Status.MISSING, [
                Issue(Severity.MISSING, "missing", "albumin", "Thiếu albumin"),
                Issue(Severity.MISSING, "missing", "crp", "Thiếu CRP"),
            ]),
            rec("BGT-003", Status.CHECK, [Issue(Severity.INVALID, "range", "mcv_fl", "MCV ngoài miền")]),
        ],
        notes=["Cột thừa: foo"],
    ))
    store.approve("BGT-001", "2026-11-20")  # an approved READY record gets the report link
    t = client.get("/clients").text
    assert "Cột thừa: foo" in t
    for s in ("Sẵn sàng", "Thiếu dữ liệu", "Cần kiểm tra lại"):
        assert s in t
    assert "Thiếu albumin" in t and "Thiếu CRP" in t and "MCV ngoài miền" in t
    assert t.count("Xem báo cáo") == 1
    assert t.count('href="/report/') == 1
    assert "status-ready" in t
    assert 'href="/report/BGT-001/2026-11-20"' in t
    assert 'href="/report/BGT-002' not in t and 'href="/doctor/BGT-002/2026-11-20"' in t
    assert "Trần Thị Mẫu" not in t
    assert "&lt;b&gt;x&lt;/b&gt;" in t
    assert store.find("BGT-002", "2026-11-20").status == Status.MISSING
    assert store.find("nope", "x") is None


def test_import_error_page_keeps_nav(client):
    r = client.post("/import", files={"file": ("a.csv", b"x")})
    assert r.status_code == 400
    assert "Quay lại" in r.text and "<nav" in r.text
