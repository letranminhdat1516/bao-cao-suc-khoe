import logging
from datetime import date
from pathlib import Path

from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_setup import setup_logging
from app.report.texts import BIO_AGE_LABEL
from app.report.view import build_report_view
from app.rules.models import FileError, Status
from app.rules.parse import reject_non_csv
from app.rules.pipeline import process_batch
from app.web import store

setup_logging()
log = logging.getLogger("app.web")
MAX_BYTES = 1_000_000

app = FastAPI()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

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
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def upload_page(request: Request):
    return templates.TemplateResponse(request, "upload.html", {})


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


@app.get("/report/{client_code}/{sample_date}", response_class=HTMLResponse)
def report_page(request: Request, client_code: str, sample_date: str):
    rec = store.find(client_code, sample_date)
    if rec is None or rec.status != Status.READY:
        msg = f"Không tìm thấy hồ sơ sẵn sàng cho mã {client_code}, ngày {sample_date}."
        if rec is not None:
            reasons = " ".join(i.message for i in rec.issues)
            if reasons:
                msg += " Lý do: " + reasons
        return render_error(request, 404, "Không có báo cáo", msg)
    return templates.TemplateResponse(request, "report.html", {"v": build_report_view(rec), "BIO_AGE_LABEL": BIO_AGE_LABEL})


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return render_error(request, 404, "Không tìm thấy trang", "Trang này không tồn tại.")
    return render_error(request, exc.status_code, "Có lỗi xảy ra", "Yêu cầu không thực hiện được.")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return render_error(request, 400, "Yêu cầu không hợp lệ",
                        "Yêu cầu gửi lên không đúng dạng. Hãy thử lại từ trang nhập tệp.")


@app.exception_handler(Exception)
async def server_error(request: Request, exc: Exception):
    log.error("Lỗi không xử lý được: %s", type(exc).__name__)
    return render_error(request, 500, "Có lỗi xảy ra", "Hệ thống gặp sự cố. Vui lòng thử lại.")
