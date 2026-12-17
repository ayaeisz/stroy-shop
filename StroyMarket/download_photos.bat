@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    .venv\Scripts\python.exe download_photos.py
) else (
    python download_photos.py
)
pause
