"""First-run setup page: checks, one-click sample data, AI model choice and download (Ollama faked)."""
from fastapi.testclient import TestClient

from app.ai import narrative as ai
from app.ai import ollama
from app.web import store
from app.web.main import app

c = TestClient(app)


def test_setup_page_without_ollama(monkeypatch):
    monkeypatch.setattr(ollama, "status", lambda: {"running": False, "version": "", "models": []})
    t = c.get("/setup").text
    assert "Thiết lập trên máy này" in t and "Nạp dữ liệu mẫu" in t
    assert "Cần Ollama chạy trên máy này" in t and "macOS" in t and "Windows" in t
    assert "Bộ nhớ" in t                      # tests run on the memory store


def test_first_run_banner_then_gone_after_data():
    assert "Mở trang Thiết lập" in c.get("/").text
    c.post("/setup/sample", follow_redirects=False)
    assert "Mở trang Thiết lập" not in c.get("/").text


def test_sample_button_loads_the_seven_clients():
    r = c.post("/setup/sample", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/clients"
    assert len(store.get_batch().records) == 7
    assert c.get("/clients").text.count('<td class="code">') == 7


def test_choose_model_is_saved_and_used(monkeypatch):
    monkeypatch.setattr(ollama, "status", lambda: {"running": True, "version": "0.34", "models": ["qwen2.5:3b"]})
    monkeypatch.setattr(ollama, "status", lambda: {"running": True, "version": "0.34", "models": ["qwen2.5:7b"]})
    r = c.post("/setup/ai/model", data={"model": "qwen2.5:3b"}, follow_redirects=False)
    assert r.status_code == 303 and store.get_setting("ai_model") == "qwen2.5:3b"
    t = c.get("/setup").text
    assert 'value="qwen2.5:3b" selected' in t and "Tải model qwen2.5:3b" in t   # not installed yet
    assert ai.MODEL == "qwen2.5:3b"
    ai.set_model(ai.DEFAULT_MODEL)


def test_unknown_model_is_refused():
    r = c.post("/setup/ai/model", data={"model": "evil:latest"}, follow_redirects=False)
    assert r.headers["location"] == "/setup?msg=bad" and store.get_setting("ai_model") is None


def test_pull_button_starts_download_and_page_shows_progress(monkeypatch):
    started = []
    monkeypatch.setattr(ollama, "status", lambda: {"running": True, "version": "0.34", "models": []})
    monkeypatch.setattr(ollama, "start_pull", lambda m: started.append(m) or True)
    monkeypatch.setattr(ollama, "pull_state",
                        lambda: {"model": "qwen2.5:3b", "state": "pulling", "done": 5e8, "total": 1e9, "message": "pulling"})
    r = c.post("/setup/ai/pull", follow_redirects=False)
    assert r.headers["location"] == "/setup?msg=pull" and started == [ai.MODEL]
    t = c.get("/setup").text
    assert 'http-equiv="refresh"' in t and "width: 50%" in t and "0.5 / 1.0 GB" in t


def test_model_ready_message(monkeypatch):
    monkeypatch.setattr(ollama, "status", lambda: {"running": True, "version": "0.34", "models": [ai.MODEL]})
    assert "đã sẵn sàng" in c.get("/setup").text


def test_start_pull_rejects_unsupported_model():
    assert ollama.start_pull("not-a-model") is False


def test_setup_posts_are_csrf_protected():
    r = c.post("/setup/sample", headers={"Origin": "http://evil.example"}, follow_redirects=False)
    assert r.status_code == 403 and store.get_batch() is None


def test_dns_rebinding_host_is_refused():
    # a hostile domain resolved to 127.0.0.1: Host and Origin agree with each other but not with us
    r = c.post("/setup/sample", headers={"Host": "evil.example", "Origin": "http://evil.example"},
               follow_redirects=False)
    assert r.status_code == 400 and store.get_batch() is None
    assert c.get("/clients", headers={"Host": "evil.example"}).status_code == 400


def test_localhost_names_are_accepted():
    for host in ("127.0.0.1:8000", "localhost:8001"):
        r = c.post("/setup/sample", headers={"Host": host, "Origin": f"http://{host}"}, follow_redirects=False)
        assert r.status_code == 303


def test_other_local_app_on_another_port_is_refused():
    r = c.post("/setup/sample", headers={"Host": "127.0.0.1:8000", "Origin": "http://127.0.0.1:3000"},
               follow_redirects=False)
    assert r.status_code == 403 and store.get_batch() is None


def test_testserver_is_not_in_the_default_allowlist():
    from pathlib import Path
    import app.web.main as m
    assert "testserver" not in Path(m.__file__).read_text(encoding="utf-8")
