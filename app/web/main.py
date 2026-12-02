import logging
import os
import platform
import sys
import urllib.parse
from datetime import date
from pathlib import Path

from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_setup import setup_logging
from app.ai import narrative as ai_mod
from app.ai import ollama
from app.report import texts_en
from app.report.fmt import fmt
from app.report.texts import BIO_AGE_LABEL, CAVEAT
from app.report.view import build_report_view
from app.rules.models import FileError, Status
from app.web.store import StoreError
from app.rules.spec import INDICATORS
from app.rules.parse import reject_non_csv
from app.rules.pipeline import process_batch
from app.web import store

setup_logging()
log = logging.getLogger("app.web")
MAX_BYTES = 1_000_000

app = FastAPI()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

STATUS_CLASS = {
    Status.READY: "status-ready",
    Status.MISSING: "status-missing",
    Status.CHECK: "status-check",
}


def render_error(request: Request, status_code: int, title: str, message: str) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "error.html", {"title": title, "message": message}, status_code=status_code
    )


@app.get("/healthz")
def healthz():
    if not store.ping():
        from fastapi.responses import JSONResponse
        return JSONResponse({"status": "db-unavailable"}, status_code=503)
    return {"status": "ok", "store": store.backend()}


AI_REASONS = {  # fixed messages: the doctor screen never echoes free text from the URL
    "unavailable": "Không gọi được mô hình AI trên máy này (Ollama chưa chạy hoặc chưa có model)",
    "rejected": "Đoạn AI vừa tạo không qua bộ kiểm (số liệu, từ ngữ hoặc độ dài) nên đã bị loại",
}


# Hosts this app answers to. A fixed list (not "whatever Host says") defeats DNS rebinding: a hostile
# domain resolved to 127.0.0.1 still sends its own name in Host/Origin and is refused.
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1",
                 *filter(None, os.environ.get("ALLOWED_HOSTS", "").split(","))}


def _hostname(netloc: str) -> str:
    return urllib.parse.urlsplit("//" + netloc).hostname or ""


@app.middleware("http")
async def same_origin_posts(request: Request, call_next):
    """Refuse requests for unknown Host names (DNS rebinding), and refuse POSTs whose Origin/Referer is not
    exactly this app's own host:port (CSRF). Plain clients without these headers (curl, scripts) work."""
    host = request.headers.get("host", "").lower()
    if _hostname(host) not in ALLOWED_HOSTS:
        return render_error(request, 400, "Tên máy không hợp lệ",
                            "Hãy mở ứng dụng bằng địa chỉ http://127.0.0.1 hoặc http://localhost.")
    if request.method == "POST":
        for h in ("origin", "referer"):
            v = request.headers.get(h)
            # same full origin as this request (host AND port): another app on localhost:3000 is refused
            if v and urllib.parse.urlsplit(v).netloc.lower() != host:
                return render_error(request, 403, "Yêu cầu bị chặn",
                                    "Thao tác này chỉ thực hiện được từ chính ứng dụng.")
    return await call_next(request)


def _doctor_url(code: str, date: str) -> str:
    return f"/doctor/{urllib.parse.quote(code, safe='')}/{urllib.parse.quote(date, safe='')}"


SAMPLE_CSV = Path(__file__).resolve().parents[2] / "data" / "lab_batch.csv"


def _sync_model() -> None:
    ai_mod.set_model(store.get_setting("ai_model"))


@app.get("/", response_class=HTMLResponse)
def upload_page(request: Request):
    return templates.TemplateResponse(request, "upload.html", {"first_run": store.get_batch() is None})


@app.get("/setup", response_class=HTMLResponse)
def setup_page(request: Request, msg: str = ""):
    """First-run page for a new machine: what works, what is optional, and one-click fixes."""
    _sync_model()
    st = ollama.status()
    return templates.TemplateResponse(request, "setup.html", {
        "py": platform.python_version(), "py_ok": sys.version_info >= (3, 11), "os": platform.system(),
        "backend": store.backend(), "db_ok": store.ping(), "has_batch": store.get_batch() is not None,
        "sample_ok": SAMPLE_CSV.exists(), "ollama": st, "model": ai_mod.MODEL,
        "models": ai_mod.SUPPORTED_MODELS, "model_ready": ai_mod.MODEL in st["models"],
        "pull": ollama.pull_state(), "msg": SETUP_MSGS.get(msg, ""),
        "base_url": str(request.base_url).rstrip("/")})


