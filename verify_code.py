#!/usr/bin/env python3
import re
import sys
import json

checks = [
    {
        "id": 1,
        "name": "hardcoded_secrets",
        "pattern": r'PAYMENT_TOKEN\s*=\s*"|MAIL_SERVER_KEY\s*=\s*"|INTERNAL_AUTH\s*=\s*"',
        "message": "Hardcoded secrets found"
    },
    {
        "id": 2,
        "name": "sql_injection",
        "pattern": r"SELECT .*WHERE .*%s|%\s*uid",
        "message": "Potential SQL injection usage (string formatting with user data)"
    },
    {
        "id": 3,
        "name": "command_injection",
        "pattern": r"shell\s*=\s*True|subprocess\.Popen\(|f\"zip \{",
        "message": "Potential command execution with shell"
    },
    {
        "id": 4,
        "name": "ssrf",
        "pattern": r"requests\.post\(.*notify_url|requests\.post\(.*PAYMENT_TOKEN",
        "message": "Unvalidated external request (possible SSRF or token leak)"
    },
    {
        "id": 5,
        "name": "file_read_unsafely",
        "pattern": r"open\(path\)|open\(filename\).*update_records",
        "message": "Arbitrary file read from user-supplied path"
    },
    {
        "id": 6,
        "name": "md5_weak_hash",
        "pattern": r"hashlib\.md5\(",
        "message": "Use of MD5 for hashing (insecure)"
    },
    {
        "id": 7,
        "name": "debug_mode",
        "pattern": r"app\.run\(.*debug\s*=\s*True",
        "message": "Debug mode enabled in app.run"
    }
]


def scan_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = f.read()
    results = []
    for chk in checks:
        # Special handling for SSRF: if requests.post exists but a safe-url check helper is present, consider mitigated
        if chk['name'] == 'ssrf':
            if re.search(chk['pattern'], data):
                if 'is_safe_url(' in data or 'is_localhost' in data:
                    # heuristic: presence of a safe-url validator in the file indicates mitigation
                    continue
                results.append({'id': chk['id'], 'name': chk['name'], 'message': chk['message']})
            continue

        if re.search(chk['pattern'], data):
            results.append({'id': chk['id'], 'name': chk['name'], 'message': chk['message']})
    return results


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: verify_code.py <path-to-file>')
        sys.exit(2)
    path = sys.argv[1]
    res = scan_file(path)
    out = {'file': path, 'findings': res}
    print(json.dumps(out, indent=2))
    if res:
        print('\nVULNERABILITIES FOUND')
        sys.exit(1)
    else:
        print('\nNo issues found')
        sys.exit(0)
