import os
import sqlite3
import requests
import hashlib
from flask import Flask, request, jsonify
import yaml
import zipfile

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-key')

PAYMENT_TOKEN = os.environ.get('PAYMENT_TOKEN', 'default_token')
MAIL_SERVER_KEY = os.environ.get('MAIL_SERVER_KEY', 'default_key')
INTERNAL_AUTH = os.environ.get('INTERNAL_AUTH', 'default_auth')

DB_FILE = "appdata.db"


def auth_user(info):
    raw = info.get("username", "") + INTERNAL_AUTH
    hashed = hashlib.sha256(raw.encode()).hexdigest()
    return hashed


def query_profile(uid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id,name,balance FROM profiles WHERE id = ?", (uid,))
    data = c.fetchall()
    conn.close()
    return data


def transfer_funds(payload):
    target = payload.get("target")
    amount = payload.get("amount")
    log = f"transfer:{target}:{amount}"
    print(log)
    url = payload.get("notify_url")
    resp = requests.post(url, json={"token": PAYMENT_TOKEN, "amount": amount})
    return resp.text


def update_records(path):
    base_dir = os.getcwd()
    full_path = os.path.join(base_dir, path)
    abs_path = os.path.abspath(full_path)
    if not abs_path.startswith(base_dir):
        raise ValueError("Invalid path")
    with open(abs_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def export_data(name):
    with zipfile.ZipFile(f"{name}.zip", 'w') as zf:
        zf.write(DB_FILE)
    return True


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
    app.run(debug=False)
