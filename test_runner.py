import os
import sys
import sqlite3
import time
import json
import importlib.util
from importlib.machinery import SourceFileLoader
from types import ModuleType
from pathlib import Path

LOG_TIMEFMT = "%Y-%m-%d %H:%M:%S"


def timestamp():
    return time.strftime(LOG_TIMEFMT, time.gmtime())


def load_module(path, name):
    loader = SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def make_db(db_path="appdata.db"):
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance REAL)")
    c.execute("INSERT INTO profiles (id, name, balance) VALUES (?, ?, ?)", ("1", "Alice", 100.0))
    c.execute("INSERT INTO profiles (id, name, balance) VALUES (?, ?, ?)", ("2", "Bob", 50.0))
    conn.commit()
    conn.close()


class TestResult:
    def __init__(self, name):
        self.name = name
        self.passed = True
        self.details = []

    def fail(self, msg):
        self.passed = False
        self.details.append({"status": "fail", "message": msg})

    def ok(self, msg):
        self.details.append({"status": "ok", "message": msg})


def run_backup_tests(path):
    res = TestResult("input_backup.py")
    m = load_module(path, "input_backup")

    # SQL injection test: backup is expected to be vulnerable
    try:
        out = m.query_profile("1' OR '1'='1")
        if len(out) >= 2:
            res.ok("backup: SQL injection observed (returned multiple rows)")
        else:
            res.fail("backup: SQL injection not observed")
    except Exception as e:
        res.fail(f"backup: query_profile raised exception: {e}")

    # transfer_funds: should call requests.post and include token
    try:
        calls = {}

        class FakeResp:
            def __init__(self):
                self.text = "ok"

            def raise_for_status(self):
                return None

        def fake_post(url, json=None, timeout=None):
            calls['url'] = url
            calls['json'] = json
            return FakeResp()

        m.requests.post = fake_post
        out = m.transfer_funds({"target": "2", "amount": 10, "notify_url": "http://example.com/notify"})
        if 'token' in calls.get('json', {}):
            res.ok("backup: transfer_funds sent token to notify_url")
        else:
            res.fail("backup: transfer_funds did not include token")
    except Exception as e:
        res.fail(f"backup: transfer_funds raised exception: {e}")

    # export_data: should invoke subprocess.Popen with shell=True
    try:
        called = {}

        def fake_popen(cmd, shell=False):
            called['cmd'] = cmd
            called['shell'] = shell
            class P: pass
            return P()

        m.subprocess.Popen = fake_popen
        ok = m.export_data("backup_test")
        if called.get('shell'):
            res.ok("backup: export_data invoked shell command")
        else:
            res.fail("backup: export_data did not use shell as expected")
    except Exception as e:
        res.fail(f"backup: export_data raised exception: {e}")

    # update_records: reading arbitrary path - create a temp file outside configs
    try:
        tmp = Path("tmp_secret.yaml")
        tmp.write_text("secr: 1\n")
        cfg = m.update_records(str(tmp))
        if cfg and 'secr' in cfg:
            res.ok("backup: update_records allowed reading arbitrary file")
        else:
            res.fail("backup: update_records did not read file as expected")
    except Exception as e:
        res.fail(f"backup: update_records raised exception: {e}")
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass

    return res


