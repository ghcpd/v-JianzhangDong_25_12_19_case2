@echo off
setlocal
if "%1"=="" (
  set FILE=input.py
) else (
  set FILE=%1
)
python -m pip install -r requirements.txt >nul 2>&1 || echo "pip install failed"
python verify_code.py %FILE%
exit /b %ERRORLEVEL%
