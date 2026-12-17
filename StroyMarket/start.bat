@echo off
cd /d "%~dp0"
setlocal
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto error
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
if not exist "app\static\photos\.attempted" .venv\Scripts\python.exe download_photos.py
echo Open http://127.0.0.1:8000 in your browser
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto end
:error
echo Setup failed. Check Python 3.10+ and internet connection.
:end
pause