SETUP_MSGS = {"model": "Đã đổi model AI.", "pull": "Đã bắt đầu tải model. Trang tự cập nhật.",
              "busy": "Đang có một lượt tải model khác.", "bad": "Model này không có trong danh sách hỗ trợ."}


@app.post("/setup/sample")
def setup_sample(request: Request):
    batch = process_batch(SAMPLE_CSV.read_bytes(), date.today())
    store.set_batch(batch)
    log.info("Nạp dữ liệu mẫu: %d hồ sơ", len(batch.records))
    return RedirectResponse("/clients", status_code=303)


@app.post("/setup/ai/model")
async def setup_model(request: Request):
    form = await request.form()
    name = str(form.get("model", ""))
    if name not in ai_mod.SUPPORTED_MODELS:
        return RedirectResponse("/setup?msg=bad", status_code=303)
    store.set_setting("ai_model", name)
    _sync_model()
    return RedirectResponse("/setup?msg=model", status_code=303)


@app.post("/setup/ai/pull")
def setup_pull(request: Request):
    _sync_model()
    ok = ollama.start_pull(ai_mod.MODEL)
    return RedirectResponse("/setup?msg=" + ("pull" if ok else "busy"), status_code=303)


@app.get("/clients", response_class=HTMLResponse)
def clients_page(request: Request):
    return templates.TemplateResponse(
        request,
        "clients.html",
        {
            "batch": store.get_batch(),
            "status_class": STATUS_CLASS,
            "READY": Status.READY,
        },
    )


@app.post("/import", response_class=HTMLResponse)
async def import_file(request: Request, file: UploadFile | None = File(default=None)):
    if file is None or not file.filename:
        return _no_file(request)
    data = await file.read(MAX_BYTES + 1)
    if not data:
        return render_error(request, 400, "Tệp rỗng",
                            "Tệp không có nội dung. Hãy chọn đúng tệp CSV.")
    try:
        reject_non_csv(data[:4096])  # wrong file type beats "too big": say what is actually wrong
    except FileError as e:
        return render_error(request, 400, "Không đọc được tệp", str(e))
    if len(data) > MAX_BYTES:
        return render_error(request, 400, "Tệp quá lớn",
                            "Tệp lớn hơn 1 MB. Hãy chọn tệp CSV nhỏ hơn.")
    batch = process_batch(data, date.today())
    if batch.file_error:
        return render_error(request, 400, "Không đọc được tệp", batch.file_error)
    store.set_batch(batch)
    log.info("Đã nhập tệp: %d hồ sơ", len(batch.records))
    return RedirectResponse("/clients", status_code=303)


def _no_file(request: Request) -> HTMLResponse:
    return render_error(request, 400, "Chưa chọn tệp", "Hãy chọn một tệp CSV rồi bấm Nhập tệp.")


def _not_ready(request: Request, client_code: str, sample_date: str, rec) -> HTMLResponse:
    msg = f"Không tìm thấy hồ sơ sẵn sàng cho mã {client_code}, ngày {sample_date}."
    if rec is not None:
        reasons = " ".join(i.message for i in rec.issues)
        if reasons:
            msg += " Lý do: " + reasons
    return render_error(request, 404, "Không có báo cáo", msg)


@app.get("/report/{client_code}/{sample_date}", response_class=HTMLResponse)
def report_page(request: Request, client_code: str, sample_date: str, lang: str = "vi"):
    _sync_model()
    rec = store.find(client_code, sample_date)
    if rec is None or rec.status != Status.READY:
        return _not_ready(request, client_code, sample_date, rec)
    if not rec.approved:  # bonus R28: a report can be printed only after the doctor approves it
        return templates.TemplateResponse(request, "locked.html", {"rec": rec}, status_code=403)
    lang = "en" if lang == "en" else "vi"
    v = build_report_view(rec, lang)
    note = ai_mod.cached_only(build_report_view(rec), store.get_narrative) if lang == "vi" else None
    return templates.TemplateResponse(request, "report.html", {
        "v": v, "t": texts_en.UI[lang], "lang": lang, "narrative": note, "caveat": CAVEAT,
        "higher": rec.bio_age is not None and v.bar_bio_pct > v.bar_chrono_pct,
        "BIO_AGE_LABEL": texts_en.BIO_AGE_LABEL if lang == "en" else BIO_AGE_LABEL})


