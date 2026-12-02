# Ghi chú bài làm

## 1. Tình huống dữ liệu khó và cách xử lý

Tôi không đoán và không sửa số. Hồ sơ nào nghi ngờ thì để "Cần kiểm tra lại" và ghi rõ lý do; hồ sơ vừa thiếu vừa sai thì liệt kê cả hai.

| Mã | Tình huống | Kết quả | Vì sao |
|---|---|---|---|
| BGT-002 | Hai dòng cùng mã, cùng ngày, glucose 112 và 118 mg/dL | Cần kiểm tra lại | Chọn một trong hai là tự sửa số. Đề chỉ yêu cầu PDF của 001/003/004, khớp với cách hiểu này. |
| BGT-003 | CRP 0,4 mg/dL (không phải mg/L) | Sẵn sàng (CRP = 4 mg/L) | Bẫy đơn vị: nếu quên quy đổi, 0,4 mg/L vẫn nằm trong miền hợp lý nên sai mà không báo. |
| BGT-004 | Glucose 7,8, CRP 8, RDW 14,6 | Sẵn sàng, 3 cờ | Kiểm cả ngưỡng `<`, `≥`, `>` đúng như bảng 4.4. |
| BGT-005 | CRP `<0.2` | Cần kiểm tra lại | Có giá trị nhưng không phải số đo cụ thể. Thay bằng 0,2 hay 0,1 đều là bịa. |
| BGT-006 | RDW trống | Thiếu dữ liệu: RDW | Ô trống đúng nghĩa thiếu. |
| BGT-007 | Glucose 52 mmol/L | Cần kiểm tra lại | Ngoài miền 2–30. Có thể là 5,2 gõ nhầm, nhưng không được tự sửa. Nếu không chặn trước, công thức cho M = 1 rồi ln(0) và chương trình sập. |

Cho tệp ẩn, tôi viết test cho những thứ tệp thật hay gặp: BOM và xuống dòng CRLF (Excel), khoảng trắng thừa, header viết hoa hoặc đổi thứ tự cột, cột trùng tên, `µ` và `μ` (hai ký tự khác nhau), đơn vị lạ hoặc bỏ trống, `5,2`, số âm, `1e3`, chữ số không phải ASCII, ngày 30/02, ngày lấy máu trước ngày sinh hoặc ở tương lai, tuổi tính ra dưới 18 hoặc trên 120 (gần như chắc chắn gõ nhầm ngày sinh), họ tên hoặc giới tính bỏ trống, giới tính không phải F/M, một khách nhiều ngày lấy mẫu, dòng trùng y hệt (gộp lại, có ghi chú), cùng mã nhưng khác họ tên hoặc ngày sinh, mã khách trống. Tệp không phải UTF-8 hoặc thiếu cột thì báo lỗi cả tệp bằng câu tiếng Việt, không sập.

## 2. Kiểm tra con số bằng cách nào

- Trước khi viết code, tôi chạy công thức bằng một script nháp trên tệp mẫu. BGT-001 ra tuổi 58,61 và tuổi sinh học 48,4; BGT-002 (dòng glucose 112) ra 67,14 và 70,4. Cả hai khớp mốc của đề và nằm trong test tự động.
- Quy đổi, miền hợp lý và cờ dùng `Decimal` thay cho float. Lý do: `0.145 * 100` trong float ra `14.499999999999998`, nghĩa là RDW 14,5 có thể không bật cờ. Glucose quy đổi bằng phép chia cho 18,016, không nhân với 1/18,016, để 126,112 mg/dL ra đúng 7,0. Có test cho từng biên.
- Test chạy end-to-end trên `data/lab_batch.csv`: 7 hồ sơ, đúng trạng thái và đúng số. Bản lưu dạng BOM + CRLF + khoảng trắng thừa của cùng tệp cho kết quả y hệt.
- `scripts/make_pdfs.sh` in 3 báo cáo bằng Chrome và báo lỗi nếu PDF nào khác 1 trang. Tổng cộng có 210 test (`.venv/bin/pytest`), cộng hai script kiểm tra qua HTTP: tệp mẫu và một "tệp ẩn" tự soạn gồm 34 ca bẫy (39/39 phép kiểm đúng).

## 3. Dùng AI ra sao

Tôi dùng Claude Code. Một phiên chính lo phân tích, viết requirements, kiến trúc và kế hoạch. Mỗi task giao cho một agent con viết code theo TDD, rồi một agent khác review trước khi sang task sau. Ba phần dễ sai nhất (kiểm từng dòng, pipeline, báo cáo) được review bằng model mạnh hơn, và cuối cùng có một lượt review cả nhánh. Tôi duyệt requirements, kiến trúc và kế hoạch trước khi cho viết code.

