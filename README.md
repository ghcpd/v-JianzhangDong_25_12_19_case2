# Security Audit Report and Fix Implementation

## Overview

This directory contains a comprehensive security audit of a Flask application with identified vulnerabilities, fixes, and a complete testing framework. The project demonstrates secure coding practices and provides tools for environment setup and automated testing.

### Generated Files and Purpose

| File | Purpose |
|------|---------|
| **input.py** | Secure version of the Flask application with all vulnerabilities fixed |
| **input_backup.py** | Original vulnerable version (for reference and testing) |
| **report.json** | Detailed vulnerability report with severity levels and fix explanations |
| **requirements.txt** | Python package dependencies |
| **Dockerfile** | Docker container configuration for reproducible environment |
| **setup.sh** | Linux/macOS environment setup script |
| **run_test.sh** | Linux/macOS test execution script |
| **run_test.bat** | Windows test execution script |
| **auto_test.py** | Automated test runner with environment detection |
| **README.md** | This documentation file |

---

## Security Vulnerabilities Summary

**Total Vulnerabilities Found: 8**
- **Critical: 3** (SQL Injection, Command Injection, Hardcoded Secrets)
- **High: 2** (Sensitive Data Exposure, Debug Mode Enabled)
- **Medium: 2** (Weak Hashing, Path Traversal)
- **Low: 0**

### Quick Reference of Fixes

1. **Hardcoded Secrets** (Lines 13-15)
   - **Issue**: API keys and tokens exposed in source code
   - **Fix**: Loaded from environment variables using `os.getenv()`

2. **SQL Injection** (Line 24)
   - **Issue**: String formatting in SQL queries
   - **Fix**: Parameterized queries with `?` placeholders and tuple parameters

3. **Command Injection** (Lines 40-41)
   - **Issue**: User input in shell commands with `shell=True`
   - **Fix**: Using `subprocess.run()` with command as a list (no shell)

4. **Sensitive Data Exposure** (Lines 36-37)
   - **Issue**: Payment tokens in request body and console logging
   - **Fix**: Moved to Authorization header, used proper logging module

5. **Weak Hashing** (Line 20)
   - **Issue**: MD5 algorithm for authentication
   - **Fix**: HMAC-SHA256 for secure authentication

6. **Debug Mode in Production** (Line 47)
   - **Issue**: Debug mode always enabled
   - **Fix**: Configurable via `FLASK_DEBUG` environment variable

7. **Path Traversal** (Lines 44-45)
   - **Issue**: Arbitrary file access via user-supplied paths
   - **Fix**: Path validation ensuring files are within allowed directory

8. **Missing Input Validation** (Throughout)
   - **Issue**: No validation on user inputs
   - **Fix**: Added comprehensive input validation and error handling

---

## Environment Setup

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- For Docker: Docker engine
- For Windows: PowerShell or Command Prompt
- For Linux/macOS: bash shell

### Option 1: Linux/macOS Setup

#### Step 1: Run the Setup Script

```bash
# Navigate to the project directory
cd path/to/project

# Make the setup script executable
chmod +x setup.sh

# Run the setup script
./setup.sh
```

#### Step 2: Activate Virtual Environment

```bash
# Activate the virtual environment
source venv/bin/activate

# You should see (venv) in your terminal prompt
```

#### Step 3: Verify Installation

```bash
# Check Python version
python --version

# List installed packages
pip list
```

#### Step 4: Deactivate (When Done)

```bash
deactivate
```

### Option 2: Windows Setup

#### Step 1: Create Virtual Environment

```powershell
# Navigate to the project directory
cd path\to\project

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1
```

Note: If you get an execution policy error, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### Step 2: Install Dependencies

```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install required packages
pip install -r requirements.txt
```

#### Step 3: Set Environment Variables

```powershell
# Set environment variables for testing
$env:PAYMENT_TOKEN = "test_token_secured_via_env"
$env:MAIL_SERVER_KEY = "test_mail_key_secured_via_env"
$env:INTERNAL_AUTH = "test_auth_secured_via_env"
$env:FLASK_DEBUG = "False"
```

#### Step 4: Deactivate (When Done)

```powershell
deactivate
```

### Option 3: Docker Setup