@app.get("/doctor/{client_code}/{sample_date}", response_class=HTMLResponse)
def doctor_page(request: Request, client_code: str, sample_date: str, ai: str = ""):
    _sync_model()
    rec = store.find(client_code, sample_date)
    if rec is None:
        return render_error(request, 404, "Không tìm thấy hồ sơ",
                            f"Không có hồ sơ mã {client_code}, ngày {sample_date} trong lần nhập gần nhất.")
    note = None
    if rec.status == Status.READY:
        note = ai_mod.cached_only(build_report_view(rec), store.get_narrative)
    rows = []
    for ind in INDICATORS:
        m = rec.measurements.get(ind.key)
        flag = next((f.message for f in rec.flags if f.key == ind.key), "")
        rows.append({"label": ind.label, "m": m, "unit": ind.unit, "range": (ind.low, ind.high), "flag": flag})
    return templates.TemplateResponse(request, "doctor.html", {
        "rec": rec, "rows": rows, "READY": Status.READY, "status_class": STATUS_CLASS,
        "narrative": note, "ai_reason": AI_REASONS.get(ai, ""), "ai_model": ai_mod.MODEL, "fmt": fmt})


@app.post("/doctor/{client_code}/{sample_date}/approve")
def doctor_approve(request: Request, client_code: str, sample_date: str):
    if not store.approve(client_code, sample_date):
        return render_error(request, 400, "Không duyệt được",
                            "Chỉ hồ sơ Sẵn sàng mới duyệt được. Hãy xem lại lý do trên màn hình bác sĩ.")
    log.info("Bác sĩ duyệt hồ sơ %s %s", client_code, sample_date)
    return RedirectResponse(_doctor_url(client_code, sample_date), status_code=303)


@app.post("/doctor/{client_code}/{sample_date}/narrative")
def doctor_narrative(request: Request, client_code: str, sample_date: str):
    rec = store.find(client_code, sample_date)
    if rec is None or rec.status != Status.READY:
        return _not_ready(request, client_code, sample_date, rec)
    _sync_model()
    if rec.approved:  # a paragraph added after approval would reach the client without review
        return RedirectResponse(_doctor_url(client_code, sample_date), status_code=303)
    n = ai_mod.get_or_create(build_report_view(rec), store.get_narrative, store.set_narrative,
                             ai_mod.ollama_generate)
    log.info("AI diễn giải %s %s: %s", client_code, sample_date, n.reason.split(":")[0])
    q = "" if n.text else "?ai=" + ("unavailable" if "không gọi được" in n.reason else "rejected")
    return RedirectResponse(_doctor_url(client_code, sample_date) + q, status_code=303)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return render_error(request, 404, "Không tìm thấy trang", "Trang này không tồn tại.")
    return render_error(request, exc.status_code, "Có lỗi xảy ra", "Yêu cầu không thực hiện được.")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return render_error(request, 400, "Yêu cầu không hợp lệ",
                        "Yêu cầu gửi lên không đúng dạng. Hãy thử lại từ trang nhập tệp.")


@app.exception_handler(StoreError)
async def store_error(request: Request, exc: StoreError):
    log.error("Không lưu/đọc được cơ sở dữ liệu: %s", exc)
    return render_error(request, 503, "Không lưu được dữ liệu",
                        "Cơ sở dữ liệu đang không phản hồi. Thao tác chưa được ghi lại, hãy thử lại sau ít phút.")


@app.exception_handler(Exception)
async def server_error(request: Request, exc: Exception):
    log.error("Lỗi không xử lý được: %s", type(exc).__name__)
    return render_error(request, 500, "Có lỗi xảy ra", "Hệ thống gặp sự cố. Vui lòng thử lại.")
