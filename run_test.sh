#!/bin/bash

# run_test.sh - Test script for Linux/macOS
# Validates both vulnerable (input_backup.py) and secure (input.py) versions

set -e

LOG_FILE="logs/test_run.log"
mkdir -p logs

{
    echo "==============================================="
    echo "Test Execution Started: $(date)"
    echo "==============================================="
    echo ""
    
    echo "1. Checking Python environment..."
    python3 --version
    echo ""
    
    echo "2. Checking installed dependencies..."
    pip list | grep -E "Flask|requests|PyYAML" || echo "Checking dependencies..."
    echo ""
    
    echo "3. Running security tests..."
    echo ""
    
    # Test 1: SQL Injection vulnerability in input_backup.py
    echo "Test 1: SQL Injection Detection (input_backup.py)"
    echo "---"
    if grep -q "SELECT.*%.*WHERE" input_backup.py; then
        echo "✗ FAIL: SQL injection vulnerability found in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: No obvious SQL injection in input_backup.py"
    fi
    echo ""
    
    # Test 2: SQL Injection fix in input.py
    echo "Test 2: SQL Injection Fixed (input.py)"
    echo "---"
    if grep -q "SELECT.*?.*FROM.*profiles" input.py; then
        echo "✓ PASS: Parameterized query found in input.py"
    else
        echo "✗ FAIL: SQL injection not properly fixed in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 3: Hardcoded secrets in input_backup.py
    echo "Test 3: Hardcoded Secrets Detection (input_backup.py)"
    echo "---"
    if grep -q "tok_production_998877\|mail_srv_key_ABCDEFG\|admin_internal_5566" input_backup.py; then
        echo "✗ FAIL: Hardcoded secrets found in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: No obvious hardcoded secrets in input_backup.py"
    fi
    echo ""
    
    # Test 4: Secrets removed in input.py
    echo "Test 4: Hardcoded Secrets Removed (input.py)"
    echo "---"
    if ! grep -q "tok_production_998877\|mail_srv_key_ABCDEFG\|admin_internal_5566" input.py; then
        echo "✓ PASS: Hardcoded secrets removed from input.py"
    else
        echo "✗ FAIL: Hardcoded secrets still present in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 5: Command injection in input_backup.py
    echo "Test 5: Command Injection Detection (input_backup.py)"
    echo "---"
    if grep -q "shell=True" input_backup.py; then
        echo "✗ FAIL: Command injection vulnerability (shell=True) found in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: No shell=True in input_backup.py"
    fi
    echo ""
    
    # Test 6: Command injection fixed in input.py
    echo "Test 6: Command Injection Fixed (input.py)"
    echo "---"
    if ! grep -q "shell=True" input.py && grep -q "subprocess.run" input.py; then
        echo "✓ PASS: Command injection fixed in input.py (no shell=True)"
    else
        echo "✗ FAIL: Command injection not properly fixed in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 7: Debug mode in input_backup.py
    echo "Test 7: Debug Mode Detection (input_backup.py)"
    echo "---"
    if grep -q "debug=True" input_backup.py; then
        echo "✗ FAIL: Debug mode enabled in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: Debug mode properly configured in input_backup.py"
    fi
    echo ""
    
    # Test 8: Debug mode fixed in input.py
    echo "Test 8: Debug Mode Fixed (input.py)"
    echo "---"
    if grep -q "os.getenv.*FLASK_DEBUG" input.py && ! grep -q "debug=True" input.py; then
        echo "✓ PASS: Debug mode configurable via environment in input.py"
    else
        echo "✗ FAIL: Debug mode not properly fixed in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 9: Weak hashing in input_backup.py
    echo "Test 9: Weak Hashing Detection (input_backup.py)"
    echo "---"
    if grep -q "hashlib.md5" input_backup.py; then
        echo "✗ FAIL: Weak MD5 hashing found in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: No MD5 hashing in input_backup.py"
    fi
    echo ""
    
    # Test 10: Strong hashing in input.py
    echo "Test 10: Strong Hashing Implemented (input.py)"
    echo "---"
    if grep -q "hmac.*sha256" input.py && ! grep -q "hashlib.md5" input.py; then
        echo "✓ PASS: HMAC-SHA256 implemented in input.py"
    else
        echo "✗ FAIL: Strong hashing not properly implemented in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 11: Sensitive data in logs in input_backup.py
    echo "Test 11: Sensitive Data Logging Detection (input_backup.py)"
    echo "---"
    if grep -q "print(log)" input_backup.py; then
        echo "✗ FAIL: Sensitive data logging via print() found in input_backup.py"
        TEST_BACKUP_FAILED=1
    else
        echo "✓ PASS: No obvious sensitive logging in input_backup.py"
    fi
    echo ""
    
    # Test 12: Proper logging in input.py
    echo "Test 12: Proper Logging Implemented (input.py)"
    echo "---"
    if grep -q "logger.info" input.py && ! grep -q "print(log)" input.py; then
        echo "✓ PASS: Proper logging with logger module in input.py"
    else
        echo "✗ FAIL: Logging not properly implemented in input.py"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Test 13: Python syntax validation
    echo "Test 13: Python Syntax Validation (input_backup.py)"
    echo "---"
    if python3 -m py_compile input_backup.py 2>/dev/null; then
        echo "✓ PASS: input_backup.py has valid Python syntax"
    else
        echo "✗ FAIL: input_backup.py has syntax errors"
        TEST_BACKUP_FAILED=1
    fi
    echo ""
    
    echo "Test 14: Python Syntax Validation (input.py)"
    echo "---"
    if python3 -m py_compile input.py 2>/dev/null; then
        echo "✓ PASS: input.py has valid Python syntax"
    else
        echo "✗ FAIL: input.py has syntax errors"
        TEST_SECURE_FAILED=1
    fi
    echo ""
    
    # Final summary
    echo "==============================================="
    if [ -z "$TEST_BACKUP_FAILED" ] && [ -z "$TEST_SECURE_FAILED" ]; then
        echo "FINAL STATUS: TEST PASSED"
        echo "All security fixes have been successfully applied."
        TEST_RESULT=0
    else
        echo "FINAL STATUS: TEST FAILED"
        if [ -n "$TEST_BACKUP_FAILED" ]; then
            echo "  - Vulnerabilities detected in input_backup.py (as expected)"
        fi
        if [ -n "$TEST_SECURE_FAILED" ]; then
            echo "  - Some fixes not properly applied in input.py"
        fi
        TEST_RESULT=1
    fi
    echo "Test Execution Completed: $(date)"
    echo "==============================================="
    
} | tee "$LOG_FILE"

exit $TEST_RESULT
