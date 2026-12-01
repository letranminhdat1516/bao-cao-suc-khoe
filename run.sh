#!/usr/bin/env bash
# Mở ứng dụng: tạo môi trường Python (lần đầu), chạy server, tự mở trình duyệt.
set -e
cd "$(dirname "$0")"

PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "Cần Python 3.11 trở lên." >&2
  echo "Tải tại https://www.python.org/downloads/ , cài xong chạy lại." >&2
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Lần đầu chạy: đang chuẩn bị môi trường (khoảng 1 phút)..."
  "$PY" -m venv .venv
fi
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt

# Chọn cổng trống, ưu tiên 8000.
PORT=$(.venv/bin/python - <<'EOF'
import socket
for p in range(8000, 8021):
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", p)); print(p); break
    except OSError:
        pass
    finally:
        s.close()
EOF
)
if [ -z "$PORT" ]; then echo "Không tìm được cổng trống (8000–8020)." >&2; exit 1; fi
URL="http://127.0.0.1:$PORT"

# Đợi server lên rồi mở trình duyệt (bỏ qua nếu NO_BROWSER=1).
if [ "${NO_BROWSER:-0}" != "1" ]; then
  (
    for _ in $(seq 1 30); do
      if curl -fs "$URL/healthz" >/dev/null 2>&1; then
        if command -v open >/dev/null 2>&1; then open "$URL"
        elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL" >/dev/null 2>&1
        fi
        break
      fi
      sleep 0.5
    done
  ) &
fi

echo ""
echo "Ứng dụng đang chạy tại $URL"
echo "Đóng cửa sổ này (hoặc bấm Ctrl+C) để tắt."
echo ""
exec .venv/bin/uvicorn app.web.main:app --host 127.0.0.1 --port "$PORT"
