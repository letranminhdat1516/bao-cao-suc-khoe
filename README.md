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
.venv/bin/pytest   # 152 test
```
`.venv` do `run.sh` tạo ở lần chạy đầu; hoặc tự tạo: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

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
| ID | Nội dung | Code | Test |
|---|---|---|---|
| R1 | Đọc CSV bền (BOM, CRLF, khoảng trắng, dòng trống) | `app/rules/parse.py` | `tests/test_parse.py` (test_bom_crlf_whitespace_same_as_clean, test_blank_lines_skipped), `tests/test_pipeline_dirty.py::test_dirty_bom_crlf_same_as_sample` |
| R2 | Tệp sai cấu trúc báo bằng lời | `app/rules/parse.py`, `app/web/main.py` | `test_parse.py::test_missing_column_message`, `test_empty_and_header_only`, `test_not_utf8`; `test_web_flow.py::test_validation_error_is_html`, `test_empty_file_with_name` |
| R3 | Ô trống = Thiếu dữ liệu | `app/rules/validate.py` | `test_validate.py::test_empty_rdw_missing`, `test_date_missing`; `test_pipeline_sample.py::test_sample_statuses` |
| R4 | Giá trị không phải số | `app/rules/validate.py` | `test_validate.py::test_less_than_value_invalid`, `test_not_a_number`, `test_non_ascii_digits_rejected` |
| R5 | Chuẩn hóa/nhận đơn vị | `app/rules/spec.py`, `validate.py` | `test_spec.py::test_normalize_unit`, `test_accepted_units_all_convert_and_glucose_divisor_only`; `test_validate.py::test_unit_case_space`, `test_unit_case_space_mu`, `test_unit_unknown`, `test_unit_missing` |
| R6 | Quy đổi đơn vị đúng hệ số | `app/rules/spec.py` (`convert`) | `test_spec.py::test_convert_exact`; `test_validate.py::test_crp_mg_dl_converted`, `test_creatinine_mg_dl_happy` |
| R7 | Kiểm miền sau quy đổi | `app/rules/validate.py`, `spec.py` | `test_validate.py::test_glucose_52_out_of_range`, `test_range_bounds_inclusive`, `test_out_of_range_converted_message`; `test_spec.py::test_ranges_and_flags_match_brief` |
| R8 | Kiểm ngày | `app/rules/validate.py` | `test_validate.py::test_dates_invalid`, `test_sample_today_ok`, `test_bad_sample_date_skips_comparisons` |
| R9 | Mã khách, giới tính | `app/rules/validate.py` | `test_validate.py::test_sex_invalid`, `test_code_missing` |
| R10 | Trùng mâu thuẫn | `app/rules/group.py` | `test_group.py::test_bgt002_conflict_lists_glucose_112_118`, `test_conflict_message_no_name_phone` |
| R11 (Should) | Trùng y hệt gộp một | `app/rules/group.py` | `test_group.py::test_identical_rows_merged_with_note`; `test_pipeline_dirty.py::test_identical_dup_merged` |
| R12 (Should) | Nghi nhầm khách | `app/rules/group.py` | `test_group.py::test_identity_conflict_flags_all_groups`; `test_pipeline_dirty.py::test_identity_conflict` |
| R13 | Thứ tự trạng thái, đủ lý do | `app/rules/pipeline.py` | `test_validate.py::test_collects_all_issues`; `test_pipeline_dirty.py::test_missing_and_invalid_lists_both` |
| R14 | Kết quả tệp mẫu | `app/rules/pipeline.py` | `test_pipeline_sample.py::test_sample_statuses`, `test_sample_numbers`, `test_other_issue_codes` |
| R15 | Tuổi theo năm sinh | `app/rules/phenoage.py` | `test_pipeline_sample.py::test_sample_numbers`; `test_view.py::test_view_bgt001_numbers` |
| R16 | Tuổi sinh học | `app/rules/phenoage.py` | `test_phenoage.py::test_bgt001`, `test_bgt002_glucose112` |
| R17 | Phép tính lỗi không crash | `app/rules/phenoage.py`, `pipeline.py` | `test_phenoage.py::test_extreme_raises_calcerror`; `test_pipeline_dirty.py::test_calc_error`; `test_pipeline_sample.py::test_bgt002_no_bio_age` |
| R18 | Cờ §4.4 | `app/rules/flags.py` | `test_flags.py::test_bgt004_three_flags`, `test_flag_boundaries`, `test_flags_on_converted_decimal` |
| R19 | Trang nhập tệp | `app/web/main.py`, `templates/upload.html` | `test_web_pages.py::test_upload_form`; `test_web_flow.py::test_upload_sample_then_list` |
| R20 | Bảng danh sách | `app/web/main.py`, `templates/clients.html` | `test_web_pages.py::test_clients_rows_and_report_link_only_ready`, `test_clients_empty_state` |
| R21 | Báo cáo 1 trang A4 | `app/report/view.py`, `templates/report.html` | `test_report.py::test_report_content_and_no_banned_words`, `test_report_001_has_bio_age`, `test_report_004_has_three_flags`; `test_view.py::test_view_bgt001_numbers`; PDF: `scripts/make_pdfs.sh` kiểm 1 trang |
| R22 | Lời văn, không từ cấm, thân >= 12pt | `app/report/texts.py`, `fmt.py` | `test_view.py::test_all_texts_free_of_banned_words`, `test_diff_sentence_caveat_all_branches`; `test_report.py::test_no_font_size_below_12pt` |
| R23 | Không PII trong URL/log | `app/web/main.py`, `app/logging_setup.py`, `.gitignore` | `test_web_flow.py::test_no_pii_in_logs`, `test_clients_hrefs_have_no_names`; `test_pipeline_sample.py::test_log_has_no_pii` |
| R24 | Chạy một lệnh | `run.sh`, README | kiểm tay: `./run.sh` trên bản clone sạch, `/healthz` |
| R25 | Test tính toán và phân loại | `tests/` | `.venv/bin/pytest` |
