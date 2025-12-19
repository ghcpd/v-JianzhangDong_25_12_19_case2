#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
mkdir -p logs configs
cat > configs/sample.yaml <<'YAML'
app: sample
value: 123
YAML
echo "Setup complete. Create PAYMENT_TOKEN and INTERNAL_AUTH env vars before running the patched server."
