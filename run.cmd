@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
  start "JukOFF" ".venv\Scripts\pythonw.exe" "main.py"
) else (
  python main.py
)
