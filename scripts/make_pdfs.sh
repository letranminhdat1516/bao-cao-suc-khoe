#!/usr/bin/env bash
# Xuat 3 bao cao PDF (BGT-001/003/004) bang Chrome headless.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT=8011
BASE="http://127.0.0.1:$PORT"

if [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
  CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
elif command -v google-chrome >/dev/null; then CHROME=google-chrome
elif command -v chromium >/dev/null; then CHROME=chromium
else echo "Khong tim thay Chrome/Chromium" >&2; exit 1; fi

mkdir -p deliverables
.venv/bin/uvicorn app.web.main:app --host 127.0.0.1 --port "$PORT" --log-level warning &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null || true' EXIT

for _ in $(seq 1 50); do
  curl -fs "$BASE/healthz" >/dev/null 2>&1 && break
  sleep 0.2
done
curl -fs "$BASE/healthz" >/dev/null || { echo "Server khong len" >&2; exit 1; }

curl -fs -o /dev/null -F "file=@data/lab_batch.csv" "$BASE/import"
# the doctor approves the three reports first (a report is only printable after approval)
# same order as the real flow: AI paragraph first (skipped quietly if Ollama is not running), then approval
for r in BGT-001/2026-11-20 BGT-003/2026-11-22 BGT-004/2026-11-22; do
  curl -fs -o /dev/null --max-time 300 -X POST "$BASE/doctor/$r/narrative" || true
  curl -fs -o /dev/null -X POST "$BASE/doctor/$r/approve"
done

rm -f deliverables/BGT-001.pdf deliverables/BGT-003.pdf deliverables/BGT-004.pdf
CHROME_LOG=$(mktemp)
trap 'kill $SERVER_PID 2>/dev/null || true; rm -f "$CHROME_LOG"' EXIT
print_pdf() { # code date
  if ! "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="deliverables/$1.pdf" "$BASE/report/$1/$2" >/dev/null 2>"$CHROME_LOG"; then
    echo "Chrome loi khi in $1:" >&2; cat "$CHROME_LOG" >&2; exit 1
  fi
}
print_pdf BGT-001 2026-11-20
print_pdf BGT-003 2026-11-22
print_pdf BGT-004 2026-11-22

bad=0
for f in BGT-001 BGT-003 BGT-004; do
  n=$(.venv/bin/python -c "import re,sys; print(len(re.findall(rb'/Type\s*/Page(?![s\w])', open(sys.argv[1],'rb').read())))" "deliverables/$f.pdf")
  echo "$f.pdf: $n trang"
  [ "$n" = "1" ] || bad=1
done
exit $bad
