@echo off
REM Windows runner - calls the cross-platform Python test harness
python run_tests.py %*
exit /b %errorlevel%
