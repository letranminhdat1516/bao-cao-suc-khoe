from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.rules.models import Status
from app.web import store

app = FastAPI()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

STATUS_CLASS = {
    Status.READY: "status-ready",
    Status.MISSING: "status-missing",
    Status.CHECK: "status-check",
}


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
def import_stub():
    return HTMLResponse(
        "<!doctype html><html lang='vi'><meta charset='utf-8'>"
        "<title>Nhập tệp</title><p>Chức năng nhập tệp sẽ được nối ở bước sau.</p></html>",
        status_code=501,
    )
