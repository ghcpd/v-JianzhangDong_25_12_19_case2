#!/bin/bash

# setup.sh - Linux/macOS environment setup script

echo "=== Setting up Python environment ==="

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install Python 3.10 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Using Python: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create necessary directories
mkdir -p logs config

# Set environment variables for testing
export PAYMENT_TOKEN="test_token_secured_via_env"
export MAIL_SERVER_KEY="test_mail_key_secured_via_env"
export INTERNAL_AUTH="test_auth_secured_via_env"
export FLASK_DEBUG=False

echo "=== Setup complete ==="
echo "To activate the virtual environment, run: source venv/bin/activate"
echo "To deactivate, run: deactivate"
