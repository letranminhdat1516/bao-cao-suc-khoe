"""Talk to a local Ollama for the setup page: is it running, which models are installed, and pull a
model in the background with progress (the doctor never needs a terminal for this)."""
from __future__ import annotations

import json
import threading
import urllib.request

from app.ai import narrative

_pull = {"model": None, "state": "idle", "done": 0, "total": 0, "message": ""}
_lock = threading.Lock()


def status() -> dict:
    """{'running': bool, 'version': str, 'models': [names]} without raising."""
    try:
        with urllib.request.urlopen(narrative.OLLAMA_URL + "/api/version", timeout=2) as r:
            version = json.loads(r.read()).get("version", "")
        with urllib.request.urlopen(narrative.OLLAMA_URL + "/api/tags", timeout=3) as r:
            models = [m["name"] for m in json.loads(r.read()).get("models", [])]
        return {"running": True, "version": version, "models": models}
    except Exception:
        return {"running": False, "version": "", "models": []}


def pull_state() -> dict:
    with _lock:
        return dict(_pull)


def start_pull(model: str) -> bool:
    """Start downloading a supported model in a background thread. False if one is already running."""
    if model not in narrative.SUPPORTED_MODELS:
        return False
    with _lock:
        if _pull["state"] == "pulling":
            return False
        _pull.update(model=model, state="pulling", done=0, total=0, message="Đang bắt đầu tải")
    threading.Thread(target=_run_pull, args=(model,), daemon=True).start()
    return True


def _run_pull(model: str) -> None:
    try:
        req = urllib.request.Request(narrative.OLLAMA_URL + "/api/pull", data=json.dumps({"model": model}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3600) as r:
            for line in r:
                ev = json.loads(line)
                with _lock:
                    if "error" in ev:
                        _pull.update(state="error", message=str(ev["error"])[:200])
                        return
                    _pull["message"] = ev.get("status", "")
                    if ev.get("total"):
                        _pull.update(done=ev.get("completed", 0), total=ev["total"])
        with _lock:
            _pull.update(state="done", message="Đã tải xong")
    except Exception as e:
        with _lock:
            _pull.update(state="error", message=f"Không tải được ({type(e).__name__})")
