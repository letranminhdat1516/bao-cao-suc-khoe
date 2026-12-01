# Architecture

Đọc cùng `REQUIREMENTS.md` (R#). Nguyên tắc: **rule là dữ liệu + hàm thuần, tách khỏi web**. Mọi quyết định "Sẵn sàng / Thiếu / Cần kiểm tra lại" nằm trong `app/rules/`, test được mà không cần chạy server.

## Scope (built, faked, left out — and why)
- **Làm:** R1–R27 (Must + Should R11, R12). Sau đó nếu còn thời gian: R28 màn hình bác sĩ + Duyệt, R29 Docker.
- **Đơn giản hoá:** lưu trong bộ nhớ, chỉ giữ lần nhập gần nhất; không đăng nhập; in PDF bằng trình duyệt; server chỉ nghe `127.0.0.1`.
- **Bỏ:** R30 song ngữ, R31 AI diễn giải → **không có LLM** trong hệ thống.
- **Ngoài tầm code:** R27 video do bạn quay (có `DEMO_FLOWS.md` để dẫn); GHI-CHU.md viết cuối.

## Components

```
app/
  rules/                 # thuần Python, không import fastapi; không I/O ngoài bytes vào → object ra
    spec.py              # NGUỒN SỰ THẬT DUY NHẤT: bảng 9 chỉ số (cột CSV, tên hiển thị, đơn vị chuẩn,
                         #   đơn vị nhận + hệ số, miền hợp lý, cờ), danh sách cột bắt buộc
    parse.py             # bytes → list[RawRow] | FileError   (BOM, CRLF, trim, dòng trống, cột)
    validate.py          # RawRow → (dict[Measurement], list[Issue])   (ngày, mã, giới, số, đơn vị, miền)
    group.py             # gom theo (client_code, sample_date): trùng y hệt / mâu thuẫn / lệch danh tính
    phenoage.py          # chrono_age(dob, sample) ; bio_age(values, age) → float   (chỉ toán)
    flags.py             # giá trị chuẩn → list[Flag]
    pipeline.py          # process_batch(data, today) → Batch : nối các bước trên, gán trạng thái
  report/
    texts.py             # mọi câu chữ cho khách: giải thích 9 chỉ số, lời cờ, câu lưu ý, BANNED_WORDS
    view.py              # Record → ReportView (số đã định dạng, % cho thanh so sánh)
  web/
    main.py              # FastAPI routes, gọi pipeline + store
    store.py             # Batch hiện tại trong bộ nhớ (một biến, có lock)
    templates/           # base.html, upload.html, clients.html, report.html, error.html
tests/
  fixtures/              # các CSV bẩn tự tạo mô phỏng tệp ẩn
  test_parse.py test_validate.py test_group.py test_phenoage.py test_flags.py
  test_pipeline_sample.py   # tệp mẫu → đúng trạng thái R14
  test_report.py            # HTML báo cáo: từ cấm, câu lưu ý, cỡ chữ (R21, R22)
  test_web.py               # route, URL không có tên, log không có PII (R23)
run.sh                   # một lệnh: tạo .venv, cài, chạy (R24)
```

Thêm một chỉ số / đổi ngưỡng / thêm đơn vị = sửa **một dòng trong `spec.py`** + một test. Không có `if albumin…` rải rác.

## How a file moves: upload → classify → report

1. `POST /import` nhận file (giới hạn 1 MB) → `process_batch(bytes, today=date.today())`.
2. `parse`: giải mã `utf-8-sig` (bỏ BOM); không giải mã được → `FileError`. Đọc bằng `csv` module, trim mọi ô, bỏ dòng toàn trống. Thiếu cột bắt buộc / không có dòng dữ liệu → `FileError`. Dòng sai số ô → RawRow đánh dấu lỗi cấu trúc.
3. `validate` từng dòng, **thu thập mọi Issue, không dừng ở lỗi đầu**:
   mã khách → giới → ngày (định dạng, ngày tồn tại, sample ≥ dob, sample ≤ today) → mỗi chỉ số: trống? → số hợp lệ? → đơn vị nhận? → quy đổi → trong miền?
4. `group` theo khoá `(client_code, sample_date)`: nhiều dòng giống hệt → gộp + ghi chú (R11); khác bất kỳ ô nào → Issue `duplicate_conflict` liệt kê cột lệch và các giá trị (R10). Cùng mã khác tên/dob/giới ở bất kỳ ngày nào → Issue `identity_conflict` (R12).
5. Gán trạng thái theo bảng dưới (R13). Chỉ READY mới chạy `phenoage` + `flags`. Lỗi số học trong công thức → thêm Issue, chuyển CHECK (R17).
6. `store.set(batch)` → redirect `GET /clients`. Bảng sắp theo mã khách, rồi ngày.
7. `GET /report/{code}/{date}`: chỉ READY (và APPROVED nếu làm R28) → `report.html`; khác → trang lỗi có lý do + link quay lại.

## State machine (Record.status)

Trạng thái **được tính** từ danh sách Issue, không có chuyển tay — trừ bước Duyệt (R28, Could).

| Trạng thái | Điều kiện | Có tuổi sinh học? | In báo cáo? |
|---|---|---|---|
| `CHECK` — Cần kiểm tra lại | có ≥1 Issue loại `INVALID` (kể cả trùng mâu thuẫn, lệch danh tính, lỗi số học) | Không | Không |
| `MISSING` — Thiếu dữ liệu | không có INVALID, có ≥1 Issue loại `MISSING` | Không | Không |
| `READY` — Sẵn sàng | không có Issue | Có | Có (hoặc sau Duyệt nếu bật R28) |
| `APPROVED` *(R28)* | READY + bác sĩ bấm Duyệt | Có | Có |

Lý do hiển thị = **mọi** Issue (cả MISSING lẫn INVALID), mỗi cái một câu tiếng Việt.

## Data model

```python
class Severity(Enum): MISSING; INVALID

@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str          # "missing_value" | "not_a_number" | "unit_unknown" | "unit_missing" | "out_of_range"
                       # | "date_invalid" | "sample_before_dob" | "sample_in_future" | "code_missing"
                       # | "sex_invalid" | "row_shape" | "duplicate_conflict" | "identity_conflict" | "calc_error"
    field: str | None  # "glucose", "dob", ...
    message: str       # câu tiếng Việt cho bảng danh sách — KHÔNG chứa họ tên/SĐT

@dataclass(frozen=True)
class Measurement:
    key: str           # "glucose"
    raw_value: str     # "112"   (giữ nguyên để màn hình bác sĩ hiện số gốc)
    raw_unit: str      # "mg/dL"
    value: Decimal     # đã quy đổi về đơn vị chuẩn
    unit: str          # "mmol/L"

@dataclass
class Record:
    client_code: str; sample_date: str          # khoá
    full_name: str; phone: str; dob: str; sex: str
    line_numbers: list[int]                     # dòng nào trong tệp
    measurements: dict[str, Measurement]
    issues: list[Issue]
    status: Status
    chrono_age: float | None; bio_age: float | None   # không làm tròn
    flags: list[Flag]                           # Flag(key, message)
    approved: bool = False                      # R28

@dataclass
class Batch:
    imported_at: datetime
    records: list[Record]
    file_error: str | None
```

`spec.py` (rút gọn):
```python
INDICATORS = [
  Indicator("albumin", label="Albumin", unit="g/L", unit_col="albumin_unit",
            accepted={"g/l": D(1), "g/dl": D(10)}, range=(D(20), D(60)),
            flag=Flag.lt(D(35), "Albumin thấp, nên trao đổi với bác sĩ")),
  Indicator("rdw_pct", label="RDW", unit="%", unit_col=None, range=(D(9), D(30)),
            flag=Flag.ge(D("14.5"), "Bác sĩ nên xem lại công thức máu")),
  ...]
```
Chuẩn hoá đơn vị: `strip().lower()`, thay `µ`(U+00B5)/`μ`(U+03BC) → `u`.

## Interfaces / contracts
- `process_batch(data: bytes, today: date) -> Batch` — **hàm thuần, tất định**; là hợp đồng duy nhất giữa web và rules. `today` truyền vào để test được R8.
- `chrono_age(dob: date, sample: date) -> float`; `bio_age(v: dict[str, float], age: float) -> float` — raise `CalcError` khi M ≥ 1 hoặc log ≤ 0.
- `evaluate_flags(values: dict[str, Decimal]) -> list[Flag]`.
- Routes:

| Method | Path | Ra |
|---|---|---|
| GET | `/` | form nhập tệp |
| POST | `/import` | redirect `/clients` hoặc trang lỗi tệp |
| GET | `/clients` | bảng danh sách (trống → "Chưa nhập tệp nào") |
| GET | `/report/{client_code}/{sample_date}` | báo cáo A4 hoặc trang "Hồ sơ chưa sẵn sàng: …" |
| GET/POST | `/doctor/{client_code}/{sample_date}` (+`/approve`) | R28, Could |

## Error and failure states
| Tình huống | Xử lý |
|---|---|
| Không phải UTF-8, rỗng, > 1 MB, thiếu cột, không có dòng dữ liệu | `FileError` → trang lỗi có câu cụ thể ("Tệp thiếu cột: rdw_pct"), không lưu batch |
| Cột thừa | Bỏ qua, hiện ghi chú nhỏ trên trang danh sách |
| Dòng sai số ô | Issue `row_shape` → CHECK |
| Mọi lỗi theo ô | Issue tương ứng, gom đủ |
| Lỗi số học trong công thức | `CalcError` → Issue `calc_error` → CHECK (không 500) |
| Mở báo cáo của hồ sơ không READY / không tồn tại | Trang lỗi có lý do, 404 |
| Exception không lường trước | Handler chung → trang lỗi thân thiện; log chỉ mã khách + loại lỗi |

## Security
- **Input không tin cậy:** CSV đọc bằng module `csv`, không `eval`; giới hạn kích thước; số parse bằng regex `^\d+(\.\d+)?$` rồi `Decimal` (chặn `NaN`, `Infinity`, `1e3`, `-`, `,`).
- **XSS:** Jinja2 autoescape bật (tên khách có thể chứa `<script>`).
- **PII (R23):** URL chỉ có mã + ngày; logger chỉ ghi số dòng, mã khách, mã lỗi — có test chạy tệp mẫu rồi assert log không chứa tên/SĐT. `.gitignore` chặn `uploads/`, `*.pdf` sinh ra ngoài `deliverables/`, `.env`.
- **Không auth:** chạy local `127.0.0.1`, dữ liệu hư cấu — ghi rõ trong README.
- **Không có LLM** → không có rủi ro prompt injection.

## Measuring correctness (quality metric)
Tất cả là test tự động trong `pytest` (R25):
1. **Mốc của đề:** BGT-001 tuổi 58,61 / sinh học 48,4; BGT-002 dòng glucose 112 → 67,14 / 70,4 (test gọi `bio_age` trực tiếp với dòng đó vì hồ sơ 002 là CHECK).
2. **Tệp mẫu end-to-end:** bảng kỳ vọng 7 hồ sơ → trạng thái + mã Issue (R14); BGT-004 đúng 3 cờ.
3. **Tệp ẩn:** `tests/fixtures/` gồm BOM+CRLF, khoảng trắng, `μ`/`µ`, đơn vị lạ, đơn vị trống, `<`/`>`/chữ/`5,2`/âm/0, ngày sai/30-02/tương lai/trước dob, giới lạ, trùng y hệt, trùng mâu thuẫn, lệch danh tính, giá trị đúng biên miền, giá trị đúng ngưỡng cờ (126,112 mg/dL → 7,0; 0,5 mg/dL → 5,0), thiếu cột, tệp rỗng.
4. **Lời văn báo cáo:** render HTML 3 khách READY → không chứa từ cấm/“PhenoAge”, có câu lưu ý, có mục trao đổi bác sĩ, CSS thân ≥12pt.
5. **1 trang A4:** kiểm bằng tay khi in 3 PDF (R27). *Tuỳ chọn:* script Playwright xuất PDF + đếm trang — chỉ làm nếu dư thời gian.

## Trade-offs (3 lựa chọn lớn)

**1. Cách tổ chức rule** — *khuyến nghị A*
- **A. Bảng khai báo `spec.py` + hàm thuần trả về list Issue.** Gom được mọi lý do, giữ giá trị gốc, đổi ngưỡng = sửa một dòng. Phải tự viết ~150 dòng kiểm tra.
- B. Pydantic model có validator. Ít code hơn, nhưng validator ném lỗi/ép kiểu ngầm (dễ "tự sửa" `" 5.2"`, `"5"`→float), thông báo lỗi tiếng Anh khó đổi thành lý do cho bác sĩ, khó phân MISSING vs INVALID.

**2. Số học** — *khuyến nghị A*
- **A. `Decimal` cho parse, quy đổi, so miền và cờ; chỉ đổi sang `float` khi vào công thức log/exp.** Biên chính xác: `126.112 / 18.016 == 7` đúng tuyệt đối. Với float, `0.07 * 10` ra `0.7000000000000001` và `0.145 * 100` ra `14.499999999999998` (đã chạy thử) — tức RDW 14,5 có thể lọt cờ.
- B. `float` + so với dung sai (`>= 7.0 - 1e-9`). Đơn giản hơn nhưng dung sai là một con số bịa thêm, dễ sai ở biên khi người chấm cố tình thử.

**3. Tạo PDF & chạy một lệnh** — *khuyến nghị A*
- **A. HTML Jinja + CSS `@page { size: A4 }`, in từ trình duyệt; `./run.sh` tạo venv + `pip install` (FastAPI, uvicorn, jinja2, python-multipart) + chạy.** Không cần thư viện hệ thống; đúng câu chữ của đề.
- B. PDF phía server (WeasyPrint) hoặc headless Chrome. PDF đồng nhất hơn nhưng WeasyPrint cần Pango/Cairo cài riêng trên macOS/Windows → dễ hỏng "chạy bằng một lệnh".

**Khác:** lưu trong bộ nhớ (mất khi tắt — chấp nhận được với app một phiên); không auth.

**Nếu thêm một ngày:** R28 màn hình bác sĩ, Docker, script Playwright tự xuất & đếm trang PDF, lưu SQLite/PostgreSQL theo lô nhập.

## Must coverage

| R | Ở đâu |
|---|---|
| R1, R2 | `rules/parse.py` |
| R3–R9 | `rules/validate.py` + `spec.py` |
| R10–R12 | `rules/group.py` |
| R13, R14, R17 | `rules/pipeline.py` |
| R15, R16 | `rules/phenoage.py` |
| R18 | `rules/flags.py` + `spec.py` (Decimal) |
| R19, R20 | `web/main.py`, `upload.html`, `clients.html` |
| R21, R22 | `report/texts.py`, `report/view.py`, `report.html` |
| R23 | `web/main.py` (URL), logging config, `.gitignore` |
| R24 | `run.sh`, README |
| R25 | `tests/` |
| R26 | quy trình commit theo task |
| R27 | **Một phần:** 3 PDF in từ app (làm được), GHI-CHU.md (viết cùng bạn); **video do bạn quay** — không tự động được |
