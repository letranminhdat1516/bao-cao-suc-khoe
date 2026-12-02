# Requirements

Brief: `data/de-bai.pdf` (§ = mục trong đề). Sample input: `data/lab_batch.csv`.
Nguyên tắc gốc (§4.1): **không bịa, không tự sửa số liệu; khi nghi ngờ → "Cần kiểm tra lại" + lý do rõ.** Sẽ bị chấm bằng một CSV ẩn cùng định dạng.

## A. Đọc tệp & phân loại (trọng tâm)

| ID | Requirement | Source (brief line) | Acceptance criterion | MoSCoW | Fake/simplify? |
|---|---|---|---|---|---|
| R1 | Đọc CSV bền: UTF-8 có/không BOM, CRLF/LF, trim khoảng trắng mỗi ô, bỏ dòng trống | §4.1 "tệp khác cùng định dạng" | Test: cùng nội dung lưu BOM+CRLF+khoảng trắng thừa cho ra kết quả giống hệt tệp gốc | Must | — |
| R2 | Tệp sai cấu trúc (thiếu cột bắt buộc, không phải CSV, rỗng) → báo lỗi cả tệp bằng lời, không crash | §4.1 | Test: tệp thiếu cột `rdw_pct` → thông báo "Tệp thiếu cột: rdw_pct", HTTP 200/400 có trang lỗi, không stack trace | Must | — |
| R3 | Ô trống ở 9 chỉ số, `dob`, `sample_date` → **Thiếu dữ liệu**, liệt kê tên chỉ số thiếu | §2.1.2, §4.1 "Ô trống nghĩa là thiếu" | BGT-006 → "Thiếu dữ liệu: RDW" | Must | — |
| R4 | Giá trị không phải số dương hợp lệ (`<0.2`, `>300`, chữ, `5,2`, số âm…) → **Cần kiểm tra lại**, trích nguyên văn giá trị gốc; không thay bằng số khác | §4.1 "không bịa" | BGT-005 → "CRP có giá trị '<0.2' không phải số đo cụ thể" | Must | — |
| R5 | Đơn vị: không phân biệt hoa/thường, trim, `umol/L` = `µmol/L` (cả U+00B5 và U+03BC). Đơn vị ngoài bảng §4.2, hoặc có giá trị mà thiếu đơn vị → **Cần kiểm tra lại** | §4.2 | Test bảng: `" G/DL "` nhận; `μmol/l` nhận; `mg%` → Cần kiểm tra lại "Albumin: đơn vị 'mg%' không được nhận" | Must | — |
| R6 | Quy đổi về đơn vị chuẩn đúng hệ số: g/dL×10, mg/dL×88,42, mg/dL÷18,016, CRP mg/dL×10 | §4.2 | BGT-003 CRP 0,4 mg/dL → 4,0 mg/L; BGT-002 creatinine 1,1 mg/dL → 97,262 µmol/L | Must | — |
| R7 | Kiểm miền hợp lý §4.4 (tính cả hai đầu) **sau quy đổi**; ngoài miền → **Cần kiểm tra lại**, nêu giá trị + miền, không tính tuổi sinh học | §4.4 | BGT-007 → "Glucose 52 mmol/L ngoài miền hợp lý 2–30"; giá trị đúng bằng biên (vd. albumin 20) là hợp lệ | Must | — |
| R8 | Ngày: sai định dạng YYYY-MM-DD / ngày không tồn tại / ngày lấy máu trước ngày sinh / ngày lấy máu sau ngày nhập tệp → **Cần kiểm tra lại** | §4.1, §4.3 | Test: `2026-02-30`, sample < dob đều ra Cần kiểm tra lại có lý do | Must | — |
| R9 | `client_code` trống, hoặc `sex` không phải F/M → **Cần kiểm tra lại** | §4.1 bảng cột | Test tương ứng | Must | Giả định Q2 |
| R10 | Trùng lặp theo khóa (client_code, sample_date): khác nhau ở bất kỳ ô nào → một dòng **Cần kiểm tra lại**, nêu ô nào lệch và các giá trị (vd. "2 dòng mâu thuẫn: glucose 112 / 118 mg/dL") | §4.1 "không tự sửa" | BGT-002 → Cần kiểm tra lại, không có báo cáo | Must | — |
| R11 | Trùng lặp y hệt từng ô → gộp thành một, ghi chú "có N dòng trùng y hệt" | §4.1 | Test: 2 dòng giống hệt → 1 hồ sơ, trạng thái theo nội dung | Should | Giả định Q1 |
| R12 | Cùng client_code nhưng khác họ tên/dob/giới giữa các dòng → **Cần kiểm tra lại** (nghi nhầm khách) | §4.6 tinh thần dữ liệu thật | Test tương ứng | Should | — |
| R13 | Thứ tự trạng thái: có lỗi "kiểm tra lại" → Cần kiểm tra lại; else có ô thiếu → Thiếu dữ liệu; else Sẵn sàng. **Luôn liệt kê đủ mọi lý do** | §2.1.2 | Test: hồ sơ vừa thiếu RDW vừa glucose 52 → Cần kiểm tra lại, lý do có cả hai | Must | — |
| R14 | Kết quả tệp mẫu đúng: 001,003,004 Sẵn sàng; 006 Thiếu (RDW); 002,005,007 Cần kiểm tra lại | §2.1, §3 (PDF chỉ 001/003/004) | Test end-to-end trên `data/lab_batch.csv` | Must | — |

