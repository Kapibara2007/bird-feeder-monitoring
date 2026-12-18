@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
py -3 -V >nul 2>&1
if errorlevel 1 (
 python main.py
) else (
 py -3 main.py
)
pause
