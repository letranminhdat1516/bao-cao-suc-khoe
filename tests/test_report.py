import unicodedata
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.report.texts import BANNED_WORDS, BIO_AGE_LABEL, DISCLAIMER
from app.web import store
from app.web.main import app

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "lab_batch.csv"
URLS = {"BGT-001": "2026-11-20", "BGT-003": "2026-11-22", "BGT-004": "2026-11-22"}


@pytest.fixture(autouse=True)
def _reset():
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    c = TestClient(app)
    r = c.post("/import", files={"file": ("lab_batch.csv", SAMPLE.read_bytes())},
               follow_redirects=False)
    assert r.status_code == 303
    return c


def _ready_urls():
    # the doctor approves first (bonus R28): a report is only served after approval
    out = []
    for r in store.get_batch().records:
        if r.client_code in URLS:
            store.approve(r.client_code, r.sample_date)
            out.append(f"/report/{r.client_code}/{r.sample_date}")
    return out


def test_report_content_and_no_banned_words(client):
    urls = _ready_urls()
    assert len(urls) == 3
    for u in urls:
        r = client.get(u)
        assert r.status_code == 200, u
        low = unicodedata.normalize("NFC", r.text).lower()
        for w in BANNED_WORDS:
            assert unicodedata.normalize("NFC", w).lower() not in low
        assert DISCLAIMER in r.text
        assert "Điều nên trao đổi với bác sĩ" in r.text
        assert BIO_AGE_LABEL in r.text
        assert "font-size: 12pt" in r.text
        assert "@page { size: A4; margin: 12mm }" in r.text


def test_report_001_has_bio_age(client):
    u = next(u for u in _ready_urls() if "BGT-001" in u)
    assert "48,4" in client.get(u).text


def test_report_004_has_three_flags(client):
    u = next(u for u in _ready_urls() if "BGT-004" in u)
    rec = next(r for r in store.get_batch().records if r.client_code == "BGT-004")
    assert len(rec.flags) == 3
    text = client.get(u).text
    for f in rec.flags:
        assert f.message in text


def test_no_font_size_below_12pt(client):
    import re
    text = client.get(_ready_urls()[0]).text
    sizes = [float(x) for x in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)pt", text)]
    assert sizes and all(x >= 12 for x in sizes)
    # the report block must not size text in other units (px/rem/em) that could go below 12pt
    report_css = text.split("@page", 1)[1].split("</style>", 1)[0]
    assert not re.search(r"font-size:\s*[\d.]+(px|rem|em)\b", report_css)
