# Demo flows (used by the `/demo-ui-flows` skill)

## Setup
- Base URL: `http://127.0.0.1:8000`
- Start: bấm đúp `Mo-ung-dung.command` (macOS) / `Mo-ung-dung.bat` (Windows), hoặc `./run.sh` — trình duyệt tự mở
- Reset before a full run: restart the server (dữ liệu nằm trong bộ nhớ)
- Login: none

## Flow 1 — Nhập tệp
URL: `/`
1. "Chọn tệp" → data/lab_batch.csv
2. "Nhập tệp" → chuyển sang danh sách 7 hồ sơ (R19)

## Flow 2 — Danh sách
URL: `/clients`
1. BGT-002 row → mâu thuẫn glucose 112/118 (R10)
2. BGT-005 row → '<0.2' không phải số (R4)
3. BGT-006 row → Thiếu RDW (R3)
4. BGT-007 row → Glucose 52 ngoài miền (R7)
5. Mở trang báo cáo `/report/BGT-003/2026-11-22` → hàng CRP hiện "4 mg/L" (tệp ghi 0,4 mg/dL, đã quy đổi) (R6)

## Flow 2b — Bác sĩ duyệt
URL: `/doctor/BGT-004/2026-11-22`
1. Bảng "Số liệu gốc và sau quy đổi" → giá trị và đơn vị gốc, cờ (R28)
2. "Tuổi sinh học" kèm ghi chú PhenoAge → chỉ có ở màn hình bác sĩ (R28)
3. Nút "Duyệt" → báo cáo mới mở và in được (R28)

## Flow 3 — Báo cáo & in
URL: `/report/BGT-004/2026-11-22`
1. Thanh so sánh tuổi → tuổi sinh học và chênh lệch (R21)
2. 3 cờ (glucose, CRP, RDW) → điều nên trao đổi với bác sĩ (R18)
3. Câu lưu ý cuối trang → thông tin tham khảo, không phải chẩn đoán (R22)
4. "In báo cáo" → PDF 1 trang (R21)

## Flow 4 — Quyết định khó
Talking point (không cần thao tác): BGT-002 có hai dòng cùng ngày nhưng glucose 112 và 118. App từ chối chọn một số, ghi "Cần kiểm tra lại" và không tự sửa số (R10).
