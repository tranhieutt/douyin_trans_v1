@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=%~dp0..\.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
  echo Khong tim thay Python trong .venv.
  echo Hay kich hoat moi truong Python cua du an roi chay: python web_app.py
  pause
  exit /b 1
)
"%PYTHON_EXE%" web_app.py
endlocal
