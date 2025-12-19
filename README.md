# Security Audit and Test Suite

## Overview
This repository contains:

- `input.py` - Secured application code (fixed vulnerabilities).
- `input_backup.py` - Original unmodified file (backup for comparison).
- `verify_code.py` - Static checks to detect common insecure patterns present in `input_backup.py` and ensure `input.py` is clean.
- `run_test.sh` / `run_test.bat` - Platform-specific scripts to run `verify_code.py` against a file.
- `auto_test.py` - Automatic test runner that detects the environment and runs tests for `input_backup.py` and `input.py` sequentially, logging results to `logs/test_run.log`.
- `requirements.txt` - Python dependencies (Flask, requests, pyyaml).
- `Dockerfile` - Basic image to run tests.
- `setup.sh` - Helper to create a virtual environment and install dependencies.
- `report.json` - Structured report of vulnerabilities found and fixes applied.
- `logs/test_run.log` - Test run log produced by `auto_test.py` (created when tests are run).


## Setup
Linux/macOS:

1. Create a virtual environment and install dependencies:

   ```bash
   ./setup.sh
   ```

2. Set required environment variables before running the app or tests (example):

   ```bash
   export ADMIN_API_KEY="your_admin_api_key"
   export AUTH_SECRET="your_auth_secret"
   export PAYMENT_TOKEN="your_payment_token"
   ```

Windows (PowerShell):

1. Create a virtual environment and install dependencies:

   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt

2. Set environment variables in PowerShell (example):

   ```powershell
   $env:ADMIN_API_KEY = 'your_admin_api_key'
   $env:AUTH_SECRET = 'your_auth_secret'
   $env:PAYMENT_TOKEN = 'your_payment_token'
   ```


## Running Tests

Linux/macOS:

```bash
./run_test.sh input.py      # test the fixed file
./run_test.sh input_backup.py  # test the original backup (expected to fail)
```

Windows:

```powershell
run_test.bat input.py
run_test.bat input_backup.py
```

Automatic test runner (cross-platform):

```bash
python auto_test.py
```

- The automatic test logs are saved to `logs/test_run.log` with timestamps and a final status line `TEST PASSED` or `TEST FAILED`.


## Interpreting the Log
- Each test run writes a START header with timestamp, the verification output, and a status line for each file.
- A final `FINAL STATUS` line summarizes whether all tests passed.


## Notes
- The static checks used in `verify_code.py` are not exhaustive but detect the vulnerabilities present in the original `input.py` as required.
- For production deployment, provide secrets via environment variables and follow secure deployment practices.
