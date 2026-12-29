@echo off
setlocal
cd /d "%~dp0"
set "python=.venv\Scripts\python.exe"
if not exist "%python%" (
  echo The Django environment is missing. Follow the Windows setup in README.md.
  pause
  exit /b 1
)
"%python%" -u start_django.py %*
if errorlevel 1 (
  pause
  exit /b 1
)
