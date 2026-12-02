import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.report.texts import DISCLAIMER
from app.web import store
from app.web.main import app
from tests.helpers import BASE_ROW, make_csv

SAMPLE = (Path(__file__).resolve().parent.parent / "data" / "lab_batch.csv").read_bytes()


@pytest.fixture(autouse=True)
def _reset():
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


def upload(c, data, name="a.csv"):
    return c.post("/import", files={"file": (name, data)}, follow_redirects=False)


def test_upload_sample_then_list(client):
    r = upload(client, SAMPLE)
    assert r.status_code == 303 and r.headers["location"] == "/clients"
    page = client.get("/clients").text
    assert page.count('<td class="code">') == 7  # one row per record
    assert page.count("Bác sĩ duyệt") == 3       # READY rows wait for the doctor
    assert page.count("Xem báo cáo") == 0


def test_not_ready_report_is_404_page(client):
    upload(client, SAMPLE)
    r = client.get("/report/BGT-002/2026-11-21")
    assert r.status_code == 404
    assert "Không có báo cáo" in r.text and "Traceback" not in r.text


def test_no_file_is_400(client):
    r = client.post("/import")
    assert r.status_code == 400 and "Chưa chọn tệp" in r.text and "Traceback" not in r.text


def test_empty_file_with_name(client):
    r = upload(client, b"")
    assert r.status_code == 400 and "Tệp rỗng" in r.text


def test_validation_error_is_html(client):
    r = client.post("/import", data={"file": "abc"})
    assert r.status_code == 400 and "text/html" in r.headers["content-type"]
    assert "Yêu cầu không hợp lệ" in r.text


def test_too_large(client):
    r = upload(client, b"x" * 1_000_001)
    assert r.status_code == 400 and "Tệp quá lớn" in r.text


def test_cp1258_rejected(client):
    data = SAMPLE.decode("utf-8").encode("cp1258", errors="replace")
    r = upload(client, data)
    assert r.status_code == 400 and "UTF-8" in r.text


def test_html_escaped(client):
    row = dict(BASE_ROW, full_name="<b>X</b>")
    assert upload(client, make_csv([row])).status_code == 303
    rec = store.get_batch().records[0]
    store.approve(rec.client_code, rec.sample_date)
    r = client.get(f"/report/{rec.client_code}/{rec.sample_date}")
    assert r.status_code == 200
    assert "&lt;b&gt;X&lt;/b&gt;" in r.text and "<b>X</b>" not in r.text
    assert DISCLAIMER in r.text


def test_old_batch_url_404_after_new_import(client):
    upload(client, SAMPLE)
    url = "/report/BGT-001/2026-11-20"
    store.approve("BGT-001", "2026-11-20")
    assert client.get(url).status_code == 200
    other = dict(BASE_ROW, client_code="BGT-900")
    upload(client, make_csv([other]))
    r = client.get(url)
    assert r.status_code == 404 and "Không có báo cáo" in r.text


def test_unknown_route_is_html_404(client):
    r = client.get("/nope")
    assert r.status_code == 404 and "text/html" in r.headers["content-type"]


def test_no_pii_in_logs(client, caplog):
    with caplog.at_level(logging.INFO):
        upload(client, SAMPLE)
        client.get("/report/BGT-001/2026-11-20")
    assert "Trần Thị Mẫu" not in caplog.text
    assert "+84-000-000-001" not in caplog.text


def test_clients_hrefs_have_no_names(client):
    upload(client, SAMPLE)
    import re
    hrefs = re.findall(r'href="([^"]*)"', client.get("/clients").text)
    names = [r.full_name for r in store.get_batch().records if r.full_name]
    for h in hrefs:
        for n in names:
            assert n not in h


def test_shape_error_row_list_shows_code_and_line(client):
    data = make_csv([BASE_ROW]) + b"BGT-009,x,y\n"
    upload(client, data)
    text = client.get("/clients").text
    assert "BGT-009" in text and "(dòng 3)" in text


def test_big_pdf_says_not_csv_not_too_big(client):
    # Regression: a >1 MB PDF used to get "Tệp quá lớn", hiding the real problem (wrong file type).
    data = b"%PDF-1.7\n" + b"\x00\x01" * 800_000
    r = upload(client, data, name="ket-qua.pdf")
    assert r.status_code == 400
    assert "không phải tệp CSV" in r.text and "có vẻ là tệp PDF" in r.text
    assert "Tệp quá lớn" not in r.text


def test_big_text_csv_still_too_big(client):
    data = b"a," * 600_000
    r = upload(client, data)
    assert r.status_code == 400 and "Tệp quá lớn" in r.text
