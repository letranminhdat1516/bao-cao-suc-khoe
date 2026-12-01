# Notes (my own reading of the brief and data)

## Data observations
- `data/lab_batch.csv`: UTF-8, không BOM, LF, 8 dòng dữ liệu (7 mã khách), tên ở dạng NFC.
- Chạy thử công thức (script ngoài repo): BGT-001 58,61 → 48,4 ✅; BGT-002 (glucose 112) 67,14 → 70,4 ✅; BGT-003 54,88 → 41,0; BGT-004 71,43 → 86,4.
- BGT-002 xuất hiện 2 lần cùng ngày, glucose 112 vs 118 mg/dL → mâu thuẫn.
- BGT-003 CRP 0,4 **mg/dL** → 4 mg/L (bẫy: quên quy đổi vẫn nằm trong miền, sai mà không báo).
- BGT-004 glucose 7,8 / CRP 8,0 / RDW 14,6 → 3 cờ; albumin 39 không cờ.
- BGT-005 CRP `<0.2` → giá trị bị chặn dưới, không phải số.
- BGT-006 RDW trống.
- BGT-007 glucose 52 mmol/L → ngoài miền; nếu không chặn trước, công thức cho M=1 → ln(0) → crash.

## Questions / assumptions
Xem REQUIREMENTS.md mục "Open questions / assumptions".
