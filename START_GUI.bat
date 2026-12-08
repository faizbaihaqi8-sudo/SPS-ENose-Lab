@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
if not exist "SPS_Tahap_02\output\manifest.csv" goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" launch_gui.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Startup failed. Check Python installation, internet connection, and locally generated Stage 2 data (see README.md).
pause
exit /b 1
