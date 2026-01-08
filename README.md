Overview

This repository contains a small Flask app and a security audit that:

- Creates a backup of the original input.py at input_backup.py
- Replaces input.py with a hardened implementation
- Provides tests and automation to verify fixes

Files generated

- input_backup.py: Original file (unchanged) for comparison and testing
- input.py: Hardened implementation (secrets through env, safe SQL, SSRF prevention, no shell calls)
- report.json: Machine-readable report of findings and fixes
- test_runner.py: Runs unit-style checks against both input_backup.py and input.py
- run_test.sh / run_test.bat: Test scripts for Linux/macOS and Windows
- auto_test.py: Detects platform and runs the appropriate test script, writing logs to logs/test_run.log
- requirements.txt: Python dependencies for the project
- Dockerfile: Containerized environment that runs the tests
- setup.sh: Local setup script (Linux/macOS)
- README.md: This file

Setup

Linux/macOS

1. Create a virtual environment and install dependencies:
   ./setup.sh

2. Run tests:
   ./run_test.sh

Windows

1. Install dependencies into your Python environment: pip install -r requirements.txt
2. Run tests: run_test.bat

Auto testing

Run auto_test.py (it will detect platform and run the appropriate test script):
   python auto_test.py

Logs

Test output is appended to logs/test_run.log by auto_test.py with timestamps and a final status line: TEST PASSED or TEST FAILED
