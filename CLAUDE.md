# Project context (fill in after /dev-init; the /dev-* commands read this)
- Goal / brief: data/de-bai.pdf (sample input: data/lab_batch.csv). Web app: CSV xét nghiệm máu → bảng phân loại (Sẵn sàng / Thiếu dữ liệu / Cần kiểm tra lại + lý do) → báo cáo 1 trang A4 cho khách Sẵn sàng. Không bịa, không tự sửa số; nghi ngờ → Cần kiểm tra lại. Sẽ bị chấm bằng một CSV ẩn cùng định dạng.
- Current focus: rule phân loại / validate trước (parse, đơn vị, miền hợp lý, trùng lặp, cờ), và cấu trúc code dễ bảo trì (rule tách riêng khỏi web/UI); UI quyết định sau.
- Time budget: none (đề gốc: tối đa 4 giờ)
- Must-show in the demo: nhập CSV → xem danh sách + lý do → mở và in PDF một báo cáo → kể một quyết định khó
- Quality metric (if any): BGT-001 tuổi 58,61 / tuổi sinh học 48,4; BGT-002 (glucose 112) 67,14 / 70,4. Tệp mẫu: 001,003,004 Sẵn sàng; 006 Thiếu (RDW); 002,005,007 Cần kiểm tra lại. 004 có 3 cờ.
- Ship target: public GitHub repo (do not push without asking me)
- Reviewers / share with: hiring team (địa chỉ ở mục 3 của đề)  (never invite or send without asking me)
- Extra deliverables: 3 PDF (BGT-001, 003, 004) in từ app; video ≤5 phút; README (1 lệnh chạy + chạy test); GHI-CHU.md ≤2 trang; test tự động cho tính toán + phân loại; commit theo từng bước

# Rules for agents in this repo
- Follow PLAN.md. Do not change contracts (types, state machine, schema, LLM interface) without asking.
- TDD: write the failing test first, then the code. Run tests and show output before claiming done.
- One task = one commit; message references requirement IDs (e.g. "feat(R3,R5): ...").
- Never commit .env, databases, node_modules, build output.
- LLM output is untrusted: always validate before use. Never fail silently.
- Keep it small. Do not add features that are not in REQUIREMENTS.md.
- Write specs into REQUIREMENTS.md / ARCHITECTURE.md / PLAN.md (not docs/superpowers/specs/).

# UI (the demo is judged on screen — keep it readable)
- Every web page shares one base layout with one small inline <style> block. No CSS framework, no build step, no JS framework.
- Base look: system-ui font, line-height 1.5, light grey page (#f6f6f4), dark navy top nav (#1f3a5f) with white links and Sign out on the right, content max-width ~72rem centred with padding.
- Tables: full width, white, 1px light borders, padded cells, shaded header, zebra rows. Forms: inputs and buttons use the page font, padded, rounded 4px.
- Show state at a glance: status/flag badges (coloured pill per state, e.g. green = done, amber = needs a person, red = not graded / error, grey = superseded/late), and a clear banner when running on a fake/mock LLM.
- Browsers get a styled HTML page for 4xx/5xx errors (keep the nav, link back); API clients keep JSON errors. Never show a raw stack trace or JSON to a browser.
- Labels in plain words a recruiter understands; each page has an h1 saying what it is, and an empty state ("No answers need review").
- Keep a DEMO_FLOWS.md in the root (one section per flow: URL/command, then numbered steps "target text → label (R-ID)") and a reset command for clean demo data, so the /demo-ui-flows skill can walk through it.
