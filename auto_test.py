import os
import sys
import subprocess
import time
import json
from pathlib import Path

LOG = Path('logs') / 'test_run.log'
LOG.parent.mkdir(exist_ok=True)

FMT = '%Y-%m-%d %H:%M:%S'

def now():
    return time.strftime(FMT, time.localtime())


def run_cmd(cmd, shell=False):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=shell, text=True)
    return p.returncode, p.stdout


def main():
    # Detect environment
    platform = sys.platform
    if platform.startswith('win'):
        cmd = ['cmd', '/c', 'run_test.bat']
    else:
        cmd = ['bash', 'run_test.sh']

    rc, out = run_cmd(cmd)
    ts = now()
    with LOG.open('a', encoding='utf-8') as f:
        f.write(f"[{ts}] Running tests with: {' '.join(cmd)}\n")
        f.write(out + "\n")
        status = 'TEST PASSED' if rc == 0 else 'TEST FAILED'
        f.write(f"[{ts}] {status}\n")
    print(out)
    print(status)
    sys.exit(rc)


if __name__ == '__main__':
    main()
