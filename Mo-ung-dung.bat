@echo off
rem Windows: bam dup file nay de mo ung dung.
chcp 65001 >nul
cd /d "%~dp0"

set PY=
where py >nul 2>nul && py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" 2>nul && set PY=py -3
if not defined PY (
  where python >nul 2>nul && python -c "import sys; sys.exit(sys.version_info < (3,11))" 2>nul && set PY=python
)
if not defined PY (
  echo Can Python 3.11 tro len. Tai tai https://www.python.org/downloads/
  echo Khi cai, nho tick "Add python.exe to PATH". Cai xong bam dup lai file nay.
  pause
  exit /b 1
)

if not exist .venv\Scripts\python.exe (
  echo Lan dau chay: dang chuan bi moi truong, khoang 1 phut...
  %PY% -m venv .venv
)
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt

set PORT=
for /f %%p in ('.venv\Scripts\python scripts\free_port.py') do set PORT=%%p
if not defined PORT (
  echo Khong tim duoc cong trong tu 8000 den 8020.
  pause
  exit /b 1
)

echo.
echo Ung dung dang chay tai http://127.0.0.1:%PORT%
echo Dong cua so nay de tat.
echo.
start "" /min cmd /c "timeout /t 4 >nul & start http://127.0.0.1:%PORT%"
.venv\Scripts\python -m uvicorn app.web.main:app --host 127.0.0.1 --port %PORT%
pause