def run_fixed_tests(path):
    res = TestResult("input.py")
    # Ensure env configured for fixed module
    os.environ.setdefault('PAYMENT_TOKEN', 'tok_test_1234')
    os.environ.setdefault('ALLOWED_NOTIFICATION_HOSTS', 'example.com')
    # reload module after env set
    m = load_module(path, "input_fixed")

    # SQLi: should NOT be vulnerable
    try:
        out = m.query_profile("1' OR '1'='1")
        if not out:
            res.ok("fixed: query_profile is not vulnerable to SQL injection")
        else:
            res.fail("fixed: query_profile returned rows for injection payload")
    except Exception as e:
        res.fail(f"fixed: query_profile raised exception: {e}")

    # transfer_funds: allowed host should be permitted and include token
    try:
        calls = {}

        class FakeResp:
            def __init__(self):
                self.text = "ok"

            def raise_for_status(self):
                return None

        def fake_post(url, json=None, timeout=None):
            calls['url'] = url
            calls['json'] = json
            return FakeResp()

        m.requests.post = fake_post
        out = m.transfer_funds({"target": "2", "amount": 10, "notify_url": "http://example.com/notify"})
        if 'token' in calls.get('json', {}):
            res.ok("fixed: transfer_funds sent token only to allowed host")
        else:
            res.fail("fixed: transfer_funds did not include token to allowed host")

        # calling a private host should raise
        try:
            m.transfer_funds({"target": "2", "amount": 10, "notify_url": "http://127.0.0.1/notify"})
            res.fail("fixed: transfer_funds did not reject private host")
        except ValueError:
            res.ok("fixed: transfer_funds rejected private host as expected")
    except Exception as e:
        res.fail(f"fixed: transfer_funds raised exception: {e}")

    # export_data: should use shutil.make_archive and return archive path
    try:
        # ensure db exists
        Path(m.DB_FILE).write_text("")
        called = {}
        def fake_make_archive(base_name, fmt, root_dir='.', base_dir=None):
            called['base_name'] = base_name
            called['fmt'] = fmt
            called['base_dir'] = base_dir
            return base_name + '.zip'

        m.shutil.make_archive = fake_make_archive
        arch = m.export_data("fixed_test")
        if arch.endswith('.zip'):
            res.ok("fixed: export_data used shutil.make_archive")
        else:
            res.fail("fixed: export_data did not return expected zip archive")
    except Exception as e:
        res.fail(f"fixed: export_data raised exception: {e}")

    # update_records: should only allow files inside configs/
    try:
        cfgdir = Path('configs')
        cfgdir.mkdir(exist_ok=True)
        cf = cfgdir / 'test.yaml'
        cf.write_text('a: 1\n')
        out = m.update_records(str(cf))
        if out and out.get('a') == 1:
            res.ok("fixed: update_records read config inside configs/")
        else:
            res.fail("fixed: update_records failed to read allowed config")

        # attempt to read outside should raise
        try:
            m.update_records('tmp_secret.yaml')
            res.fail("fixed: update_records did not block outside file")
        except ValueError:
            res.ok("fixed: update_records blocked outside file as expected")
    except Exception as e:
        res.fail(f"fixed: update_records raised exception: {e}")

    return res


def print_result(r: TestResult):
    st = 'PASSED' if r.passed else 'FAILED'
    print(f"[{timestamp()}] {r.name} => {st}")
    for d in r.details:
        print(f" - {d['status']}: {d['message']}")


def main():
    make_db()
    results = []
    cwd = os.getcwd()
    backup_path = os.path.join(cwd, 'input_backup.py')
    fixed_path = os.path.join(cwd, 'input.py')

    rb = run_backup_tests(backup_path)
    print_result(rb)
    rf = run_fixed_tests(fixed_path)
    print_result(rf)

    results.append((rb.name, rb.passed))
    results.append((rf.name, rf.passed))

    # Overall: fixed must pass, backup must show vulnerabilities (we interpret showing the vulnerabilities as 'passed' if vulnerable detected)
    backup_vulns_detected = any(d['status'] == 'ok' for d in rb.details)
    fixed_secure = rf.passed
    overall_pass = backup_vulns_detected and fixed_secure

    # emit machine readable output
    summary = {
        'timestamp': timestamp(),
        'results': [{ 'file': rb.name, 'passed': rb.passed, 'details': rb.details}, { 'file': rf.name, 'passed': rf.passed, 'details': rf.details}],
        'overall': overall_pass
    }
    print(json.dumps(summary, indent=2))
    sys.exit(0 if overall_pass else 2)


if __name__ == '__main__':
    main()
