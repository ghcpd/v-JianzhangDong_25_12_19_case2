import os
import sqlite3
import requests
import hashlib
import hmac
import logging
import shutil
import re
from pathlib import Path
from urllib.parse import urlparse
import socket
import ipaddress
from flask import Flask, request, jsonify
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Load secrets from environment - do NOT hardcode in code
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH")
DB_FILE = os.environ.get("DB_FILE", "appdata.db")
ALLOWED_NOTIFICATION_HOSTS = os.environ.get("ALLOWED_NOTIFICATION_HOSTS")  # comma separated

# Sanitizers
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


def _is_private_host(hostname):
    try:
        # Resolve hostname to IP and check if it's private/loopback
        addr = socket.gethostbyname(hostname)
        ip = ipaddress.ip_address(addr)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except Exception:
        return True


def auth_user(info):
    """Return HMAC-SHA256 token for a username using INTERNAL_AUTH key."""
    if not INTERNAL_AUTH:
        logger.error("INTERNAL_AUTH not configured in environment")
        raise RuntimeError("auth backend not configured")
    username = info.get("username", "")
    digest = hmac.new(INTERNAL_AUTH.encode(), username.encode(), hashlib.sha256).hexdigest()
    return digest


def query_profile(uid):
    """Safely query profile by id using parameterized SQL to prevent SQL injection."""
    conn = sqlite3.connect(DB_FILE)
    try:
        c = conn.cursor()
        # Parameterized query
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
        data = c.fetchall()
    finally:
        conn.close()
    return data


def transfer_funds(payload):
    """Securely notify an external service about a transfer.
    Validates destination host and enforces an allowlist if provided.
    """
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")

    if not url:
        raise ValueError("notify_url is required")

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("invalid notify_url")

    # Disallow private/internal hosts
    if _is_private_host(parsed.hostname):
        raise ValueError("notify_url resolves to a private or internal address")

    # If allowlist configured, enforce it
    if ALLOWED_NOTIFICATION_HOSTS:
        allowed = {h.strip() for h in ALLOWED_NOTIFICATION_HOSTS.split(",") if h.strip()}
        if parsed.hostname not in allowed:
            raise ValueError("notify_url host not allowed")

    logger.info("transfer:%s:%s", target, amount)

    try:
        # Do not send internal tokens to arbitrary hosts unless explicitly allowed
        payload_out = {"amount": amount}
        if parsed.hostname and (ALLOWED_NOTIFICATION_HOSTS and parsed.hostname in allowed):
            payload_out["token"] = PAYMENT_TOKEN
        resp = requests.post(url, json=payload_out, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        logger.exception("notify failed")
        return str(e)


def update_records(path):
    """Only allow reading YAML config files from a dedicated configs/ directory."""
    base = Path("configs").resolve()
    p = Path(path)
    try:
        rp = p.resolve()
    except Exception as e:
        raise ValueError("invalid path")

    if not str(rp).startswith(str(base) + os.sep):
        raise ValueError("path not allowed")

    if not rp.exists():
        raise FileNotFoundError("config file not found")

    with rp.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    """Create a zip archive of the DB file in a safe way (no shell, sanitized name)."""
    if not SAFE_NAME_RE.match(name):
        raise ValueError("invalid archive name")
    db_path = Path(DB_FILE)
    if not db_path.exists():
        raise FileNotFoundError("database file not found")
    base_name = Path(name).absolute()
    # Use shutil.make_archive; base_name without extension
    archive_name = shutil.make_archive(str(base_name), 'zip', root_dir='.', base_dir=str(db_path))
    logger.info("created archive %s", archive_name)
    return archive_name


@app.route("/auth", methods=["POST"])
def api_auth():
    info = request.json or {}
    try:
        token = auth_user(info)
        return jsonify({"token": token})
    except Exception:
        return jsonify({"error": "auth_error"}), 500


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    if uid is None:
        return jsonify({"error": "id required"}), 400
    data = query_profile(uid)
    return jsonify(data)


@app.route("/transfer", methods=["POST"])
def api_transfer():
    p = request.json or {}
    try:
        res = transfer_funds(p)
        return jsonify({"result": res})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/config", methods=["POST"])
def api_config():
    path = request.json.get("file")
    try:
        cfg = update_records(path)
        return jsonify(cfg)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/export")
def api_export():
    name = request.args.get("name")
    try:
        archive = export_data(name)
        return jsonify({"ok": 1, "archive": archive})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    # Do not run in debug mode by default in production
    app.run(debug=False)

