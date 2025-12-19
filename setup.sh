#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo 'Environment set up. Set environment variables before running tests, e.g.'
echo 'export ADMIN_API_KEY=your_api_key'
echo 'export AUTH_SECRET=your_auth_secret'
echo 'export PAYMENT_TOKEN=your_payment_token'
