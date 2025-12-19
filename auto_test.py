import os
import subprocess
import platform
from datetime import datetime

LOG_FILE = 'logs/test_run.log'

def detect_environment():
    system = platform.system()
    if system == 'Windows':
        return 'Windows'
    elif os.path.exists('/.dockerenv'):
        return 'Docker'
    else:
        return 'Linux/macOS'

def run_test_for_file(file_name):
    env = detect_environment()
    if env == 'Windows':
        cmd = ['run_test.bat']
    elif env == 'Docker':
        cmd = ['python', '-m', 'pytest', 'tests/', '-v']
    else:
        cmd = ['./run_test.sh']
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(LOG_FILE, 'a') as log:
        log.write(f"{timestamp} - Running tests for {file_name}\n")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
        output = result.stdout + result.stderr
        status = 'TEST PASSED' if result.returncode == 0 else 'TEST FAILED'
        timestamp_end = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(LOG_FILE, 'a') as log:
            log.write(f"{timestamp_end} - {file_name} output:\n{output}\n")
            log.write(f"{timestamp_end} - {file_name} {status}\n")
        return result.returncode == 0
    except Exception as e:
        with open(LOG_FILE, 'a') as log:
            log.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Error running tests for {file_name}: {str(e)}\n")
        return False

def main():
    # Clear log or append
    with open(LOG_FILE, 'w') as log:
        log.write("Test Run Log\n")
    
    # Run for backup
    backup_pass = run_test_for_file('input_backup.py')
    
    # Run for input
    input_pass = run_test_for_file('input.py')
    
    overall = 'TEST PASSED' if backup_pass and input_pass else 'TEST FAILED'
    with open(LOG_FILE, 'a') as log:
        log.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Overall {overall}\n")

if __name__ == '__main__':
    main()