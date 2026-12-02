# Báo cáo sức khỏe một trang

Ứng dụng web nhận tệp CSV kết quả xét nghiệm máu, kiểm từng hồ sơ, rồi in cho mỗi khách đạt chuẩn một báo cáo A4 dễ đọc với người trên 50 tuổi. App không đoán và không sửa số liệu: hồ sơ nào nghi ngờ được đưa về **Cần kiểm tra lại**, kèm lý do cụ thể.

Bài thực hành vòng 2, vị trí Junior Software Engineer (Health-Tech). Toàn bộ dữ liệu trong repo là dữ liệu hư cấu của đề.

![Python](https://img.shields.io/badge/python-3.11%2B-0b7d61) ![FastAPI](https://img.shields.io/badge/FastAPI-0.165-0b7d61) ![tests](https://img.shields.io/badge/tests-210%20passed-0b7d61) ![license](https://img.shields.io/badge/data-h%C6%B0%20c%E1%BA%A5u-55615d)

| Bản nộp | Ở đâu |
|---|---|
| 3 báo cáo PDF (BGT-001, 003, 004) | [`deliverables/`](deliverables/) |
| Video demo 2:46 | `deliverables/video-demo.mp4` (gửi kèm email, không nằm trong git) · phụ đề [`video-demo.srt`](deliverables/video-demo.srt) |
| Ghi chú bài làm | [`GHI-CHU.md`](GHI-CHU.md) |
| Yêu cầu, kiến trúc, kế hoạch | [`REQUIREMENTS.md`](REQUIREMENTS.md) · [`ARCHITECTURE.md`](ARCHITECTURE.md) · [`PLAN.md`](PLAN.md) |

## Cài trên máy mới

Làm một lần trên mỗi máy. Không cần biết lập trình.

**1. Lấy mã nguồn.** Trên trang GitHub của repo, bấm **Code**, chọn **Download ZIP**, giải nén. Hoặc dùng git:
`git clone https://github.com/letranminhdat1516/bao-cao-suc-khoe.git`

**2. Chọn một trong hai cách chạy.**

| | Cần cài | Mở app |
|---|---|---|
| **A. Python** (nhẹ, khuyên dùng) | [Python 3.11 trở lên](https://www.python.org/downloads/). Trên Windows nhớ tick **Add python.exe to PATH** | macOS: bấm đúp `Mo-ung-dung.command` (lần đầu macOS chặn thì chuột phải, chọn **Open**). Windows: bấm đúp `Mo-ung-dung.bat`. Linux hoặc Terminal: `./run.sh` |
| **B. Docker** (lưu dữ liệu lâu dài bằng PostgreSQL) | [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Mở Terminal trong thư mục repo, chạy `docker compose up --build`, rồi mở http://127.0.0.1:8000 |

Lần đầu mất khoảng một phút để cài thư viện. Cách A tự mở trình duyệt; nếu cổng 8000 bận, app tự dùng cổng kế tiếp và in địa chỉ trong cửa sổ đen.

**3. Mở trang Thiết lập** (menu **Thiết lập**, hoặc lời mời trên trang chủ ở lần đầu). Trang này:

- kiểm phiên bản Python và kiểu lưu trữ (bộ nhớ hay PostgreSQL);
- có nút **Nạp dữ liệu mẫu** để thử ngay với 7 khách của đề;
- với đoạn diễn giải AI (tùy chọn): kiểm Ollama, cho chọn model và bấm **Tải model** ngay trên giao diện, có thanh tiến độ. Chưa có Ollama thì trang chỉ chỗ tải cho macOS, Windows, Linux;
- nhắc cách in báo cáo ra PDF. In không cần cài gì thêm.

Gặp lỗi thường thấy:

| Hiện tượng | Cách xử lý |
|---|---|
| "Cần Python 3.11 trở lên" | Cài Python từ python.org, mở lại file chạy app |
| Windows báo không tìm thấy `python` | Cài lại Python và tick **Add python.exe to PATH** |
| macOS không cho mở `Mo-ung-dung.command` | Chuột phải vào file, chọn **Open**, chọn **Open** lần nữa |
| Trang Thiết lập báo "Không kết nối được PostgreSQL" (bản Docker) | Chạy lại `docker compose up --build`, đợi container `db` chạy xong |
| Mục AI báo chưa có Ollama | Bỏ qua được. Muốn dùng thì cài Ollama, quay lại trang Thiết lập, bấm **Kiểm tra lại** rồi **Tải model** |

## Cách dùng

1. **Nhập tệp:** (hoặc **Nạp dữ liệu mẫu** trên trang Thiết lập) chọn hoặc kéo thả tệp CSV (tệp mẫu `data/lab_batch.csv`), bấm **Nhập tệp**.
2. **Danh sách khách:** mỗi hồ sơ có trạng thái **Sẵn sàng**, **Thiếu dữ liệu** hoặc **Cần kiểm tra lại**, kèm lý do.
3. **Bác sĩ duyệt:** mở **Bác sĩ duyệt**, xem số liệu gốc, đơn vị gốc, giá trị sau quy đổi, miền hợp lý và các cờ, rồi bấm **Duyệt**.
4. **In báo cáo:** sau khi duyệt, mở báo cáo, chuyển tiếng Việt / English nếu cần, bấm **In báo cáo** (khổ A4).

Hai tệp sai để thử: `data/mau-du-lieu-sai.csv` (13 hồ sơ, đủ kiểu lỗi theo dòng) và `data/mau-sai-cot.csv` (thiếu cột, app từ chối cả tệp).

## Quy tắc phân loại

Trạng thái được tính từ danh sách lỗi của hồ sơ, không có bước chuyển tay:

- Có ít nhất một lỗi "sai" thì **Cần kiểm tra lại**; không có lỗi sai nhưng có ô trống thì **Thiếu dữ liệu**; còn lại là **Sẵn sàng**. Cột lý do luôn liệt kê đủ mọi lỗi.
- **Thiếu dữ liệu:** ô trống ở 9 chỉ số, họ tên, giới tính, ngày sinh hoặc ngày lấy mẫu.
- **Cần kiểm tra lại:** giá trị không phải số đo (`<0.2`, `5,2`, chữ, số âm, `1e3`); đơn vị lạ hoặc thiếu; giá trị ngoài miền hợp lý sau quy đổi (tính cả hai đầu); ngày sai hoặc ở tương lai; ngày lấy máu trước ngày sinh; giới tính khác F/M; tuổi ngoài 18–120 hoặc tuổi sinh học ≤ 0; hai dòng cùng mã, cùng ngày nhưng khác số liệu; cùng mã nhưng khác họ tên hoặc ngày sinh.
- Hai dòng giống hệt từng ô được gộp làm một, có ghi chú.
- **Cờ** (trên giá trị đã quy đổi): albumin < 35, glucose ≥ 7,0, CRP > 5, RDW ≥ 14,5.
- Quy đổi, miền và cờ dùng `Decimal`, nên biên luôn chính xác (126,112 mg/dL glucose ra đúng 7,0 mmol/L và bật cờ).

## Kiến trúc

```mermaid
flowchart LR
  CSV[Tệp CSV] --> P[parse.py<br/>BOM, CRLF, loại tệp, cột]
  P --> G[group.py<br/>trùng lặp, nhầm khách]
  G --> V[validate.py<br/>ô trống, số, đơn vị, miền, ngày]
  V --> S{pipeline.py<br/>trạng thái}
  S -- Sẵn sàng --> A[phenoage.py + flags.py<br/>tuổi sinh học, cờ]
  A --> D[Màn hình bác sĩ<br/>Duyệt]
  D --> R[Báo cáo A4<br/>Việt / Anh]
  D -. tùy chọn .-> AI[narrative.py<br/>Ollama, kiểm số]
  AI -.-> R
  S -- Thiếu / Kiểm tra lại --> L[Danh sách kèm lý do]
```

| Thư mục | Vai trò |
|---|---|
| `app/rules/` | Toàn bộ luật nghiệp vụ, Python thuần, không phụ thuộc web. Bảng `spec.py` khai báo đơn vị, hệ số, miền và cờ: đổi một ngưỡng là sửa một dòng |
| `app/report/` | Dữ liệu và lời văn báo cáo (tiếng Việt, tiếng Anh), định dạng số |
| `app/ai/` | Đoạn diễn giải AI và bộ kiểm |
| `app/web/` | FastAPI + Jinja2, lưu trữ (bộ nhớ hoặc PostgreSQL), giao diện, trang Thiết lập, font Be Vietnam Pro đóng gói sẵn |
| `tests/` | 211 test pytest (1 test PostgreSQL cần database thử) |
| `scripts/` | Kiểm tra đầu-cuối qua HTTP, xuất 3 PDF |

Hợp đồng duy nhất giữa web và luật là `process_batch(data: bytes, today: date) -> Batch`.

### Đoạn diễn giải AI

Bác sĩ bấm **Tạo đoạn diễn giải** trên màn hình bác sĩ. Model `qwen2.5:7b` (mặc định, chọn được trên trang Thiết lập) chạy trên máy qua Ollama viết hai câu cho khách. Đoạn văn chỉ được lưu và hiện trên báo cáo khi qua đủ các kiểm:

- chỉ được dùng các số tuổi, số năm chênh lệch và số trong mục cần trao đổi (ví dụ "2–4 tuần"); không số âm, không số viết bằng chữ; phải có đúng tuổi sinh học và đúng chiều "cao hơn" / "thấp hơn";
- không có từ cấm, tên bệnh hay từ gây hoảng (danh sách trong `app/ai/narrative.py`), không có từ tiếng Anh, tiếng Indonesia hay chữ Hán thường gặp, tối đa 3 câu và 300 ký tự;
- đoạn được tạo trước khi bác sĩ duyệt; báo cáo luôn kèm câu "Đây chỉ là ước tính để tham khảo." nếu đoạn văn chưa có;
- cùng đầu vào ra cùng đoạn văn: lần đầu chạy với temperature 0, các lần thử lại dùng seed cố định, và đoạn đã chấp nhận được lưu theo mã băm của dữ liệu nên mọi lần sau trả lại đúng đoạn đó (bản Docker lưu vào PostgreSQL nên giữ qua khởi động lại).

Bộ kiểm là danh sách từ và luật số, không hiểu nghĩa câu; nó chặn được các lỗi thường gặp nhưng không thay được việc bác sĩ đọc đoạn văn trước khi duyệt.

Với `qwen2.5:7b`, đoạn AI của BGT-001, BGT-003, BGT-004 và ca 4 cờ SAI-12 đều qua bộ kiểm, chạy lại ra y hệt, và có trong 3 PDF nộp bài. Model `qwen2.5:3b` nhẹ hơn nhưng trên tệp mẫu luôn bị loại (lẫn từ tiếng Indonesia, viết quá dài).

## Kiểm thử

```bash
.venv/bin/pytest                          # 210 test; thêm TEST_DATABASE_URL=postgresql://... để chạy cả test PostgreSQL
.venv/bin/python scripts/e2e_sample.py    # cần app đang chạy: tệp mẫu qua HTTP
.venv/bin/python scripts/e2e_hidden.py    # "tệp ẩn" giả lập: 34 ca bẫy, 39 phép kiểm
scripts/make_pdfs.sh                      # in 3 báo cáo bằng Chrome, báo lỗi nếu PDF nào khác 1 trang
```

`.venv` do `run.sh` tạo ở lần chạy đầu; hoặc `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`. Hai script `e2e_*` nạp tệp mới vào app và thay danh sách đang có.

Bằng chứng chạy ngày 02/12/2026:

- `pytest`: **210 passed, 1 skipped**; với `TEST_DATABASE_URL` trỏ tới một PostgreSQL tạm, test PostgreSQL cũng qua.
- `docker compose up --build`: nhập, duyệt, khởi động lại app thì báo cáo vẫn mở; POST từ trang khác bị chặn (403); tắt database thì `/healthz` trả 503 và thao tác hiện trang "Không lưu được dữ liệu".
- `e2e_sample.py`: đúng 7 trạng thái; tuổi sinh học BGT-001 = 48,4, BGT-003 = 41,0, BGT-004 = 86,4 (3 cờ); báo cáo BGT-002 trả 404.
- `e2e_hidden.py`: **39 checks, 0 failed**.
- `make_pdfs.sh`: 3 PDF, mỗi bản 1 trang. Bản tiếng Anh và ca 4 cờ kèm đoạn AI dài nhất cũng 1 trang.

## Truy vết yêu cầu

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
| R24 | Chạy một lệnh, cài trên máy mới | `run.sh`, `Mo-ung-dung.command`, `Mo-ung-dung.bat`, `compose.yaml`, trang `/setup` | Clone sạch: `./run.sh` lên, `/healthz` ok (macOS). `docker compose up --build` lên, healthz ok. `Mo-ung-dung.bat` chưa chạy trên máy Windows thật | ⚠️ |
| R25 | Test tính toán và phân loại | `tests/`, `scripts/e2e_*.py` | 210 passed; e2e 39/39 | ✅ |
| R26 | Commit theo từng bước | git | `git log --oneline master..feat/app` | ✅ |
| R27 | 3 PDF, video, GHI-CHU | `deliverables/`, `GHI-CHU.md` | 3 PDF (mỗi bản 1 trang), `video-demo.mp4` 2:46 (gửi kèm, không nằm trong git), GHI-CHU 2 trang | ✅ |
| R28 (điểm cộng) | Màn hình bác sĩ, bấm Duyệt mới in được | `app/web/main.py`, `doctor.html`, `locked.html`, `store.approve` | `test_bonus.py` (report_locked_until_doctor_approves, cannot_approve…, doctor_screen_shows_raw_values…, formula_name_never…, cross_site_post_is_refused, no_narrative_generation_after_approval) | ✅ |
| R29 (điểm cộng) | Docker + PostgreSQL | `Dockerfile`, `compose.yaml`, `app/web/store.py`, `serialize.py` | `docker compose up --build`: nhập, duyệt, khởi động lại app, báo cáo vẫn mở được; `test_bonus.py` (batch_json_roundtrip, postgres_survives_restart, db_failure_leaves_memory_unchanged) | ✅ |
| R30 (điểm cộng) | Báo cáo song ngữ Việt / Anh | `app/report/texts_en.py`, `view.py`, `report.html` | `test_bonus.py::test_english_report`, `test_english_texts_cover_every_indicator_and_flag`; bản EN in 1 trang | ✅ |
| R31 (điểm cộng) | Đoạn diễn giải AI chạy trên máy, kiểm số, tất định | `app/ai/narrative.py` | `test_bonus.py` (check_rejects ×13, same_input_same_paragraph…, bad_paragraph_is_never_stored…, model_unavailable…) | ✅ (qwen2.5:7b; 3 PDF có đoạn AI) |
## Bảo vệ thông tin cá nhân

- URL chỉ dùng mã khách và ngày, không dùng họ tên.
- Log chỉ ghi số dòng, mã khách và số hồ sơ theo trạng thái; có test kiểm log không chứa họ tên, số điện thoại.
- Không commit dữ liệu sinh ra khi chạy, khóa hay mật khẩu. PostgreSQL trong `compose.yaml` không công bố cổng ra ngoài và không có mật khẩu trong repo (dùng trust trong mạng docker; trên Linux máy chủ vẫn với tới được qua IP bridge, chấp nhận được cho máy phòng khám). Lô dữ liệu, kể cả họ tên và số điện thoại, nằm trong volume `dbdata`; xóa bằng `docker compose down -v`.
- App chỉ trả lời các tên máy `127.0.0.1`, `localhost`, `::1` (thêm tên khác qua biến `ALLOWED_HOSTS`), nên trang web lạ không dùng DNS rebinding để gọi vào được. Lệnh POST (duyệt, tạo đoạn AI, nạp mẫu, tải model) bị từ chối nếu `Origin`/`Referer` không thuộc danh sách đó.
- Server chỉ nghe `127.0.0.1`; không có đăng nhập vì app chạy trên máy phòng khám.

## Giới hạn

- `Mo-ung-dung.bat` chưa được chạy thử trên máy Windows thật.
- Đoạn AI cần Ollama và model khoảng 4,7 GB; máy không có thì báo cáo dùng câu giải thích soạn sẵn.
- `./run.sh` lưu trong bộ nhớ (tắt app là mất); bản Docker lưu vào PostgreSQL.
- Việc duyệt không gắn với tài khoản bác sĩ cụ thể, vì app chưa có đăng nhập.
