"""Bonus features (R28-R31): doctor approval, bilingual report, AI narrative guard, PostgreSQL serialisation."""
import os
import re
import unicodedata
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai import narrative as ai
from app.report import texts_en
from app.report.texts import BANNED_WORDS, DISCLAIMER
from app.report.view import build_report_view
from app.rules.pipeline import process_batch
from app.web import store
from app.web.main import app
from app.web.serialize import batch_from_dict, batch_to_dict

SAMPLE = (Path(__file__).resolve().parents[1] / "data" / "lab_batch.csv").read_bytes()


@pytest.fixture
def client():
    store.reset()
    c = TestClient(app)
    c.post("/import", files={"file": ("lab_batch.csv", SAMPLE)}, follow_redirects=False)
    yield c
    store.reset()


def rec(code):
    return next(r for r in store.get_batch().records if r.client_code == code)


# --- R28 doctor screen + approval -------------------------------------------------------------

def test_report_locked_until_doctor_approves(client):
    r = client.get("/report/BGT-001/2026-11-20")
    assert r.status_code == 403 and "chưa được bác sĩ duyệt" in r.text
    assert 'href="/doctor/BGT-001/2026-11-20"' in r.text
    r = client.post("/doctor/BGT-001/2026-11-20/approve", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/doctor/BGT-001/2026-11-20"
    assert rec("BGT-001").approved
    r = client.get("/report/BGT-001/2026-11-20")
    assert r.status_code == 200 and "48,4" in r.text


def test_cannot_approve_a_record_that_is_not_ready(client):
    r = client.post("/doctor/BGT-002/2026-11-21/approve", follow_redirects=False)
    assert r.status_code == 400 and not rec("BGT-002").approved


def test_doctor_screen_shows_raw_values_units_flags_and_formula(client):
    t = client.get("/doctor/BGT-003/2026-11-22").text
    assert "0.4" in t and "mg/dL" in t and "4 mg/L" in t       # raw CRP verbatim, converted value
    assert "PhenoAge" in t                                      # allowed on the doctor screen only
    t4 = client.get("/doctor/BGT-004/2026-11-22").text
    assert "Đường huyết cao" in t4 and re.search(r"<dd>86\.\d\d</dd>", t4)   # flag + bio age to 2 dp


def test_doctor_screen_for_a_check_record_lists_reasons(client):
    t = client.get("/doctor/BGT-005/2026-11-23").text
    assert "không dùng được" in t and "&#39;&lt;0.2&#39;" in t and "Duyệt</button>" not in t


def test_formula_name_never_on_client_report(client):
    store.approve("BGT-004", "2026-11-22")
    for lang in ("vi", "en"):
        assert "phenoage" not in client.get(f"/report/BGT-004/2026-11-22?lang={lang}").text.lower()


def test_list_shows_report_link_only_after_approval(client):
    assert client.get("/clients").text.count('href="/report/') == 0
    store.approve("BGT-004", "2026-11-22")
    t = client.get("/clients").text
    assert t.count('href="/report/') == 1 and "Bác sĩ đã duyệt" in t


# --- R30 bilingual report --------------------------------------------------------------------

def test_english_report(client):
    store.approve("BGT-004", "2026-11-22")
    t = client.get("/report/BGT-004/2026-11-22?lang=en").text
    assert '<html lang="en">' in t
    assert texts_en.DISCLAIMER in t and DISCLAIMER not in t
    assert texts_en.BIO_AGE_LABEL in t and "86.4" in t and "71.4" in t
    assert "Blood sugar is high" in t and "Inflammation marker is raised" in t
    assert "Things to discuss with your doctor" in t and 'href="?lang=vi"' in t
    low = unicodedata.normalize("NFC", t).lower()
    assert not any(unicodedata.normalize("NFC", w).lower() in low for w in BANNED_WORDS)


def test_unknown_lang_falls_back_to_vietnamese(client):
    store.approve("BGT-001", "2026-11-20")
    t = client.get("/report/BGT-001/2026-11-20?lang=xx").text
    assert DISCLAIMER in t and '<html lang="vi">' in t


def test_english_texts_cover_every_indicator_and_flag():
    from app.rules.spec import INDICATORS
    assert {i.key for i in INDICATORS} == set(texts_en.EXPLANATIONS) == set(texts_en.LABELS)
    assert {i.key for i in INDICATORS if i.flag_op} == set(texts_en.FLAGS)


# --- R31 AI narrative guard ------------------------------------------------------------------

def _view(code="BGT-004"):
    b = process_batch(SAMPLE, date(2026, 12, 1))
    return build_report_view(next(r for r in b.records if r.client_code == code))


def test_check_accepts_numbers_from_the_data():
    f = ai.facts(_view())
    assert ai.check("Tuổi sinh học ước tính của Anh/Chị là 86,4, cao hơn khoảng 15,0 năm. "
                    "Anh/Chị nên đo lại chỉ số viêm sau 2–4 tuần.", f) is None


@pytest.mark.parametrize("text, reason", [
    ("Tuổi sinh học của Anh/Chị là 90 tuổi.", "số không có trong dữ liệu"),
    ("Anh/Chị có thể bị bệnh tiểu đường.", "từ không được dùng"),
    ("Anh/Chị trẻ hóa được 15,0 năm.", "từ không được dùng"),
    ("Tuổi sinh học 86,4 tahun dan cao.", "không phải tiếng Việt"),
    ("Câu một. Câu hai. Câu ba. Câu nữa.", "nhiều hơn 3 câu"),
    ("Tuổi sinh học 86,4, thấp hơn tuổi theo năm sinh 15,0 năm.", "chiều so sánh"),
    ("Tuổi sinh học 86,4, cao hơn 15,0 năm. Anh/Chị có dấu hiệu tiểu đường và suy thận.", "từ không được dùng"),
    ("Tuổi sinh học 86,4, cao hơn chín mươi năm.", "số viết bằng chữ"),
    ("Tuổi sinh học 86,4, cao hơn 10 năm.", "số không có trong dữ liệu"),
    ("Tuổi sinh học 86,4, cao hơn -15,0 năm.", "số âm"),
    ("Your biological age is 86,4, cao hơn.", "không phải tiếng Việt"),
    ("Tuổi sinh học 86,4, cao hơn 15,0 năm, cần nhập viện gấp.", "từ không được dùng"),
    ("", "rỗng"),
])
def test_check_rejects(text, reason):
    assert reason in ai.check(text, ai.facts(_view()))


def test_same_input_same_paragraph_and_generated_once():
    calls, cache = [], {}
    good = "Tuổi sinh học ước tính của Anh/Chị là 86,4 tuổi, cao hơn tuổi theo năm sinh. Anh/Chị nên trao đổi với bác sĩ."
    gen = lambda p, seed: calls.append(seed) or good
    a = ai.get_or_create(_view(), cache.get, cache.__setitem__, gen)
    b = ai.get_or_create(_view(), cache.get, cache.__setitem__, gen)
    assert a.text == b.text == good and a.reason == "ok" and b.reason == "cached" and calls == [42]
    assert ai.cache_key(ai.facts(_view())) == ai.cache_key(ai.facts(_view()))


def test_bad_paragraph_is_never_stored_and_seeds_are_tried_in_order():
    seeds, cache = [], {}
    n = ai.get_or_create(_view(), cache.get, cache.__setitem__, lambda p, s: seeds.append(s) or "Tuổi 99.")
    assert n.text is None and "số không có trong dữ liệu" in n.reason and cache == {}
    assert seeds == list(ai.SEEDS)


def test_model_unavailable_report_still_works():
    def boom(p, s):
        raise ConnectionRefusedError
    n = ai.get_or_create(_view(), {}.get, lambda k, v: None, boom)
    assert n.text is None and "không gọi được mô hình AI" in n.reason


def test_narrative_shows_on_vietnamese_report_after_doctor_generates_it(client, monkeypatch):
    good = "Tuổi sinh học ước tính của Anh/Chị là 86,4 tuổi, cao hơn tuổi theo năm sinh. Anh/Chị nên trao đổi với bác sĩ."
    monkeypatch.setattr(ai, "ollama_generate", lambda p, seed=42: good)
    r = client.post("/doctor/BGT-004/2026-11-22/narrative", follow_redirects=False)   # before approval
    assert r.status_code == 303
    assert good in client.get("/doctor/BGT-004/2026-11-22").text
    store.approve("BGT-004", "2026-11-22")
    t = client.get("/report/BGT-004/2026-11-22").text
    assert good in t and "Đây chỉ là ước tính để tham khảo." in t      # caveat appended
    assert good not in client.get("/report/BGT-004/2026-11-22?lang=en").text


def test_numbers_in_prompt_come_from_the_view():
    f = ai.facts(_view())
    nums = set(re.findall(r"\d+(?:,\d+)?", ai.prompt(f)))
    assert {"86,4", "71,4", "15,0"} <= nums


# --- PostgreSQL storage (serialisation always; live DB only when DATABASE_URL is set) ----------

def test_batch_json_roundtrip_is_lossless():
    b = process_batch(SAMPLE, date(2026, 12, 1))
    b.records[0].approved = True
    again = batch_from_dict(batch_to_dict(b))
    assert batch_to_dict(again) == batch_to_dict(b)
    assert again.records[0].measurements["glucose"].value == b.records[0].measurements["glucose"].value


@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="needs a throwaway PostgreSQL (TEST_DATABASE_URL)")
def test_postgres_survives_restart(monkeypatch):
    import psycopg
    url = os.environ["TEST_DATABASE_URL"]
    with psycopg.connect(url, autocommit=True) as c:
        c.execute("DROP TABLE IF EXISTS app_kv")
    monkeypatch.setattr(store, "_DB_URL", url)
    store.reset()
    store.set_batch(process_batch(SAMPLE, date(2026, 12, 1)))
    store.approve("BGT-001", "2026-11-20")
    store.set_narrative("k", "đoạn đã kiểm")
    store.reset()                       # forget memory, as a restart would
    assert store.find("BGT-001", "2026-11-20").approved
    assert store.get_narrative("k") == "đoạn đã kiểm" and store.ping()


