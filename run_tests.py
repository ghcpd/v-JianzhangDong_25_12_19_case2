#!/usr/bin/env python3
"""Cross-platform test harness used by run_test.sh and run_test.bat.
It will:
 - create a small sqlite DB with two profiles
 - create configs/sample.yaml
 - start a small HTTP server to receive notify callbacks
 - start each server (input_backup.py then input.py), run tests, and collect results
 - exit with code 0 if the patched app fixes the vulnerability while the backup shows it
"""
import os
import subprocess
import time
import requests
import signal
import sys
import sqlite3
import json

ROOT = os.path.dirname(__file__)
LOGDIR = os.path.join(ROOT, 'logs')
os.makedirs(LOGDIR, exist_ok=True)

DB = os.path.join(ROOT, 'appdata.db')
CONFIG_DIR = os.path.join(ROOT, 'configs')
os.makedirs(CONFIG_DIR, exist_ok=True)
with open(os.path.join(CONFIG_DIR, 'sample.yaml'), 'w') as f:
    f.write('app: sample\nvalue: 123\n')

# Prepare DB
conn = sqlite3.connect(DB)
c = conn.cursor()
c.execute('DROP TABLE IF EXISTS profiles')
c.execute('CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance REAL)')
c.execute("INSERT OR REPLACE INTO profiles(id,name,balance) VALUES ('1','Alice',100)")
c.execute("INSERT OR REPLACE INTO profiles(id,name,balance) VALUES ('2','Bob',200)")
conn.commit()
conn.close()

# Ensure logs are clean
open(os.path.join(LOGDIR, 'notify_received.txt'), 'w').close()
open(os.path.join(LOGDIR, 'test_run.log'), 'w').close()

# Start test server
ts_proc = subprocess.Popen([sys.executable, 'test_server.py', '8001'])
try:
    # shorten waits to speed up the harness; tests use short timeouts to fail fast
    time.sleep(0.3)

    def _port_is_open(host, port):
        import socket
        try:
            with socket.create_connection((host, port), timeout=0.2):
                return True
        except Exception:
            return False

    def _wait_for_port_closed(host, port, timeout=2.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not _port_is_open(host, port):
                return True
            time.sleep(0.05)
        return False

    def run_server_and_tests(pyfile, env=None, expect_injection_vulnerable=False):
        env = env or os.environ.copy()
        # On Windows, create a new process group so terminate() works reliably
        popen_kwargs = {'env': env}
        if os.name == 'nt':
            popen_kwargs['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen([sys.executable, pyfile], **popen_kwargs)
        try:
            # give the server a short moment to start
            time.sleep(0.6)
            # SQL injection test (short timeouts to avoid long blocking)
            payload = "1' OR '1'='1"
            r = requests.get(f'http://127.0.0.1:5000/profile', params={'id': payload}, timeout=1)
            ok = False
            try:
                data = r.json()
            except Exception:
                data = None
            # if vulnerable, the backup returns both rows (Alice and Bob)
            data_str = json.dumps(data)
            vulnerable = ('Alice' in data_str and 'Bob' in data_str)

            # transfer notify test
            transfer_payload = {'target': 'acct1', 'amount': '10', 'notify_url': 'http://127.0.0.1:8001/notify'}
            r2 = requests.post('http://127.0.0.1:5000/transfer', json=transfer_payload, timeout=1)
            transfer_ok = (r2.status_code == 200)

            # export test
            try:
                r3 = requests.get('http://127.0.0.1:5000/export', params={'name': 'testzip'}, timeout=1)
            except Exception:
                pass
            exported = os.path.exists(os.path.join(ROOT, 'testzip.zip'))

            result = {
                'file': pyfile,
                'vulnerable': vulnerable,
                'transfer_ok': transfer_ok,
                'exported': exported,
                'profile_response': data,
                'transfer_response': (r2.text[:200] if 'r2' in locals() else '')
            }
            return result
        finally:
            # Terminate in a cross-platform way and avoid long waits
            try:
                if os.name == 'nt':
                    proc.terminate()
                else:
                    proc.send_signal(signal.SIGINT)
            except Exception:
                try:
                    proc.terminate()
                except Exception:
                    pass
            try:
                proc.wait(timeout=1)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            # Ensure the server port has fully closed before continuing
            _wait_for_port_closed('127.0.0.1', 5000, timeout=2.0)


    results = []
    # Run backup (expected to be vulnerable)
    res_backup = run_server_and_tests('input_backup.py', env=os.environ.copy(), expect_injection_vulnerable=True)
    results.append(res_backup)

    # Run patched (should NOT be vulnerable)
    patched_env = os.environ.copy()
    patched_env['PAYMENT_TOKEN'] = 'tok_test_123'
    patched_env['INTERNAL_AUTH'] = 'internal_test_456'
    patched_env['ALLOWED_NOTIFY_HOSTS'] = '127.0.0.1,localhost'
    res_patched = run_server_and_tests('input.py', env=patched_env, expect_injection_vulnerable=False)
    results.append(res_patched)

    # Read notify log
    with open(os.path.join(LOGDIR, 'notify_received.txt'), 'r') as f:
        notify_log = f.read()

    # Determine pass/fail: backup must be vulnerable and patched must not be vulnerable
    backup_ok = results[0]['vulnerable'] is True
    patched_ok = results[1]['vulnerable'] is False
    patched_transfer_ok = results[1]['transfer_ok'] is True
    patched_exported = results[1]['exported'] is True

    overall_ok = backup_ok and patched_ok and patched_transfer_ok and patched_exported

    summary = {
        'results': results,
        'notify_log': notify_log,
        'overall_ok': overall_ok
    }

    # Write a human-readable log
    import datetime
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(os.path.join(LOGDIR, 'test_run.log'), 'a') as f:
        f.write(f"[{ts}] TEST SUMMARY: overall_ok={overall_ok}\n")
        f.write(json.dumps(summary, indent=2))
        f.write('\n')

    print('SUMMARY:', json.dumps(summary, indent=2))
    sys.exit(0 if overall_ok else 2)
finally:
    ts_proc.terminate()
    try:
        ts_proc.wait(timeout=1)
    except Exception:
        ts_proc.kill()
