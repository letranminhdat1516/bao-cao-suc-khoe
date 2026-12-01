#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3,11))'; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then echo "Cần Python 3.11 trở lên" >&2; exit 1; fi
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt
exec .venv/bin/uvicorn app.web.main:app --host 127.0.0.1 --port 8000