#### Step 1: Build Docker Image

```bash
# Navigate to the project directory
cd path/to/project

# Build the Docker image
docker build -t secure-flask-app:latest .
```

#### Step 2: Run Docker Container

```bash
# Run the container
docker run -it -p 5000:5000 --name secure-app secure-flask-app:latest

# Or run in background
docker run -d -p 5000:5000 --name secure-app secure-flask-app:latest
```

#### Step 3: View Logs

```bash
# View container logs
docker logs secure-app

# Follow logs in real-time
docker logs -f secure-app
```

#### Step 4: Stop Container

```bash
# Stop the running container
docker stop secure-app

# Remove the container
docker rm secure-app
```

---

## Running Tests

### Option 1: Run Tests on Linux/macOS

```bash
# Make sure the virtual environment is activated
source venv/bin/activate

# Run the test script
bash run_test.sh

# Check the logs
cat logs/test_run.log
```

### Option 2: Run Tests on Windows

```powershell
# Make sure the virtual environment is activated
.\venv\Scripts\Activate.ps1

# Run the test script
.\run_test.bat

# Check the logs
Get-Content logs/test_run.log
```

### Option 3: Run Automatic Tests (All Platforms)

The `auto_test.py` script automatically detects your environment and runs the appropriate test script.

#### On Linux/macOS:

```bash
# Make sure the virtual environment is activated
source venv/bin/activate

# Run automatic tests
python auto_test.py

# Check the logs
cat logs/test_run.log
```

#### On Windows:

```powershell
# Make sure the virtual environment is activated
.\venv\Scripts\Activate.ps1

# Run automatic tests
python auto_test.py

# Check the logs
Get-Content logs/test_run.log
```

#### Inside Docker:

```bash
# Run tests inside container
docker exec secure-app python auto_test.py

# Check logs inside container
docker exec secure-app cat logs/test_run.log
```

---

## Understanding Test Results

### Test Log Format

The test log (`logs/test_run.log`) contains:

1. **Header**: Timestamp and environment information
2. **Individual Tests**: 14 security-focused tests with PASS/FAIL status
3. **Final Status**: `TEST PASSED` or `TEST FAILED`

### Example Log Output

```
===============================================
Test Execution Started: 2025-12-19 10:30:45
===============================================

1. Checking Python environment...
Python 3.11.0

2. Checking installed dependencies...
Flask==2.3.2
requests==2.31.0
PyYAML==6.0

3. Running security tests...

Test 1: SQL Injection Detection (input_backup.py)
---
✗ FAIL: SQL injection vulnerability found in input_backup.py

Test 2: SQL Injection Fixed (input.py)
---
✓ PASS: Parameterized query found in input.py

...

FINAL STATUS: TEST PASSED
All security fixes have been successfully applied.
Test Execution Completed: 2025-12-19 10:31:02
===============================================
```

### Interpreting Results

- **TEST PASSED**: All security fixes have been successfully applied
  - Vulnerabilities detected in `input_backup.py` (as expected)
  - All vulnerabilities removed from `input.py` (secure version)

- **TEST FAILED**: Some security fixes were not properly applied
  - Review the detailed test output to identify which fixes failed
  - Check the line numbers in the report.json for reference

---

## Detailed Vulnerability Breakdown

### View the Complete Report

For detailed information about each vulnerability, including:
- Vulnerability type and severity
- Original vulnerable code
- Fixed secure code
- Detailed explanation of the fix

Open and review the **report.json** file:

```bash
# On Linux/macOS
cat report.json | python -m json.tool

# On Windows PowerShell
Get-Content report.json | ConvertFrom-Json | ConvertTo-Json
```

Or view it with any text editor or JSON viewer.

---

## Key Security Improvements

### 1. Secrets Management
**Before**: Hardcoded API keys in source code
```python
PAYMENT_TOKEN = "tok_production_998877"
```

**After**: Loaded from environment variables
```python
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")
```

### 2. SQL Injection Prevention
**Before**: String formatting in SQL
```python
q = "SELECT id,name,balance FROM profiles WHERE id = '%s'" % uid
c.execute(q)
```

