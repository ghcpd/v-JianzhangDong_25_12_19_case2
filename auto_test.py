#!/usr/bin/env python3
import os
import sys
import subprocess
import datetime

LOG_DIR = os.path.join('logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

TARGETS = ['input_backup.py', 'input.py']


def ts():
    return datetime.datetime.utcnow().isoformat() + 'Z'


def run_script_for_file(script, filename):
    cmd = [script, filename]
    proc = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    return proc.returncode, proc.stdout + '\n' + proc.stderr


def main():
    # detect platform
    is_windows = os.name == 'nt'
    script = 'run_test.bat' if is_windows else './run_test.sh'

    results = {}
    with open(LOG_FILE, 'a', encoding='utf-8') as lf:
        for t in TARGETS:
            lf.write(f"[{ts()}] START TEST: {t}\n")
            ret, out = run_script_for_file(script, t)
            results[t] = ret
            lf.write(out + '\n')
            status = 'TEST PASSED' if ret == 0 else 'TEST FAILED'
            lf.write(f"[{ts()}] FILE: {t} STATUS: {status}\n\n")

        # Consider overall success only if the original file fails (vulnerabilities detected)
        # and the fixed file passes (no issues detected)
        backup_ret = results.get('input_backup.py', 1)
        fixed_ret = results.get('input.py', 1)
        if backup_ret != 0 and fixed_ret == 0:
            final_status = 'TEST PASSED'
            overall_ok = True
        else:
            final_status = 'TEST FAILED'
            overall_ok = False

        lf.write(f"[{ts()}] FINAL STATUS: {final_status}\n")

    print(final_status)
    return 0 if overall_ok else 2


if __name__ == '__main__':
    sys.exit(main())
