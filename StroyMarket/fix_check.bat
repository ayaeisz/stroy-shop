@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Run start.bat first.
    pause
    exit /b 1
)
.venv\Scripts\python.exe -B -c "from app.schemas import CatalogQuery; from app.main import app; print('Import OK')"
pause
