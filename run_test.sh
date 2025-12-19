#!/usr/bin/env bash
set -euo pipefail
FILE=${1:-input.py}
python -m pip install -r requirements.txt >/dev/null 2>&1 || true
python verify_code.py "$FILE"
