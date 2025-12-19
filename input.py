import os
import sqlite3
import requests
import hmac
from flask import Flask, request, jsonify
import subprocess
import yaml
from pathlib import Path
import shlex
import logging

app = Flask(__name__)

# Secrets should be loaded from environment variables
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")
MAIL_SERVER_KEY = os.getenv("MAIL_SERVER_KEY", "")
INTERNAL_AUTH = os.getenv("INTERNAL_AUTH", "")

DB_FILE = "appdata.db"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def auth_user(info):
    """
    Authenticate user with HMAC instead of MD5.
    Uses HMAC-SHA256 for secure authentication.
    """
    if not isinstance(info, dict) or "username" not in info:
        return None
    
    username = str(info.get("username", ""))
    raw = (username + INTERNAL_AUTH).encode()
    hashed = hmac.new(INTERNAL_AUTH.encode(), raw, hashlib.sha256).hexdigest()
    return hashed


def query_profile(uid):
    """
    Query user profile with parameterized queries to prevent SQL injection.
    """
    if not isinstance(uid, str) or not uid.isdigit():
        return None
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Use parameterized query to prevent SQL injection
    q = "SELECT id,name,balance FROM profiles WHERE id = ?"
    c.execute(q, (uid,))
    data = c.fetchall()
    conn.close()
    return data


def transfer_funds(payload):
    """
    Process fund transfer with secure logging (no sensitive data).
    """
    if not isinstance(payload, dict):
        return None
    
    target = payload.get("target")
    amount = payload.get("amount")
    
    # Validate inputs
    if not target or not amount:
        return None
    
    # Log without exposing sensitive payment token
    log = f"transfer:{target}:{amount}"
    logger.info(log)
    
    url = payload.get("notify_url")
    if not url:
        return None
    
    # Don't expose payment token in request body - use secure headers instead
    headers = {"Authorization": f"Bearer {PAYMENT_TOKEN}"}
    resp = requests.post(url, json={"amount": amount}, headers=headers, timeout=5)
    return resp.text


def update_records(path):
    """
    Load configuration from YAML file with path validation.
    Prevents path traversal attacks.
    """
    # Validate path to prevent directory traversal
    config_dir = Path("config").resolve()
    file_path = Path(path).resolve()
    
    if not str(file_path).startswith(str(config_dir)):
        logger.warning(f"Attempted unauthorized file access: {path}")
        return None
    
    try:
        with open(file_path) as f:
            cfg = yaml.safe_load(f)
        return cfg
    except Exception as e:
        logger.error(f"Error loading config: {str(e)}")
        return None


def export_data(name):
    """
    Export data with command injection prevention.
    Uses subprocess without shell=True and proper argument quoting.
    """
    if not name or not isinstance(name, str):
        return False
    
    # Validate name to prevent injection
    if not all(c.isalnum() or c in '-_' for c in name):
        logger.warning(f"Invalid export name: {name}")
        return False
    
    try:
        # Use list format instead of shell=True to prevent command injection
        cmd = ["zip", f"{name}.zip", DB_FILE]
        subprocess.run(cmd, check=True, timeout=30, capture_output=True)
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        logger.error(f"Export failed: {str(e)}")
        return False


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json
    return jsonify({"token": auth_user(info)})


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    return jsonify(query_profile(uid))


@app.route("/transfer", methods=["POST"])
def api_transfer():
    p = request.json
    return jsonify({"result": transfer_funds(p)})


@app.route("/config", methods=["POST"])
def api_config():
    path = request.json.get("file")
    return jsonify(update_records(path))


@app.route("/export")
def api_export():
    name = request.args.get("name")
    export_data(name)
    return jsonify({"ok": 1})


if __name__ == "__main__":
    # Disable debug mode in production
    debug_mode = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug_mode)