**After**: Parameterized queries
```python
q = "SELECT id,name,balance FROM profiles WHERE id = ?"
c.execute(q, (uid,))
```

### 3. Command Injection Prevention
**Before**: Shell execution with user input
```python
cmd = f"zip {name}.zip {DB_FILE}"
subprocess.Popen(cmd, shell=True)
```

**After**: Safe list-based subprocess call
```python
cmd = ["zip", f"{name}.zip", DB_FILE]
subprocess.run(cmd, check=True, timeout=30, capture_output=True)
```

### 4. Cryptographic Security
**Before**: Weak MD5 hashing
```python
hashed = hashlib.md5(raw.encode()).hexdigest()
```

**After**: Strong HMAC-SHA256
```python
hashed = hmac.new(INTERNAL_AUTH.encode(), raw, hashlib.sha256).hexdigest()
```

### 5. Logging and Monitoring
**Before**: Sensitive data in console output
```python
print(log)
resp = requests.post(url, json={"token": PAYMENT_TOKEN, ...})
```

**After**: Proper logging without sensitive data
```python
logger.info(log)
headers = {"Authorization": f"Bearer {PAYMENT_TOKEN}"}
resp = requests.post(url, json={"amount": amount}, headers=headers)
```

---

## Production Deployment Checklist

Before deploying to production, ensure:

- [ ] Environment variables are set securely (use secret management system)
  - `PAYMENT_TOKEN`
  - `MAIL_SERVER_KEY`
  - `INTERNAL_AUTH`
  - `FLASK_DEBUG=False`

- [ ] Database file path is configured and secured
- [ ] Logs directory exists and has appropriate permissions
- [ ] Config directory exists with restricted access
- [ ] HTTPS/TLS is enabled for all API endpoints
- [ ] Request validation and rate limiting are implemented
- [ ] Security headers are configured (CORS, CSP, etc.)
- [ ] Automated tests pass successfully
- [ ] Code review completed
- [ ] Security audit trail logging is enabled

---

## Troubleshooting

### Issue: Python not found
**Solution**: Ensure Python 3.10+ is installed and in your PATH
```bash
python --version
```

### Issue: Virtual environment not activating (Windows)
**Solution**: Run PowerShell as Administrator and execute:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: Permission denied on Linux/macOS
**Solution**: Make scripts executable:
```bash
chmod +x setup.sh run_test.sh auto_test.py
```

### Issue: Module not found errors
**Solution**: Ensure virtual environment is activated and dependencies installed:
```bash
pip install -r requirements.txt
```

### Issue: Docker build fails
**Solution**: Ensure Docker is running and you're in the correct directory:
```bash
docker --version
pwd
```

### Issue: Tests fail after changes
**Solution**: Clear Python cache and reinstall dependencies:
```bash
find . -type d -name __pycache__ -exec rm -r {} +
pip install --force-reinstall -r requirements.txt
```

---

## Security Best Practices for Future Development

1. **Never hardcode secrets** - Always use environment variables or secret management systems
2. **Always use parameterized queries** - Prevent SQL injection attacks
3. **Avoid shell=True** - Always use safe subprocess methods
4. **Use strong cryptography** - HMAC-SHA256 or stronger, never MD5/SHA1 for authentication
5. **Validate all inputs** - Whitelist acceptable values and formats
6. **Log securely** - Never log sensitive data like tokens or passwords
7. **Keep debug mode disabled** in production
8. **Use HTTPS/TLS** for all network communication
9. **Run automated tests** regularly in CI/CD pipeline
10. **Keep dependencies updated** - Regularly update packages for security patches

---

## Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Flask Security Documentation](https://flask.palletsprojects.com/en/2.3.x/security/)
- [Python Security Best Practices](https://python.readthedocs.io/en/stable/library/security_warnings.html)
- [CWE (Common Weakness Enumeration)](https://cwe.mitre.org/)

---

## Support and Questions

For questions or issues:

1. Check the test logs in `logs/test_run.log`
2. Review the detailed report in `report.json`
3. Verify environment variables are correctly set
4. Ensure all dependencies are installed
5. Review the troubleshooting section above

---

**Generated**: December 19, 2025  
**Security Audit**: Complete  
**Status**: All vulnerabilities identified and fixed
