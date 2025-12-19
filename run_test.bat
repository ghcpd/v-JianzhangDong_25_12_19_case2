@echo off
python -u test_runner.py
IF %ERRORLEVEL% NEQ 0 EXIT /B %ERRORLEVEL%
