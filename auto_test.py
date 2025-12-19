#!/usr/bin/env python3
"""Fast, static verifier for this kata.
This script performs quick regex checks on input_backup.py (which should contain known vulnerable patterns)
and on input.py (which should NOT contain those patterns anymore). It uses no network or DB and runs immediately.
"""
import re
import os
import datetime

ROOT = os.path.dirname(__file__)
LOGFILE = os.path.join(ROOT, 'logs', 'test_run.log')
open(LOGFILE, 'a').close()

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

# Define checks as (id, description, pattern, should_exist_in_backup, should_exist_in_patched)
CHECKS = [
    ("hardcoded_payment_token", "hardcoded PAYMENT_TOKEN string", r"PAYMENT_TOKEN\s*=\s*[\"'].+[\"']", True, False),
    ("hardcoded_internal_auth", "hardcoded INTERNAL_AUTH", r"INTERNAL_AUTH\s*=\s*[\"'].+[\"']", True, False),
    ("md5_auth", "use of hashlib.md5 for auth", r"hashlib\.md5\s*\(", True, False),
    ("hmac_auth", "use of hmac for auth", r"hmac\.new\s*\(", False, True),
    ("sql_injection_fmt", "unparameterized SQL (%s style or % uid string-format)", r"%\s*uid|WHERE\s+[^\n]*=\s*'%%s'", True, False),
    ("sql_param", "parameterized SQL (placeholder '?')", r"WHERE\s+[^\n]*=\s*\?", False, True),
    ("subprocess_zip_shell", "subprocess with shell zip command", r"zip\s+\{?name\}?|subprocess\.Popen\([^\)]*shell\s*=\s*True", True, False),
    ("zipfile_used", "use of python zipfile module", r"import\s+zipfile|zipfile\.ZipFile", False, True),
    ("open_path_direct", "open(path) (arbitrary file read)", r"open\(\s*path\s*\)", True, False),
    ("config_dir_check", "config dir or basename check present", r"CONFIG_DIR|os\.path\.basename\(path\)\s*!=\s*path", False, True),
]

def run_checks():
    bpath = os.path.join(ROOT, 'input_backup.py')
    ppath = os.path.join(ROOT, 'input.py')
    with open(bpath, 'r', encoding='utf-8') as f:
        btxt = f.read()
    with open(ppath, 'r', encoding='utf-8') as f:
        ptxt = f.read()

    results = []
    overall_ok = True
    for cid, desc, pattern, should_in_b, should_in_p in CHECKS:
        pat = re.compile(pattern, re.IGNORECASE)
        found_b = bool(pat.search(btxt))
        found_p = bool(pat.search(ptxt))
        ok = True
        notes = []
        if should_in_b and not found_b:
            ok = False
            notes.append('expected in backup but NOT found')
        if not should_in_b and found_b:
            notes.append('unexpected in backup')
        if should_in_p and not found_p:
            ok = False
            notes.append('expected in patched but NOT found')
        if not should_in_p and found_p:
            ok = False
            notes.append('found in patched (should be removed)')
        results.append({
            'id': cid,
            'description': desc,
            'pattern': pattern,
            'found_in_backup': found_b,
            'found_in_patched': found_p,
            'ok': ok,
            'notes': notes,
        })
        if not ok:
            overall_ok = False

    return overall_ok, results

def main():
    overall_ok, results = run_checks()
    ts = now()
    summary = {
        'timestamp': ts,
        'overall_ok': overall_ok,
        'results': results,
    }
    with open(LOGFILE, 'a', encoding='utf-8') as lf:
        lf.write(f"[{ts}] STATIC TEST SUMMARY: overall_ok={overall_ok}\n")
        import json
        lf.write(json.dumps(summary, indent=2) + '\n')
        lf.write(f"[{ts}] {'TEST PASSED' if overall_ok else 'TEST FAILED'}\n")

    print('TEST PASSED' if overall_ok else 'TEST FAILED')
    return 0 if overall_ok else 2

if __name__ == '__main__':
    raise SystemExit(main())
