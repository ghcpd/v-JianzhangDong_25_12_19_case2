@echo off
REM run_test.bat - Test script for Windows
REM Validates both vulnerable (input_backup.py) and secure (input.py) versions

setlocal enabledelayedexpansion

set "LOG_FILE=logs\test_run.log"
if not exist "logs" mkdir logs

(
    echo ===============================================
    echo Test Execution Started: %date% %time%
    echo ===============================================
    echo.
    
    echo 1. Checking Python environment...
    python --version
    echo.
    
    echo 2. Checking installed dependencies...
    pip list | findstr /I "Flask requests PyYAML"
    echo.
    
    echo 3. Running security tests...
    echo.
    
    REM Test 1: SQL Injection vulnerability in input_backup.py
    echo Test 1: SQL Injection Detection ^(input_backup.py^)
    echo ---
    findstr "SELECT.*%.*WHERE" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: SQL injection vulnerability found in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: No obvious SQL injection in input_backup.py
    )
    echo.
    
    REM Test 2: SQL Injection fix in input.py
    echo Test 2: SQL Injection Fixed ^(input.py^)
    echo ---
    findstr "SELECT.*?.*FROM.*profiles" input.py >nul
    if !errorlevel! equ 0 (
        echo [OK] PASS: Parameterized query found in input.py
    ) else (
        echo X FAIL: SQL injection not properly fixed in input.py
        set "TEST_SECURE_FAILED=1"
    )
    echo.
    
    REM Test 3: Hardcoded secrets in input_backup.py
    echo Test 3: Hardcoded Secrets Detection ^(input_backup.py^)
    echo ---
    findstr "tok_production_998877" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Hardcoded secrets found in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: No obvious hardcoded secrets in input_backup.py
    )
    echo.
    
    REM Test 4: Secrets removed in input.py
    echo Test 4: Hardcoded Secrets Removed ^(input.py^)
    echo ---
    findstr "tok_production_998877" input.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Hardcoded secrets still present in input.py
        set "TEST_SECURE_FAILED=1"
    ) else (
        echo [OK] PASS: Hardcoded secrets removed from input.py
    )
    echo.
    
    REM Test 5: Command injection in input_backup.py
    echo Test 5: Command Injection Detection ^(input_backup.py^)
    echo ---
    findstr "shell=True" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Command injection vulnerability ^(shell=True^) found in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: No shell=True in input_backup.py
    )
    echo.
    
    REM Test 6: Command injection fixed in input.py
    echo Test 6: Command Injection Fixed ^(input.py^)
    echo ---
    findstr "shell=True" input.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Command injection not properly fixed in input.py
        set "TEST_SECURE_FAILED=1"
    ) else (
        echo [OK] PASS: Command injection fixed in input.py ^(no shell=True^)
    )
    echo.
    
    REM Test 7: Debug mode in input_backup.py
    echo Test 7: Debug Mode Detection ^(input_backup.py^)
    echo ---
    findstr "debug=True" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Debug mode enabled in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: Debug mode properly configured in input_backup.py
    )
    echo.
    
    REM Test 8: Debug mode fixed in input.py
    echo Test 8: Debug Mode Fixed ^(input.py^)
    echo ---
    findstr "os.getenv.*FLASK_DEBUG" input.py >nul
    if !errorlevel! equ 0 (
        findstr "debug=True" input.py >nul
        if !errorlevel! equ 0 (
            echo X FAIL: Debug mode not properly fixed in input.py
            set "TEST_SECURE_FAILED=1"
        ) else (
            echo [OK] PASS: Debug mode configurable via environment in input.py
        )
    ) else (
        echo X FAIL: Debug mode not properly fixed in input.py
        set "TEST_SECURE_FAILED=1"
    )
    echo.
    
    REM Test 9: Weak hashing in input_backup.py
    echo Test 9: Weak Hashing Detection ^(input_backup.py^)
    echo ---
    findstr "hashlib.md5" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Weak MD5 hashing found in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: No MD5 hashing in input_backup.py
    )
    echo.
    
    REM Test 10: Strong hashing in input.py
    echo Test 10: Strong Hashing Implemented ^(input.py^)
    echo ---
    findstr "hmac" input.py >nul
    if !errorlevel! equ 0 (
        findstr "hashlib.md5" input.py >nul
        if !errorlevel! equ 1 (
            echo [OK] PASS: HMAC-SHA256 implemented in input.py
        ) else (
            echo X FAIL: Strong hashing not properly implemented in input.py
            set "TEST_SECURE_FAILED=1"
        )
    ) else (
        echo X FAIL: Strong hashing not properly implemented in input.py
        set "TEST_SECURE_FAILED=1"
    )
    echo.
    
    REM Test 11: Sensitive data in logs in input_backup.py
    echo Test 11: Sensitive Data Logging Detection ^(input_backup.py^)
    echo ---
    findstr "print(log)" input_backup.py >nul
    if !errorlevel! equ 0 (
        echo X FAIL: Sensitive data logging via print^(^) found in input_backup.py
        set "TEST_BACKUP_FAILED=1"
    ) else (
        echo [OK] PASS: No obvious sensitive logging in input_backup.py
    )
    echo.
    
    REM Test 12: Proper logging in input.py
    echo Test 12: Proper Logging Implemented ^(input.py^)
    echo ---
    findstr "logger.info" input.py >nul
    if !errorlevel! equ 0 (
        findstr "print(log)" input.py >nul
        if !errorlevel! equ 1 (
            echo [OK] PASS: Proper logging with logger module in input.py
        ) else (
            echo X FAIL: Logging not properly implemented in input.py
            set "TEST_SECURE_FAILED=1"
        )
    ) else (
        echo X FAIL: Logging not properly implemented in input.py
        set "TEST_SECURE_FAILED=1"
    )
    echo.
    
    REM Test 13: Python syntax validation
    echo Test 13: Python Syntax Validation ^(input_backup.py^)
    echo ---
    python -m py_compile input_backup.py
    if !errorlevel! equ 0 (
        echo [OK] PASS: input_backup.py has valid Python syntax
    ) else (
        echo X FAIL: input_backup.py has syntax errors
        set "TEST_BACKUP_FAILED=1"
    )
    echo.
    
    echo Test 14: Python Syntax Validation ^(input.py^)
    echo ---
    python -m py_compile input.py
    if !errorlevel! equ 0 (
        echo [OK] PASS: input.py has valid Python syntax
    ) else (
        echo X FAIL: input.py has syntax errors
        set "TEST_SECURE_FAILED=1"
    )
    echo.
    
    REM Final summary
    echo ===============================================
    if not defined TEST_BACKUP_FAILED if not defined TEST_SECURE_FAILED (
        echo FINAL STATUS: TEST PASSED
        echo All security fixes have been successfully applied.
    ) else (
        echo FINAL STATUS: TEST FAILED
        if defined TEST_BACKUP_FAILED (
            echo   - Vulnerabilities detected in input_backup.py ^(as expected^)
        )
        if defined TEST_SECURE_FAILED (
            echo   - Some fixes not properly applied in input.py
        )
    )
    echo Test Execution Completed: %date% %time%
    echo ===============================================
    
) >> "%LOG_FILE%" 2>&1

type "%LOG_FILE%"