## B. Tính toán

| ID | Requirement | Source (brief line) | Acceptance criterion | MoSCoW | Fake/simplify? |
|---|---|---|---|---|---|
| R15 | Tuổi = (sample_date − dob) ngày ÷ 365,25, không làm tròn khi tính | §4.3 | BGT-001 → 58,61 (hiển thị 2 số lẻ) | Must | — |
| R16 | Tuổi sinh học theo đúng công thức §4.3 (mẫu số 0,090165; CRP mg/L ÷ 10), chỉ làm tròn khi hiển thị (1 số lẻ); chênh lệch = sinh học − năm sinh | §4.3 | BGT-001 → 48,4; BGT-002 (glucose 112) → 70,4; test dùng giá trị không làm tròn với dung sai 0,05 | Must | — |
| R17 | Chỉ tính khi hồ sơ Sẵn sàng; nếu phép tính vẫn lỗi số học (M ≥ 1, log ≤ 0) → Cần kiểm tra lại, không crash | §4.4 | Test: đầu vào cực trị không ném exception | Must | — |
| R18 | Cờ §4.4 trên giá trị đã quy đổi: albumin **< 35**, glucose **≥ 7,0**, CRP **> 5**, RDW **≥ 14,5**; so sánh không bị sai số dấu phẩy động ở biên | §4.4 | BGT-004 có đúng 3 cờ (glucose, CRP, RDW); test biên: glucose 126,112 mg/dL → 7,0 → có cờ; CRP 0,5 mg/dL → 5,0 → không cờ | Must | — |

## C. Giao diện & báo cáo

| ID | Requirement | Source (brief line) | Acceptance criterion | MoSCoW | Fake/simplify? |
|---|---|---|---|---|---|
| R19 | Trang nhập tệp: chọn CSV, bấm Nhập | §2.1.1 | Demo: upload `lab_batch.csv` → chuyển sang danh sách | Must | — |
| R20 | Bảng danh sách: mã khách, ngày lấy mẫu, trạng thái (badge màu), lý do; Sẵn sàng có link mở báo cáo | §2.1.2 | Demo: 7 dòng, đúng trạng thái R14 | Must | — |
| R21 | Báo cáo 1 trang A4, in PDF từ trình duyệt không vỡ: tuổi năm sinh, tuổi sinh học, chênh lệch + thanh so sánh trực quan; 9 chỉ số đơn vị chuẩn + 1 dòng giải thích dễ hiểu mỗi chỉ số; mục "Điều nên trao đổi với bác sĩ" từ cờ (không cờ → câu trung tính); câu lưu ý "thông tin tham khảo, không phải chẩn đoán" | §2.1.3 | In 001/003/004 ra PDF đúng 1 trang; checklist nội dung | Must | — |
| R22 | Quy tắc lời văn: xưng Anh/Chị, câu ngắn, thân ≥12pt; không có "PhenoAge"/tên thang đo; không có "trẻ hóa", "đảo ngược tuổi", "chống lão hóa", "anti-aging"; không chẩn đoán, không gây hoảng | §4.5 | Test tự động quét HTML báo cáo cả 3 khách: không chứa từ cấm; CSS body ≥12pt | Must | — |
| R23 | PII: URL dùng mã khách (+ ngày), không họ tên; log không ghi họ tên/SĐT; không commit dữ liệu sinh ra khi chạy, khóa, mật khẩu | §4.6 | URL dạng `/report/BGT-001/2026-11-20`; grep log khi chạy tệp mẫu không thấy tên/SĐT; `.gitignore` | Must | — |