### Ba yêu cầu quan trọng nhất (nguyên văn tôi gõ)
1. `phân tích đề bài`, kèm PDF và CSV. AI chỉ ra từng dòng trong tệp là một bẫy, và chạy thử công thức để xác nhận hai mốc của đề trước khi viết dòng code nào.
2. `forcus trước cái rule bam đầu và add, xem phân loại và sắp xêp thư code sao dễ bảo trì rồi quyết định tiếp`. Câu này dẫn tới việc tách `app/rules/` (Python thuần, không phụ thuộc web) với bảng `spec.py` khai báo đơn vị, miền và cờ. Đổi ngưỡng chỉ cần sửa một dòng.
3. `subagent thực thi rồi review từng cái`. Nhờ vậy mỗi task có một agent khác đọc lại trước khi tôi đi tiếp.

### Những lần AI sai
- Bản đầu làm tròn số trong câu báo lỗi, nên albumin 19,999 hiện thành "Albumin 20 g/L ngoài miền hợp lý 20–60", tự mâu thuẫn, còn glucose 36 mg/dL hiện "2 mmol/L". Agent review thử các giá trị sát biên thì thấy. Giờ giá trị không quy đổi được in nguyên văn, giá trị đã quy đổi thì làm tròn ra phía ngoài miền.
- Hai dòng cùng ngày, đều bỏ trống mã khách, bị gộp thành một hồ sơ và người thứ hai biến mất. Agent review tạo một tệp như vậy để chạy thử. Bây giờ mỗi dòng không có mã là một hồ sơ riêng.
- Bảng chỉ số trong báo cáo để 11pt, đề yêu cầu từ 12pt, vậy mà test vẫn xanh vì nó chỉ tìm chuỗi "12pt" trong trang. Agent review đọc CSS và xem bản PDF in thử thì thấy, kèm mấy chữ bị gãy giữa từ ("Creatini/ne", "µmol/ L"). Test hiện quét mọi cỡ chữ trong CSS, và tôi in lại để kiểm.
- Lượt review cuối thử thêm hai ca: họ tên trống vẫn ra "Sẵn sàng" và in báo cáo không tên; ngày sinh trùng ngày lấy máu cho ra tuổi sinh học −3,9. Họ tên trống giờ là thiếu dữ liệu. Tuổi ngoài 18–120 hoặc tuổi sinh học ≤ 0 thì chuyển "Cần kiểm tra lại". Đề không cho ngưỡng tuổi, nên 18–120 là giả định của tôi (ghi trong REQUIREMENTS.md).
- Model AI chạy trên máy (qwen2.5:3b) viết đoạn diễn giải lẫn từ tiếng Indonesia ("tahun", "dan") và quá 3 câu. Bộ kiểm loại hết, không đoạn sai nào lên báo cáo; tôi đổi mặc định sang qwen2.5:7b, đoạn của cả 4 ca thử đều qua và chạy lại ra y hệt.
- Kế hoạch do chính AI viết lưu hệ số glucose là 1/18,016, một số thập phân vô hạn nên bị làm tròn ngầm. Agent review bắt được, nên tôi đổi sang phép chia cho 18,016.

### Dữ liệu đã đưa vào công cụ nào
Chỉ có PDF đề bài và `lab_batch.csv` (toàn bộ hư cấu), đưa vào Claude Code. Video demo (`deliverables/video-demo.mp4`) được dựng bằng code: Playwright quay app chạy thật, lời đọc tiếng Việt do công cụ chuyển văn bản thành giọng nói (Microsoft Edge TTS, giọng NamMinh) đọc từ lời thoại soạn sẵn, không phải giọng tôi thu. Không có khóa API hay dữ liệu thật nào. Log của app không ghi họ tên hay số điện thoại, và có test kiểm điều này.

## 4. Nếu có thêm một ngày

Màn hình bác sĩ, báo cáo song ngữ, Docker kèm PostgreSQL và đoạn diễn giải AI (có bộ kiểm số) đã làm xong ở cuối bài. Việc tiếp theo:

- Đăng nhập cho bác sĩ, để mỗi lần duyệt gắn với một người cụ thể.
- Đánh dấu nhẹ các chỉ số có cờ ngay trong bảng của báo cáo.
- Đưa phần in PDF và đếm trang vào CI, thay cho script chạy tay.
