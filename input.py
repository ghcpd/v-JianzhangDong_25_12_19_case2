import os
import sqlite3
import requests
import hashlib
import hmac
import logging
import re
import ipaddress
import socket
import urllib.parse
import zipfile
import yaml
from decimal import Decimal, InvalidOperation
from flask import Flask, request, jsonify
import secrets

app = Flask(__name__)

# Configuration from environment (do NOT hardcode secrets)
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
AUTH_SECRET = os.environ.get("AUTH_SECRET")
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")
DB_FILE = os.environ.get("DB_FILE", "appdata.db")
CONFIG_DIR = os.environ.get("CONFIG_DIR", "configs")

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Helpers
def require_api_key():
    if not ADMIN_API_KEY:
        logger.warning("ADMIN_API_KEY not configured; denying access")
        return jsonify({"error": "server misconfigured"}), 500
    key = request.headers.get("X-API-KEY")
    if not key or not secrets.compare_digest(key, ADMIN_API_KEY):
        return jsonify({"error": "unauthorized"}), 401
    return None


def auth_user(info):
    username = info.get("username") if info else None
    if not username:
        raise ValueError("missing username")
    if not AUTH_SECRET:
        raise RuntimeError("AUTH_SECRET not configured on server")
    # Use HMAC-SHA256 instead of MD5
    digest = hmac.new(AUTH_SECRET.encode(), username.encode(), hashlib.sha256).hexdigest()
    return digest


def query_profile(uid):
    # Only allow integer IDs to prevent SQL injection
    try:
        uid_int = int(uid)
    except Exception:
        raise ValueError("invalid user id")

    conn = sqlite3.connect(DB_FILE)
    try:
        c = conn.cursor()
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid_int,))
        data = c.fetchall()
    finally:
        conn.close()
    return data


def is_safe_url(url):
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.hostname
        if not host:
            return False
        # Resolve hostname and deny private/reserved IPs
        try:
            addr = socket.gethostbyname(host)
            ip = ipaddress.ip_address(addr)
            if ip.is_private or ip.is_loopback or ip.is_reserved:
                return False
        except Exception:
            # If DNS resolution fails, consider unsafe
            return False
        return True
    except Exception:
        return False


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")

    if not target or amount is None or url is None:
        raise ValueError("missing parameters")

    # validate amount
    try:
        amt = Decimal(str(amount))
        if amt <= 0:
            raise ValueError("amount must be positive")
    except InvalidOperation:
        raise ValueError("invalid amount")

    # validate URL to mitigate SSRF
    if not is_safe_url(url):
        raise ValueError("unsafe notify_url")

    # Payment token must be provided via environment
    if not PAYMENT_TOKEN:
        raise RuntimeError("PAYMENT_TOKEN not configured")

    logger.info("transfer:%s:%s", target, amt)
    try:
        resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": str(amt)}, timeout=5)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.exception("failed notify request")
        raise
    return resp.text


def update_records(path):
    # Only allow files inside CONFIG_DIR and with .yml/.yaml extension
    if not path:
        raise ValueError("missing file path")
    filename = os.path.normpath(os.path.join(CONFIG_DIR, path))
    abs_config_dir = os.path.abspath(CONFIG_DIR)
    if not os.path.commonpath([abs_config_dir, os.path.abspath(filename)]) == abs_config_dir:
        raise ValueError("invalid file path")
    if not (filename.endswith('.yml') or filename.endswith('.yaml')):
        raise ValueError("unsupported file type")

    with open(filename) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    # only allow safe filename
    if not name or not re.match(r'^[\w\-]+$', name):
        raise ValueError("invalid archive name")
    zip_path = f"{name}.zip"
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(DB_FILE, arcname=os.path.basename(DB_FILE))
    except Exception:
        logger.exception("failed creating zip")
        raise
    return os.path.abspath(zip_path)


@app.route("/auth", methods=["POST"])
def api_auth():
    err = require_api_key()
    if err:
        return err
    info = request.json
    try:
        token = auth_user(info)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"token": token})


@app.route("/profile")
def api_profile():
    err = require_api_key()
    if err:
        return err
    uid = request.args.get("id")
    try:
        data = query_profile(uid)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(data)


@app.route("/transfer", methods=["POST"])
def api_transfer():
    err = require_api_key()
    if err:
        return err
    p = request.json
    try:
        result = transfer_funds(p)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"result": result})


@app.route("/config", methods=["POST"])
def api_config():
    err = require_api_key()
    if err:
        return err
    path = request.json.get("file")
    try:
        cfg = update_records(path)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(cfg)


@app.route("/export")
def api_export():
    err = require_api_key()
    if err:
        return err
    name = request.args.get("name")
    try:
        path = export_data(name)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"ok": 1, "archive": path})


if __name__ == "__main__":
    # Never enable debug mode in production; controlled via env var
    debug_mode = os.environ.get("FLASK_DEBUG", "False").lower() in ("1", "true", "yes")
    app.run(debug=debug_mode, host='127.0.0.1')
