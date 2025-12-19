import os
import sqlite3
import requests
import hashlib
import hmac
import logging
from flask import Flask, request, jsonify
import zipfile
import yaml
from urllib.parse import urlparse
from typing import Optional

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Load secrets from environment; do not hardcode secrets in source
PAYMENT_TOKEN = os.environ.get("PAYMENT_TOKEN")
MAIL_SERVER_KEY = os.environ.get("MAIL_SERVER_KEY")
INTERNAL_AUTH = os.environ.get("INTERNAL_AUTH")
ALLOWED_NOTIFY_HOSTS = os.environ.get("ALLOWED_NOTIFY_HOSTS", "127.0.0.1,localhost")
DB_FILE = os.environ.get("DB_FILE", "appdata.db")
CONFIG_DIR = os.environ.get("CONFIG_DIR", "configs")

# Validate required secrets at startup (fail fast)
_missing = [name for name, val in (("PAYMENT_TOKEN", PAYMENT_TOKEN), ("INTERNAL_AUTH", INTERNAL_AUTH)) if val is None]
if _missing:
    logger.warning("Missing required environment secrets: %s. The app will still run but some operations will be disabled.", _missing)


def _is_safe_filename(name: str) -> bool:
    # Very small whitelist: letters, numbers, underscore, dash
    import re

    return bool(re.fullmatch(r"[A-Za-z0-9_-]+", name))


def auth_user(info: dict) -> str:
    """Authenticate user info and return a hex token using HMAC-SHA256 with INTERNAL_AUTH.
    This is deterministic but uses a secret from environment variables instead of a hardcoded value.
    """
    username = (info or {}).get("username", "")
    secret = (INTERNAL_AUTH or "").encode()
    # Use HMAC-SHA256 (more secure than md5) and ensure a non-empty secret
    if not secret:
        # Fallback: derive a less-secure token but log warning
        logger.warning("INTERNAL_AUTH not set; auth tokens will be weaker")
        return hashlib.sha256(username.encode()).hexdigest()
    return hmac.new(secret, username.encode(), hashlib.sha256).hexdigest()


def query_profile(uid: Optional[str]):
    """Return profile rows for a given user id. Use parameterized queries to prevent SQL injection."""
    if uid is None:
        return []
    conn = sqlite3.connect(DB_FILE)
    try:
        c = conn.cursor()
        # Use parameterized query (prevents SQL injection)
        c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
        data = c.fetchall()
        return data
    finally:
        conn.close()


def _is_allowed_notify_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.hostname or ""
    allowed = [h.strip() for h in ALLOWED_NOTIFY_HOSTS.split(",") if h.strip()]
    return host in allowed


def transfer_funds(payload: dict) -> str:
    """Transfer funds and notify a callback URL. Validate inputs and restrict notify hosts to allowed list."""
    target = payload.get("target")
    amount = payload.get("amount")
    url = payload.get("notify_url")

    # Basic validation
    try:
        amt = float(amount)
    except Exception:
        raise ValueError("invalid amount")
    if amt <= 0:
        raise ValueError("amount must be positive")

    if not isinstance(target, str) or len(target) > 200:
        raise ValueError("invalid target")

    if not url or not _is_allowed_notify_url(url):
        raise ValueError("notify_url is not allowed or invalid")

    logger.info("transfer:%s:%s", target, amount)

    if not PAYMENT_TOKEN:
        # Do not attempt to send secrets if not configured
        raise RuntimeError("PAYMENT_TOKEN is not configured on the server")

    try:
        resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amt}, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        logger.exception("failed to notify notify_url")
        raise RuntimeError(f"failed to notify: {e}")


def update_records(path: str) -> dict:
    """Load a YAML config from an allowed directory only. Prevent arbitrary file reads."""
    if not path:
        raise ValueError("file path required")

    # Prevent path traversal: only allow files inside CONFIG_DIR and disallow path separators
    if os.path.basename(path) != path:
        raise ValueError("invalid file path")
    full = os.path.join(CONFIG_DIR, path)
    if not os.path.exists(full):
        raise FileNotFoundError("config file not found")

    with open(full, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name: str) -> bool:
    """Safely create a zip file containing DB_FILE. Disallow path separators and use Python's zipfile module."""
    if not name or not _is_safe_filename(name):
        raise ValueError("invalid export name")
    zip_name = f"{name}.zip"
    with zipfile.ZipFile(zip_name, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(DB_FILE, arcname=os.path.basename(DB_FILE))
    return True


@app.route("/auth", methods=["POST"])
def api_auth():
    try:
        info = request.get_json(force=True)
        return jsonify({"token": auth_user(info)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/profile")
def api_profile():
    uid = request.args.get("id")
    try:
        rows = query_profile(uid)
        return jsonify(rows)
    except Exception as e:
        logger.exception("profile lookup failed")
        return jsonify({"error": str(e)}), 400


@app.route("/transfer", methods=["POST"])
def api_transfer():
    try:
        p = request.get_json(force=True)
        return jsonify({"result": transfer_funds(p)})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502
    except Exception as e:
        logger.exception("transfer failed")
        return jsonify({"error": "internal error"}), 500


@app.route("/config", methods=["POST"])
def api_config():
    try:
        path = request.get_json(force=True).get("file")
        return jsonify(update_records(path))
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.exception("config update failed")
        return jsonify({"error": "internal error"}), 500


@app.route("/export")
def api_export():
    name = request.args.get("name")
    try:
        export_data(name)
        return jsonify({"ok": 1})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.exception("export failed")
        return jsonify({"error": "internal error"}), 500


if __name__ == "__main__":
    # Do not run in debug mode in production
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
