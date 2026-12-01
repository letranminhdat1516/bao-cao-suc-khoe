# Báo cáo sức khỏe một trang — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Every task is TDD: write the listed tests → run, see FAIL → implement → run, see PASS → commit `feat(R#,…): …`.

**Goal:** Web app nhận CSV xét nghiệm máu → phân loại Sẵn sàng / Thiếu dữ liệu / Cần kiểm tra lại kèm lý do → báo cáo A4 một trang cho hồ sơ Sẵn sàng.

**Architecture:** Lõi `app/rules/` thuần Python (bảng khai báo `spec.py` + hàm thuần, `Decimal` cho quy đổi/miền/cờ, float chỉ trong công thức). Một hợp đồng duy nhất `process_batch(data, today) -> Batch`. Web FastAPI + Jinja2 chỉ gọi hợp đồng đó; in PDF bằng trình duyệt.

**Tech Stack:** Python ≥ 3.11 · FastAPI · uvicorn · Jinja2 · python-multipart · pytest · httpx (TestClient).

**Spec:** `REQUIREMENTS.md` (R#), `ARCHITECTURE.md`, brief `data/de-bai.pdf`.

## Global Constraints
- Không bịa, không tự sửa số. Nghi ngờ → `CHECK` + lý do. Lý do luôn liệt kê **đủ mọi** Issue.
- Hệ số: albumin g/dL×10 · creatinine mg/dL×88.42 · glucose mg/dL÷18.016 · CRP mg/dL×10. Đơn vị chuẩn: g/L, µmol/L, mmol/L, mg/L.
- Miền (gồm 2 đầu): albumin 20–60 · creatinine 20–1000 · glucose 2–30 · CRP 0.1–300 · lymph 1–80 · MCV 50–130 · RDW 9–30 · ALP 10–1000 · WBC 1–50.
- Cờ (nguyên văn): albumin `< 35` "Albumin thấp, nên trao đổi với bác sĩ" · glucose `≥ 7.0` "Đường huyết cao, nên trao đổi với bác sĩ điều trị" · CRP `> 5` "Chỉ số viêm tăng, nên đo lại sau 2–4 tuần" · RDW `≥ 14.5` "Bác sĩ nên xem lại công thức máu".
- Công thức §4.3 nguyên văn; mẫu số cuối **0.090165**; CRP mg/L ÷ 10 trong ln; age = ngày ÷ 365.25; chỉ làm tròn khi hiển thị (tuổi sinh học 1 số lẻ).
- Hiển thị số dùng **dấu phẩy thập phân** (48,4).
- Báo cáo khách: xưng "Anh/Chị"; thân ≥ 12pt; gọi là "tuổi sinh học ước tính từ xét nghiệm máu"; CẤM: "PhenoAge", "trẻ hóa", "đảo ngược tuổi", "chống lão hóa", "anti-aging"; có câu "Báo cáo này là thông tin tham khảo, không phải chẩn đoán."
- URL: `/report/{client_code}/{sample_date}`; log không chứa họ tên/SĐT; server bind `127.0.0.1:8000`.
- Code rules không import `fastapi`.

## Review Focus
1. **Tệp xuất từ Excel không phải UTF-8 (cp1258/latin-1) hoặc upload không chọn file** → trang lỗi tiếng Việt, không 500. *(test ở T1, T9)*
2. **Cùng khách, nhiều ngày lấy mẫu** → 2 hồ sơ độc lập, 2 URL báo cáo. *(test ở T8)*
3. **Header có khoảng trắng/hoa thường (`" Albumin "`) hoặc thứ tự cột khác** → vẫn đọc đúng theo tên cột. *(test ở T1)*
4. **Nhập tệp mới khi đang mở báo cáo của lô cũ** → link cũ ra trang "không tìm thấy hồ sơ" có link quay lại, không 500. *(test ở T9)*
5. **Họ tên chứa ký tự HTML (`<b>`), tên rất dài** → được escape; báo cáo vẫn 1 trang (tên xuống dòng, không tràn). *(test ở T9 + kiểm khi in T10)*

---

## Phase 0 — Contracts (sequential)

| Task | Requirements | Files | Proof (test/command) |
|---|---|---|---|
| T0 | R24, R25 (khung), R5–R7, R18 (dữ liệu) | `pyproject.toml`, `requirements.txt`, `run.sh`, `.gitignore`, `app/__init__.py`, `app/rules/__init__.py`, `app/rules/models.py`, `app/rules/spec.py`, `tests/helpers.py`, `tests/test_spec.py` | `.venv/bin/pytest tests/test_spec.py -v` PASS; `./run.sh` khởi động uvicorn (app rỗng trả 200 ở `/healthz`) |

### Task T0: Khung dự án + kiểu dữ liệu + bảng spec

**Interfaces — Produces** (mọi task sau dùng đúng tên này):
```python
# app/rules/models.py
class Status(str, Enum): READY="Sẵn sàng"; MISSING="Thiếu dữ liệu"; CHECK="Cần kiểm tra lại"
class Severity(Enum): MISSING; INVALID
@dataclass(frozen=True) class Issue: severity; code: str; field: str|None; message: str
@dataclass(frozen=True) class Measurement: key; raw_value: str; raw_unit: str; value: Decimal; unit: str
@dataclass(frozen=True) class Flag: key: str; message: str
@dataclass(frozen=True) class RawRow: line_no: int; cells: dict[str, str]; shape_error: str|None = None
@dataclass class Record: client_code; sample_date; full_name; phone; dob; sex; line_numbers: list[int];
    measurements: dict[str, Measurement]; issues: list[Issue]; status: Status;
    chrono_age: float|None = None; bio_age: float|None = None; flags: list[Flag] = []; notes: list[str] = []; approved: bool = False
@dataclass class Batch: imported_at: datetime; records: list[Record]; file_error: str|None = None; notes: list[str] = []
class FileError(Exception)   # message tiếng Việt
class CalcError(Exception)

# app/rules/spec.py
@dataclass(frozen=True) class Indicator: key; label: str; unit: str; unit_col: str|None;
    accepted: dict[str, Decimal]  # đơn vị đã normalize → hệ số nhân (glucose mg/dL: Decimal(1)/Decimal("18.016"))
    low: Decimal; high: Decimal; flag_op: str|None  # "lt" | "ge" | "gt"; flag_at: Decimal|None; flag_message: str|None
INDICATORS: list[Indicator]          # đúng 9, thứ tự: albumin, creatinine, glucose, crp, lymph_pct, mcv_fl, rdw_pct, alp_u_l, wbc_10e3_ul
INDICATOR_BY_KEY: dict[str, Indicator]
IDENTITY_COLUMNS = ["client_code","full_name","phone","dob","sex","sample_date"]
REQUIRED_COLUMNS: list[str]          # 19 cột header của đề
def normalize_unit(u: str) -> str    # strip().lower(), "µ"(U+00B5)/"μ"(U+03BC) → "u"
```
Glucose mg/dL: lưu **hệ số chia** rõ ràng — `convert(ind, value, unit) -> Decimal` trong `spec.py` thực hiện `value / Decimal("18.016")` cho glucose để `126.112 → 7` chính xác (không nhân với 1/18.016).

**Tests (`tests/test_spec.py`):**
- `test_nine_indicators_in_order` — `[i.key for i in INDICATORS] == [...]` 9 khoá trên.
- `test_normalize_unit` — `normalize_unit(" μmol/L ") == normalize_unit("µmol/l") == normalize_unit("UMOL/L") == "umol/l"`.
- `test_convert_exact` — `convert(glucose, D("126.112"), "mg/dl") == D(7)`; `convert(crp, D("0.4"), "mg/dl") == D("4.0")`; `convert(creatinine, D("1.1"), "mg/dl") == D("97.262")`; `convert(albumin, D("4.1"), "g/dl") == D(41)`.
- `test_ranges_and_flags_match_brief` — bảng tham số hoá so `low/high/flag_op/flag_at/flag_message` với Global Constraints.

`tests/helpers.py`: `BASE_ROW: dict[str,str]` (= dòng BGT-001), `make_csv(rows: list[dict], *, bom=False, crlf=False) -> bytes` — dùng chung cho mọi track.

`run.sh`: `python3 -m venv .venv` nếu chưa có → `.venv/bin/pip install -q -r requirements.txt` → `exec .venv/bin/uvicorn app.web.main:app --host 127.0.0.1 --port 8000`. T0 tạo `app/web/main.py` tối thiểu có `/healthz`.

`.gitignore` thêm: `.venv/`, `__pycache__/`, `.pytest_cache/`, `uploads/`, `*.log`.

---

## Phase 1 — Parallel tracks

Mỗi track chỉ đụng file của mình; chỉ dùng `models.py`, `spec.py`, `tests/helpers.py` (không sửa).

| Track | Task | Requirements | Files owned | Proof |
|---|---|---|---|---|
| A | T1 Đọc CSV | R1, R2 | `app/rules/parse.py`, `tests/test_parse.py` | `pytest tests/test_parse.py` |
| B | T2 Kiểm từng dòng | R3–R9 | `app/rules/validate.py`, `tests/test_validate.py` | `pytest tests/test_validate.py` |
| C | T3 Gom trùng lặp | R10–R12 | `app/rules/group.py`, `tests/test_group.py` | `pytest tests/test_group.py` |
| D | T4 Tuổi + cờ | R15–R18 | `app/rules/phenoage.py`, `app/rules/flags.py`, `tests/test_phenoage.py`, `tests/test_flags.py` | `pytest tests/test_phenoage.py tests/test_flags.py` |
| E | T5 Lời văn + view báo cáo | R21, R22 (nội dung) | `app/report/__init__.py`, `app/report/texts.py`, `app/report/view.py`, `tests/test_view.py` | `pytest tests/test_view.py` |
| F | T6 Web: nhập tệp + danh sách (dùng Batch giả) | R19, R20 | `app/web/main.py`, `app/web/store.py`, `app/web/templates/upload.html`, `clients.html`, `tests/test_web_pages.py` | `pytest tests/test_web_pages.py` |
| F | T7 Layout chung (ngay sau T6) | R19–R21 (trình bày) | `app/web/templates/base.html`, `error.html` | mở `/` và `/clients` thấy nav xanh navy, bảng zebra, badge màu; `pytest tests/test_web_pages.py` vẫn PASS |

### Task T1 — `parse_csv(data: bytes) -> list[RawRow]` (raise `FileError`)
- Giải mã `utf-8-sig`; `UnicodeDecodeError` → `FileError("Tệp không ở mã UTF-8. Hãy lưu lại tệp CSV dạng UTF-8.")`. `csv.reader` trên `io.StringIO(text, newline="")`.
- Header: `strip().lower()` từng tên. Thiếu cột → `FileError("Tệp thiếu cột: rdw_pct, …")`. Cột thừa → bỏ qua và trả về tên cột: hàm chính là `parse_csv_with_extras(data: bytes) -> tuple[list[RawRow], list[str]]`; `parse_csv(data)` chỉ lấy phần rows.
- Mỗi ô `strip()`. Dòng toàn trống bỏ qua. Số ô ≠ số cột header → `RawRow(shape_error="Dòng có N ô, cần 19")`. `line_no` = số dòng thật trong tệp (header = 1).
- Rỗng / chỉ header → `FileError("Tệp không có dòng dữ liệu nào.")`. `> 1_000_000` byte kiểm ở web (T9), không ở đây.

Tests: `test_sample_file_8_rows`; `test_bom_crlf_whitespace_same_as_clean` (`make_csv(..., bom=True, crlf=True)` + ô có khoảng trắng → cells bằng bản sạch); `test_header_case_space_and_order` (Review Focus 3); `test_missing_column_message` (`"rdw_pct" in str(e)`); `test_not_utf8` (`"Trần".encode("cp1258")` → FileError) (Review Focus 1); `test_empty_and_header_only`; `test_blank_lines_skipped`; `test_short_row_shape_error`; `test_extra_column_reported`.

### Task T2 — `validate_row(row: RawRow, today: date) -> tuple[dict[str, Measurement], list[Issue]]`
Thứ tự, **gom tất cả**: `shape_error` → Issue INVALID `row_shape` (dừng, không kiểm tiếp) · `client_code` trống → INVALID `code_missing` · `sex ∉ {"F","M"}` (sau strip, phân biệt hoa: chỉ F/M) → INVALID `sex_invalid` · `dob`, `sample_date`: trống → MISSING `missing_value`; không khớp `^\d{4}-\d{2}-\d{2}$` hoặc `date.fromisoformat` lỗi → INVALID `date_invalid`; sample < dob → `sample_before_dob`; sample > today → `sample_in_future` · mỗi Indicator: giá trị trống → MISSING (bỏ qua đơn vị); không khớp `^\d+(\.\d+)?$` → INVALID `not_a_number` (message trích nguyên văn, vd. `CRP có giá trị '<0.2', không phải số đo cụ thể`); có `unit_col` mà đơn vị trống → `unit_missing`; đơn vị không trong `accepted` → `unit_unknown` (`Albumin: đơn vị 'mg%' không được nhận`); quy đổi; ngoài `[low, high]` → `out_of_range` (`Glucose 52 mmol/L ngoài miền hợp lý 2–30`, số dạng dấu phẩy).
Message MISSING dùng `label` (vd. "RDW"). Không message nào chứa `full_name`/`phone`.

Tests (mỗi cái 1 hàm, dựa `BASE_ROW`): `test_clean_row_no_issues_9_measurements`; `test_empty_rdw_missing` (BGT-006); `test_less_than_value_invalid` (BGT-005, message chứa `'<0.2'`); tham số hoá not-number: `"5,2"`, `"-1"`, `"abc"`, `"1e3"`, `"NaN"`, `"5.2.1"`, `">300"`; `test_unit_case_space_mu` (`" G/DL "`, `"μmol/L"`, `"µmol/L"` nhận); `test_unit_unknown`, `test_unit_missing`; `test_crp_mg_dl_converted` (BGT-003 → `D("4.0")`); `test_glucose_52_out_of_range` (BGT-007); `test_range_bounds_inclusive` (albumin `20`, `60` hợp lệ; `19.9` không); `test_dates_invalid` (`2026-02-30`, `20261120`, sample<dob, sample>today); `test_sex_invalid` (`""`, `"Nam"`, `"f"`); `test_code_missing`; `test_collects_all_issues` (RDW trống + glucose 52 → 2 Issue); `test_messages_have_no_pii`.

### Task T3 — `group_rows(rows: list[RawRow]) -> list[Group]`
`@dataclass class Group: client_code: str; sample_date: str; rows: list[RawRow]; issues: list[Issue]; notes: list[str]` (định nghĩa trong `group.py`, export).
- Khoá `(cells["client_code"], cells["sample_date"])`; giữ thứ tự xuất hiện đầu tiên.
- Các dòng giống hệt `cells` → giữ 1, note `"Có N dòng trùng y hệt trong tệp (dòng 3, 9) — đã gộp."` (R11).
- Khác nhau → giữ mọi dòng khác biệt; Issue INVALID `duplicate_conflict`: `"Có 2 dòng cho cùng mã và ngày nhưng số liệu khác nhau: glucose 112 / 118 (dòng 3, 9)"`. Không so `full_name`/`phone` vào message — nếu lệch tên/SĐT chỉ ghi "họ tên khác nhau".
- Cùng `client_code` khác `full_name`/`dob`/`sex` ở bất kỳ khoá nào → Issue INVALID `identity_conflict` cho **mọi** group của mã đó: `"Mã khách BGT-0xx có thông tin cá nhân (họ tên/ngày sinh/giới) khác nhau giữa các dòng"` (R12).
- Dòng `shape_error` gom theo `line_no` riêng (không đủ ô để có khoá tin cậy).

Tests: `test_bgt002_conflict_lists_glucose_112_118`; `test_identical_rows_merged_with_note`; `test_same_client_two_dates_two_groups` (Review Focus 2); `test_identity_conflict_flags_all_groups`; `test_conflict_message_no_name_phone`.

### Task T4 — tính toán
- `phenoage.py`: `chrono_age(dob: date, sample: date) -> float` = `(sample-dob).days / 365.25`; `bio_age(v: Mapping[str, float], age: float) -> float` theo §4.3 nguyên văn (khoá = khoá Indicator). Raise `CalcError` nếu `M >= 1` hoặc `M <= 0` hoặc đối số ln ≤ 0; bắt `OverflowError` → `CalcError`.
- `flags.py`: `evaluate_flags(values: Mapping[str, Decimal]) -> list[Flag]` — duyệt `INDICATORS` theo thứ tự, so bằng `Decimal`.

Tests: `test_bgt001` → `round(chrono,2)==58.61`, `abs(bio-48.4)<0.05`; `test_bgt002_glucose112` (giá trị đã quy đổi: albumin 41, creatinine 97.262, glucose 112/18.016, crp 3.5, …) → 67.14 / `abs(bio-70.4)<0.05`; `test_extreme_raises_calcerror` (glucose 52 → `CalcError`, không exception khác); `test_bgt004_three_flags` (keys `{"glucose","crp","rdw_pct"}`); `test_flag_boundaries` (albumin 35 không cờ / 34.9 có; glucose 7 có / 6.99 không; crp 5 không / 5.01 có; rdw 14.5 có / 14.4 không); `test_flags_on_converted_decimal` (glucose `convert(D("126.112"),"mg/dl")` → có cờ; crp `convert(D("0.5"),"mg/dl")` → không cờ; rdw `D("0.145")*100` → có cờ).

### Task T5 — view & lời văn
- `texts.py`: `EXPLANATIONS: dict[str, str]` (9 câu ngắn, xưng Anh/Chị, không chẩn đoán — vd. albumin: "Một loại đạm trong máu, phản ánh tình trạng dinh dưỡng và chức năng gan."); `BIO_AGE_LABEL = "Tuổi sinh học ước tính từ xét nghiệm máu"`; `DISCLAIMER = "Báo cáo này là thông tin tham khảo, không phải chẩn đoán. Anh/Chị vui lòng trao đổi với bác sĩ để được tư vấn."`; `NO_FLAGS_TEXT = "Các chỉ số trong báo cáo không có điểm nào cần lưu ý thêm. Anh/Chị tiếp tục khám định kỳ theo hẹn."`; `BANNED_WORDS = ["phenoage","trẻ hóa","trẻ hoá","đảo ngược tuổi","chống lão hóa","chống lão hoá","anti-aging"]`; `diff_sentence(diff: float) -> str` (|diff| < 0.05 → "tương đương"; < 0 → "thấp hơn … X năm"; > 0 → "cao hơn … X năm" + câu trấn an "Đây là ước tính; bác sĩ sẽ cùng Anh/Chị xem các chỉ số cụ thể.").
- `view.py`: `fmt(x: float|Decimal, nd: int) -> str` (dấu phẩy); `@dataclass ReportView: client_code, full_name, sample_date_text (dd/mm/yyyy), chrono_text, bio_text, diff_text, diff_sentence, bar_chrono_pct, bar_bio_pct, rows: list[ReportRow(label, value_text, unit, explanation)], talk_points: list[str], disclaimer`; `build_report_view(rec: Record) -> ReportView` (yêu cầu `rec.status == READY`, else `ValueError`). Thanh so sánh: thang 0–100 tuổi, `pct = clamp(age,0,100)`.

Tests: `test_view_bgt001_numbers` (`bio_text=="48,4"`, `chrono_text=="58,6"`, 9 rows theo thứ tự INDICATORS, đơn vị chuẩn); `test_talk_points_from_flags_or_neutral`; `test_all_texts_free_of_banned_words` (quét mọi chuỗi trong `texts.py` + `diff_sentence(±15)`); `test_not_ready_raises`.

### Task T6 — web (Batch giả)
- `store.py`: `get_batch() -> Batch|None`, `set_batch(b: Batch) -> None`, `find(code: str, date: str) -> Record|None` (lock `threading.Lock`).
- `main.py`: `GET /` upload form (`<input type=file name=file accept=.csv>` + nút "Nhập tệp"); `GET /clients` bảng: Mã khách · Ngày lấy mẫu · Trạng thái (badge) · Lý do (mỗi Issue một dòng; notes in nghiêng) · nút "Xem báo cáo" chỉ khi READY. Empty state "Chưa nhập tệp nào — hãy nhập tệp CSV." Route `POST /import` để T9 nối.
Tests (TestClient + `store.set_batch(fake)`): `test_upload_form`; `test_clients_empty_state`; `test_clients_rows_and_report_link_only_ready`.

### Task T7 — layout chung
`base.html` theo mục "UI" của CLAUDE.md: system-ui, nền `#f6f6f4`, nav `#1f3a5f` (link: Nhập tệp · Danh sách khách; không có Sign out vì không đăng nhập), max-width 72rem; bảng zebra; badge: Sẵn sàng xanh lá, Thiếu dữ liệu vàng cam, Cần kiểm tra lại đỏ. `error.html` giữ nav + link quay lại. Proof: screenshot `/` và `/clients`.

---

## Phase 2 — Integration + full data run (sequential)

| Task | Requirements | Files | Proof |
|---|---|---|---|
| T8 | R13, R14, R17, R11–R12 nối | `app/rules/pipeline.py`, `tests/test_pipeline_sample.py`, `tests/test_pipeline_dirty.py`, `tests/fixtures/*.csv` | `pytest tests/test_pipeline_*.py` |
| T9 | R19–R23 | `app/web/main.py` (nối), `app/web/templates/report.html`, `app/logging_setup.py`, `tests/test_report.py`, `tests/test_web_flow.py` | `pytest` toàn bộ xanh |
| T10 | R24, R27 (PDF), R26 | `README.md`, `DEMO_FLOWS.md`, `deliverables/BGT-001.pdf`, `BGT-003.pdf`, `BGT-004.pdf` | `./run.sh` trên clone sạch; in 3 PDF mỗi cái đúng 1 trang |
| T11 | R27 (GHI-CHU) | `GHI-CHU.md` | ≤ 2 trang, đủ 4 ý của đề |

### Task T8 — `process_batch(data: bytes, today: date) -> Batch`
`parse_csv_with_extras` (FileError → `Batch(file_error=str(e), records=[])`) → `group_rows` → mỗi Group: `validate_row` mọi dòng, gộp Issue (bỏ trùng message), lấy measurements của dòng đầu → status: INVALID có → CHECK; else MISSING có → MISSING; else READY → `chrono_age`, `bio_age(float(m.value))`, `CalcError` → thêm Issue `calc_error`, CHECK; READY → `evaluate_flags`. Sắp `records` theo `(client_code, sample_date)`. Log: `logger.info("import: %d rows, %d records, %s", …, counts_by_status)` — không tên/SĐT.

Tests: `test_sample_statuses` — `{(r.client_code, r.status) for r in records} == {("BGT-001",READY),("BGT-002",CHECK),("BGT-003",READY),("BGT-004",READY),("BGT-005",CHECK),("BGT-006",MISSING),("BGT-007",CHECK)}` và đúng 7 records; `test_sample_numbers` (001 → 48.4; 003 → 41.0; 004 → 86.4, 3 cờ); `test_bgt002_no_bio_age`; `test_missing_and_invalid_lists_both` (R13); fixtures: `dirty_bom_crlf.csv` (= mẫu + BOM/CRLF/khoảng trắng → cùng kết quả), `two_dates.csv`, `identical_dup.csv`, `identity_conflict.csv`; `test_file_error_batch`; `test_deterministic` (gọi 2 lần → bằng nhau trừ `imported_at`).

### Task T9 — nối web + báo cáo
- `POST /import`: không có file / file rỗng / > 1 MB → `error.html` 400 với câu tiếng Việt; gọi `process_batch(data, date.today())`; `file_error` → `error.html` 400; else `set_batch` → 303 `/clients`.
- `GET /report/{client_code}/{sample_date}`: `find` → None hoặc không READY → `error.html` 404 "Không tìm thấy hồ sơ sẵn sàng cho mã … ngày …" + lý do nếu có (Review Focus 4).
- `report.html` (độc lập với nav khi in): `@page { size: A4; margin: 12mm }`, `@media print { nav, .no-print { display:none } }`, `body { font-size: 12pt }` (tiêu đề lớn hơn), nút "In báo cáo" (`window.print()`, `.no-print`). Bố cục: tiêu đề + tên/mã/ngày → khối tuổi: 2 thanh ngang (tuổi theo năm sinh, tuổi sinh học) + câu chênh lệch → bảng 9 chỉ số (tên · giá trị · đơn vị · giải thích) → "Điều nên trao đổi với bác sĩ" → DISCLAIMER. Tên dài: `overflow-wrap:anywhere`.
- `logging_setup.py`: format không có tên/SĐT; uvicorn access log giữ (URL chỉ mã+ngày).
- Handler exception chung → `error.html` 500.

Tests (`tests/test_report.py`): với 001/003/004 sau khi import tệp mẫu: HTML không chứa từ nào trong `BANNED_WORDS` (lowercase); chứa DISCLAIMER, "Điều nên trao đổi với bác sĩ", BIO_AGE_LABEL, "48,4" (001); có `font-size: 12pt`; 004 chứa đủ 3 lời cờ. (`tests/test_web_flow.py`): upload mẫu → 303 → `/clients` có 7 dòng; `/report/BGT-002/2026-11-21` → 404 trang lỗi; upload không file → 400 HTML không có "Traceback"; upload cp1258 → 400 "UTF-8"; tên `"<b>X</b>"` → HTML có `&lt;b&gt;` (Review Focus 5); import lô 2 rồi mở URL lô 1 → 404 thân thiện (Review Focus 4); `caplog` khi import mẫu không chứa "Trần Thị Mẫu" hay "+84-000-000-001"; mọi `href` trong `/clients` không chứa họ tên.

### Task T10 — README, demo, PDF
README: giới thiệu 3 dòng · chạy `./run.sh` → mở http://127.0.0.1:8000 · test `.venv/bin/pytest` · cấu trúc thư mục 1 đoạn · bảng truy vết R# → file → test. `DEMO_FLOWS.md` điền theo flow của đề (nhập → danh sách → mở & in → quyết định khó). In 3 PDF từ Chrome (A4, lề mặc định, tắt header/footer) vào `deliverables/`; kiểm mỗi file đúng 1 trang (`python -c "import re;print(len(re.findall(rb'/Type\s*/Page[^s]', open(p,'rb').read())))"`).

### Task T11 — GHI-CHU.md
Khung 4 mục theo đề; điền: tình huống dữ liệu khó (bảng 7 hồ sơ + nhóm tệp ẩn) · cách kiểm số (mốc đề, Decimal ở biên, test) · dùng AI (công cụ, 3 prompt, lần AI sai — **bạn điền phần trải nghiệm thật**, dữ liệu đưa vào: chỉ dữ liệu hư cấu của đề) · nếu thêm một ngày.

---

## Could (chỉ khi mọi task trên xong)
| Task | Requirements | Files | Proof |
|---|---|---|---|
| T12 Màn hình bác sĩ + Duyệt | R28 | `app/web/templates/doctor.html`, `main.py` (route `/doctor/...`, `POST .../approve`), `tests/test_doctor.py` | chưa duyệt → `/report/...` hiện "Chưa được bác sĩ duyệt", không có nút In; duyệt xong → in được; trang bác sĩ hiện số + đơn vị gốc, cờ, chữ "PhenoAge" |
| T13 Docker | R29 | `Dockerfile`, `compose.yaml` | `docker compose up` → `/healthz` 200 |

## Execution order
T0 → (T1 ‖ T2 ‖ T3 ‖ T4 ‖ T5 ‖ T6→T7) → T8 → T9 → T10 → T11 → [T12 → T13]

## Cut order if late (cắt từ trên xuống)
1. T13 Docker · 2. T12 màn hình bác sĩ · 3. R12 lệch danh tính (T3) · 4. R11 gộp trùng y hệt → coi như mâu thuẫn (CHECK) · 5. Review Focus 4–5 tests · 6. Thanh so sánh đẹp → 2 thanh `<div>` đơn giản.
**Không bao giờ cắt:** T8 tệp mẫu đúng trạng thái, mốc 48,4/70,4, từ cấm + câu lưu ý, 3 PDF, README, GHI-CHU.
