# Báo cáo tuổi sinh học từ kết quả xét nghiệm

Ứng dụng web nhỏ: nhập tệp CSV kết quả xét nghiệm, phân loại từng khách (Sẵn sàng / Thiếu dữ liệu / Cần kiểm tra lại) và in báo cáo 1 trang A4 cho khách Sẵn sàng.
Không tự sửa hay đoán số liệu: nghi ngờ thì báo "Cần kiểm tra lại" kèm lý do.
Toàn bộ dữ liệu trong `data/` là dữ liệu giả.

## Mở ứng dụng (không cần biết lập trình)

Máy cần có **Python 3.11 trở lên** ([tải tại python.org](https://www.python.org/downloads/). Trên Windows, khi cài nhớ tick "Add python.exe to PATH").

| Máy | Cách mở |
|---|---|
| macOS | Bấm đúp **`Mo-ung-dung.command`**. Lần đầu macOS có thể chặn: chuột phải vào file, chọn **Open**, rồi chọn **Open** lần nữa. |
| Windows | Bấm đúp **`Mo-ung-dung.bat`**. |
| Terminal (mọi máy) | `./run.sh` |

Lần đầu mất khoảng 1 phút để cài thư viện, các lần sau mở ngay. Trình duyệt tự mở trang ứng dụng; nếu không, mở địa chỉ hiện trong cửa sổ đen (thường là http://127.0.0.1:8000). Muốn tắt thì đóng cửa sổ đen đó.

### Cách dùng
1. **Nhập tệp**: bấm "Chọn tệp", chọn tệp CSV của phòng xét nghiệm (tệp mẫu: `data/lab_batch.csv`), bấm **Nhập tệp**.
2. **Danh sách khách**: mỗi khách có trạng thái **Sẵn sàng** (xanh), **Thiếu dữ liệu** (vàng) hoặc **Cần kiểm tra lại** (đỏ), kèm lý do.
3. Khách **Sẵn sàng** có nút **Xem báo cáo**. Mở ra rồi bấm **In báo cáo**, chọn máy in hoặc "Lưu thành PDF" (khổ A4).

Ứng dụng chỉ chạy trên máy này (không ai khác truy cập được), không cần đăng nhập. Dữ liệu không được lưu: tắt ứng dụng là mất, lần sau nhập lại tệp.

## Chạy (cho lập trình viên)
```
./run.sh
```
Cần Python >= 3.11. `run.sh` chọn python3.13/3.12/3.11/python3 đầu tiên đủ phiên bản, không có thì báo "Cần Python 3.11 trở lên". Lần đầu nó tự tạo `.venv` và cài thư viện đã ghim phiên bản, chọn cổng trống từ 8000 trở lên và mở trình duyệt (đặt `NO_BROWSER=1` để không mở). Server chỉ nghe 127.0.0.1; dữ liệu giữ trong bộ nhớ (chỉ lần nhập gần nhất).

## Chạy test
```
.venv/bin/pytest   # 162 test
```
`.venv` do `run.sh` tạo ở lần chạy đầu; hoặc tự tạo: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

Kiểm tra đầu-cuối qua HTTP (cần app đang chạy bằng `./run.sh`):
```
.venv/bin/python scripts/e2e_sample.py   # tệp mẫu: 7 trạng thái, tuổi sinh học, cờ
.venv/bin/python scripts/e2e_hidden.py   # "tệp ẩn" giả lập: 34 ca bẫy + 5 kiểm tổng hợp, kết quả mong đợi lấy từ đề bài
```
Lưu ý: hai script này nạp tệp mới vào app, thay danh sách đang có.

## Xuất 3 PDF
```
scripts/make_pdfs.sh
```
Cần Google Chrome. Script chạy server tạm ở cổng 8011, nhập `data/lab_batch.csv`, in BGT-001/003/004 ra `deliverables/` và báo lỗi nếu PDF nào không đúng 1 trang.

## Cấu trúc
`app/rules` là phần luật thuần (đọc CSV, kiểm tra, quy đổi đơn vị, tính tuổi, cờ), không phụ thuộc web. `app/report` dựng nội dung và lời văn báo cáo. `app/web` là FastAPI + Jinja2 (trang nhập tệp, danh sách, báo cáo). Test ở `tests/`.

## Quy tắc phân loại
- Có lỗi "kiểm tra lại" thì **Cần kiểm tra lại**; không thì có ô thiếu thì **Thiếu dữ liệu**; không thì **Sẵn sàng**. Luôn liệt kê đủ mọi lý do.
- Ô trống (9 chỉ số, Họ tên, Giới tính, ngày sinh, ngày lấy mẫu) = **Thiếu dữ liệu**.
- Giá trị không phải số dương (`<0.2`, chữ, `5,2`, số âm), đơn vị lạ hoặc thiếu đơn vị = cần kiểm tra lại.
- Đơn vị không phân biệt hoa/thường, `umol/L` = `µmol/L`; quy đổi về đơn vị chuẩn rồi mới kiểm miền hợp lý (tính cả hai đầu).
- Ngày sai định dạng, không tồn tại, lấy máu trước ngày sinh hoặc sau ngày nhập tệp; mã khách trống; giới tính có nhưng không phải F/M = cần kiểm tra lại.
- Tuổi tính từ ngày sinh ngoài 18–120, hoặc tuổi sinh học tính ra ≤ 0 = cần kiểm tra lại (không in tuổi sinh học).
- Trùng (mã, ngày) mà khác nhau ở bất kỳ ô nào = cần kiểm tra lại; trùng y hệt thì gộp một và ghi chú. Cùng mã khác họ tên/ngày sinh/giới = cần kiểm tra lại.
- Cờ: albumin < 35, glucose >= 7,0, CRP > 5, RDW >= 14,5 (trên giá trị đã quy đổi).

## Truy vết yêu cầu (Must)

Bằng chứng chạy ngày 02/12/2026 trên nhánh `feat/app`:
- `.venv/bin/pytest -q` → **162 passed**.
- `scripts/e2e_sample.py` → tệp mẫu đúng 7 trạng thái; 001 = 48,4 / 003 = 41,0 / 004 = 86,4 (3 cờ); `/report/BGT-002/...` → 404.
- `scripts/e2e_hidden.py` → **39 checks, 0 failed**.
- `scripts/make_pdfs.sh` → 3 PDF, mỗi bản 1 trang.
- Clone sạch → `./run.sh` lên (tự chọn cổng 8001 vì 8000 bận), `/healthz` ok, nhập tệp mẫu 303, pytest trong clone 160 passed (trước bản sửa PDF lớn).
- Trình duyệt thật (Chrome): chọn `BGT-001.pdf` → "Tệp này không phải tệp CSV kết quả xét nghiệm (có vẻ là tệp PDF)…"; chọn `lab_batch.csv` → danh sách 7 hồ sơ.

| ID | Nội dung | Code | Test / bằng chứng | Trạng thái |
|---|---|---|---|---|
| R1 | Đọc CSV bền (BOM, CRLF, khoảng trắng, dòng trống, header hoa/thường) | `app/rules/parse.py` | `test_parse.py` (bom_crlf, blank_lines, header_case), `test_pipeline_dirty.py::test_dirty_bom_crlf_same_as_sample`; e2e_hidden gửi BOM+CRLF+header viết hoa có khoảng trắng | ✅ |
| R2 | Tệp sai báo bằng lời đúng loại lỗi (kiểm loại tệp trước kích thước) | `app/rules/parse.py`, `app/web/main.py` | `test_web_flow.py::test_big_pdf_says_not_csv_not_too_big`; `test_parse.py` (missing_column, binary_file_says_not_csv ×5, utf16, unrelated_csv, not_utf8), `test_web_flow.py` (validation_error_is_html, empty_file_with_name); Chrome với PDF | ✅ |
| R3 | Ô trống = Thiếu dữ liệu | `app/rules/validate.py` | `test_validate.py::test_empty_rdw_missing`; e2e_hidden H21, H22, H26, H29 | ✅ |
| R4 | Giá trị không phải số → Cần kiểm tra lại, trích nguyên văn | `app/rules/validate.py` | `test_validate.py` (less_than, not_a_number, non_ascii_digits); e2e_hidden H27 `32,5`, H28 `>130`, H36 `5.2.1`, H37 `1e3` | ✅ |
| R5 | Nhận đơn vị (hoa/thường, khoảng trắng, µ/μ) | `app/rules/spec.py`, `validate.py` | `test_spec.py::test_normalize_unit`, `test_validate.py` unit tests; e2e_hidden H05–H07, H19 `mg%`, H20 trống | ✅ |
| R6 | Quy đổi đúng hệ số | `app/rules/spec.py` (`convert`) | `test_spec.py::test_convert_exact`; e2e_hidden H02–H04, H08 | ✅ |
| R7 | Kiểm miền sau quy đổi (gồm 2 đầu) | `app/rules/validate.py` | `test_validate.py::test_range_bounds_inclusive`; e2e_hidden H15/H16 (20 / 19,9), H17/H18 (0,1 / 0) | ✅ |
| R8 | Kiểm ngày | `app/rules/validate.py` | `test_validate.py::test_dates_invalid`; e2e_hidden H23 30/02, H24 tương lai | ✅ |
| R9 | Mã khách, giới tính, họ tên | `app/rules/validate.py` | `test_validate.py` (sex_invalid, code_missing, blank name/sex); e2e_hidden H25, H26, H29, H33 | ✅ |
| R10 | Trùng mâu thuẫn → Cần kiểm tra lại | `app/rules/group.py` | `test_group.py::test_bgt002_conflict_lists_glucose_112_118`; e2e_sample BGT-002; e2e_hidden H31 | ✅ |
| R11 (Should) | Trùng y hệt gộp một | `app/rules/group.py` | `test_group.py::test_identical_rows_merged_with_note`; e2e_hidden H30 | ✅ |
| R12 (Should) | Nghi nhầm khách | `app/rules/group.py` | `test_group.py::test_identity_conflict_flags_all_groups` | ✅ |
| R13 | Thứ tự trạng thái, đủ lý do | `app/rules/pipeline.py` | `test_pipeline_dirty.py::test_missing_and_invalid_lists_both`; e2e_hidden H34 | ✅ |
| R14 | Kết quả tệp mẫu | `app/rules/pipeline.py` | `test_pipeline_sample.py::test_sample_statuses`; e2e_sample | ✅ |
| R15 | Tuổi theo năm sinh | `app/rules/phenoage.py` | `test_phenoage.py::test_bgt001` (58,61) | ✅ |
| R16 | Tuổi sinh học (48,4 / 70,4) | `app/rules/phenoage.py` | `test_phenoage.py::test_bgt001`, `test_bgt002_glucose112`; e2e_hidden H01 = 48,4 | ✅ |
| R17 | Phép tính lỗi không crash; tuổi vô lý → kiểm tra lại | `app/rules/phenoage.py`, `pipeline.py` | `test_pipeline_dirty.py::test_calc_error`, age tests; e2e_hidden H35 | ✅ |
| R18 | Cờ §4.4 (biên chính xác) | `app/rules/flags.py` | `test_flags.py::test_flag_boundaries`, `test_flags_on_converted_decimal`; e2e_hidden H09–H14 | ✅ |
| R19 | Trang nhập tệp | `app/web/main.py`, `upload.html` | `test_web_pages.py::test_upload_form`; Chrome | ✅ |
| R20 | Bảng danh sách | `clients.html` | `test_web_pages.py::test_clients_rows_and_report_link_only_ready`; Chrome | ✅ |
| R21 | Báo cáo 1 trang A4 | `app/report/view.py`, `report.html` | `test_report.py` (content, 001, 004); `scripts/make_pdfs.sh` 3 × 1 trang; mở PDF xem bằng mắt | ✅ |
| R22 | Lời văn, không từ cấm, thân ≥ 12pt | `app/report/texts.py` | `test_view.py::test_all_texts_free_of_banned_words`; `test_report.py::test_no_font_size_below_12pt` | ✅ |
| R23 | Không PII trong URL/log | `app/web/main.py`, `logging_setup.py` | `test_web_flow.py::test_no_pii_in_logs`, `test_clients_hrefs_have_no_names`; e2e_hidden kiểm link | ✅ |
| R24 | Chạy một lệnh | `run.sh`, `Mo-ung-dung.command`, `Mo-ung-dung.bat` | clone sạch: `./run.sh` → healthz ok (macOS). `Mo-ung-dung.bat` (Windows) **chưa chạy thử** | ⚠️ |
| R25 | Test tính toán và phân loại | `tests/`, `scripts/e2e_*.py` | 160 passed; e2e 39/39 | ✅ |
| R26 | Commit theo từng bước | git | `git log --oneline master..feat/app` | ✅ |
| R27 | 3 PDF, video, GHI-CHU | `deliverables/`, `GHI-CHU.md` | 3 PDF có. **Video chưa quay.** GHI-CHU còn 1 chỗ `TODO(bạn)` | ⚠️ |

## Chưa làm / tiếp theo
- **Video ≤ 5 phút:** chưa quay; kịch bản ở `DEMO_FLOWS.md`.
- **Windows:** `Mo-ung-dung.bat` chưa được chạy thử trên máy Windows; bản này luôn dùng cổng 8000.
- **Font:** Be Vietnam Pro tải từ Google Fonts; máy offline dùng font hệ thống (PDF nộp đã in sẵn).
- **Điểm cộng chưa làm:** màn hình bác sĩ + Duyệt, đoạn diễn giải AI, song ngữ, Docker.
- Lưu trong bộ nhớ: tắt app là mất danh sách; chưa có PostgreSQL.