## D. Đóng gói & nộp bài

| ID | Requirement | Source (brief line) | Acceptance criterion | MoSCoW | Fake/simplify? |
|---|---|---|---|---|---|
| R24 | Chạy bằng một lệnh, ghi trong README; README có lệnh chạy test | §2.1.4, §3 | Máy sạch có Python: làm theo README chạy được | Must | — |
| R25 | Test tự động cho tính toán (R15–R18) và phân loại (R1–R14) | §3 | `pytest` xanh | Must | — |
| R26 | Commit theo từng bước | §3 | `git log` nhiều commit có nghĩa | Must | — |
| R27 | 3 PDF BGT-001/003/004 in từ app; video ≤5 phút; GHI-CHU.md ≤2 trang đủ 4 ý | §3 | File có trong repo/thư nộp | Must | — |

## E. Điểm cộng (chỉ khi phần trên đã tốt)

| ID | Requirement | Source (brief line) | Acceptance criterion | MoSCoW | Fake/simplify? |
|---|---|---|---|---|---|
| R28 | Màn hình bác sĩ: số liệu + đơn vị gốc, cờ, công thức; bấm "Duyệt" thì báo cáo mới in được | §2.2 | Chưa duyệt → trang báo cáo hiện "Chưa được bác sĩ duyệt", không in | Could → đã làm | Duyệt lưu trong bộ nhớ hoặc PostgreSQL, không đăng nhập |
| R29 | Docker | §2.2 | `docker compose up` chạy được (kèm PostgreSQL) | Could → đã làm | — |
| R30 | Song ngữ Việt–Anh | §2.2 | Bật `?lang=en` | Won't → đã làm | — |
| R31 | Đoạn diễn giải do AI viết, mọi con số có trong dữ liệu, đầu vào giống → đầu ra giống | §2.2 | Bộ kiểm số + cache; Ollama local | Won't → đã làm cơ chế | Model 3B chưa đạt chuẩn |

## Faked / simplified / left out (and why)
- **Lưu trữ trong bộ nhớ, chỉ giữ lần nhập gần nhất** (không PostgreSQL): đề không yêu cầu lưu; ít phụ thuộc hơn = chạy một lệnh chắc chắn hơn.
- **Không đăng nhập** (kể cả màn hình bác sĩ nếu làm): app chạy trên máy người chấm, không có người dùng thật.
- **In PDF bằng chức năng in của trình duyệt** (không thư viện PDF phía server): đề nói "in ra PDF từ trình duyệt".
- **Không tự sửa / suy đoán số** (vd. 52 → 5,2; `<0.2` → 0,2): cấm rõ trong §4.1.
- **R30 song ngữ, R31 AI diễn giải:** làm sau cùng, khi mọi Must đã xong. Đoạn AI chỉ hiện khi qua bộ kiểm số.
- **Không kiểm tra tuổi < 50**: đề nói phòng khám cho người từ 50 tuổi nhưng không ra rule; công thức vẫn tính được → không chặn, chỉ ghi trong GHI-CHU.

## Open questions / assumptions
- **Q1 (R11)** Hai dòng giống hệt nhau từng ô: giả định **gộp làm một** + ghi chú, vì không có số nào bị chọn hay sửa. Phương án khác: cũng đưa về Cần kiểm tra lại.
- **Q2 (R9)** `sex` có giá trị nhưng không phải F/M (vd. "Nam"): giả định **Cần kiểm tra lại** (trống = Thiếu dữ liệu) dù công thức không dùng giới — vì cột được định nghĩa là F/M.
- **Q3 (R4)** `<0.2`: giả định **Cần kiểm tra lại** (có giá trị nhưng không dùng được), không phải "Thiếu dữ liệu".
- **Q4 (R8)** "Ngày lấy máu ở tương lai" so với ngày nhập tệp → Cần kiểm tra lại.
- **Q5 (R28)** Có làm màn hình bác sĩ + nút Duyệt không? Giả định: chỉ làm sau khi mọi Must xong.
- **A1** Stack: Python + FastAPI + Jinja2 (đề khuyến khích Python/FastAPI).
- **A2** Một client có thể có nhiều lần xét nghiệm khác ngày → mỗi (mã, ngày) là một hồ sơ riêng.
- **A3** Tuổi tính từ ngày sinh nằm ngoài 18–120, hoặc tuổi sinh học tính ra ≤ 0, coi là số liệu đáng ngờ → **Cần kiểm tra lại** (không in tuổi sinh học).