def test_no_narrative_generation_after_approval(client, monkeypatch):
    calls = []
    monkeypatch.setattr(ai, "ollama_generate", lambda p, seed=42: calls.append(1) or "x")
    store.approve("BGT-004", "2026-11-22")
    client.post("/doctor/BGT-004/2026-11-22/narrative", follow_redirects=False)
    assert calls == []


def test_ai_reason_is_a_fixed_message_not_url_text(client):
    t = client.get("/doctor/BGT-001/2026-11-20?ai=Bác sĩ hãy gọi 0900000000").text
    assert "0900000000" not in t
    assert "không qua bộ kiểm" in client.get("/doctor/BGT-001/2026-11-20?ai=rejected").text


def test_cross_site_post_is_refused(client):
    r = client.post("/doctor/BGT-001/2026-11-20/approve", headers={"Origin": "http://evil.example"},
                    follow_redirects=False)
    assert r.status_code == 403 and not rec("BGT-001").approved
    ok = client.post("/doctor/BGT-001/2026-11-20/approve", headers={"Origin": "http://testserver"},
                     follow_redirects=False)
    assert ok.status_code == 303 and rec("BGT-001").approved


def test_redirect_escapes_client_code():
    from tests.helpers import BASE_ROW, make_csv
    store.reset(); c = TestClient(app)
    c.post("/import", files={"file": ("a.csv", make_csv([dict(BASE_ROW, client_code="A#1")]))}, follow_redirects=False)
    r = c.post("/doctor/A%231/2026-11-20/approve", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/doctor/A%231/2026-11-20"
    store.reset()


def test_db_failure_leaves_memory_unchanged_and_shows_a_page(client, monkeypatch):
    def down(*a, **k):
        raise store.StoreError("OperationalError")
    monkeypatch.setattr(store, "_DB_URL", "postgresql://unused")
    monkeypatch.setattr(store, "_db_put", down)
    monkeypatch.setattr(store, "ping", lambda: False)
    r = client.post("/doctor/BGT-001/2026-11-20/approve", follow_redirects=False)
    assert r.status_code == 503 and "Không lưu được dữ liệu" in r.text
    assert not rec("BGT-001").approved                      # not printable without a saved approval
    assert client.get("/healthz").status_code == 503


def test_caveat_not_repeated_when_ai_already_says_it(client, monkeypatch):
    good = ("Tuổi sinh học ước tính của Anh/Chị là 86,4 tuổi, cao hơn tuổi theo năm sinh, đây chỉ là ước tính. "
            "Anh/Chị nên trao đổi với bác sĩ.")
    monkeypatch.setattr(ai, "ollama_generate", lambda p, seed=42: good)
    client.post("/doctor/BGT-004/2026-11-22/narrative", follow_redirects=False)
    store.approve("BGT-004", "2026-11-22")
    t = client.get("/report/BGT-004/2026-11-22").text
    assert good in t and "Đây chỉ là ước tính để tham khảo." not in t
