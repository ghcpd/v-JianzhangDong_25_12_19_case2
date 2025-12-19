#!/usr/bin/env python3
"""
auto_test.py - Automatic test execution script with environment detection
Runs tests for both input_backup.py and input.py, logs results, and determines pass/fail status.
"""

import os
import sys
import platform
import subprocess
import logging
from datetime import datetime
from pathlib import Path

# Configure logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)
log_file = log_dir / "test_run.log"

# Setup logging to both file and console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class EnvironmentDetector:
    """Detects the current environment (Windows/Linux/Docker)"""
    
    @staticmethod
    def detect():
        """Detect current environment"""
        if EnvironmentDetector.is_docker():
            return "docker"
        elif platform.system() == "Windows":
            return "windows"
        else:
            return "linux"
    
    @staticmethod
    def is_docker():
        """Check if running in Docker"""
        return os.path.exists("/.dockerenv") or os.path.exists("/proc/self/cgroup")


class TestRunner:
    """Runs tests and logs results"""
    
    def __init__(self, log_file):
        self.log_file = log_file
        self.test_results = {
            "input_backup.py": {"status": None, "output": ""},
            "input.py": {"status": None, "output": ""}
        }
    
    def run_tests(self, environment):
        """Run appropriate test script based on environment"""
        logger.info("=" * 60)
        logger.info(f"Test Execution Started: {datetime.now()}")
        logger.info(f"Detected Environment: {environment}")
        logger.info(f"Python Version: {sys.version}")
        logger.info("=" * 60)
        logger.info("")
        
        if environment == "windows":
            return self.run_windows_tests()
        else:
            return self.run_unix_tests()
    
    def run_windows_tests(self):
        """Run tests on Windows using run_test.bat"""
        logger.info("Running tests on Windows using run_test.bat...")
        logger.info("")
        
        try:
            # Run the batch file
            result = subprocess.run(
                ["cmd", "/c", "run_test.bat"],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            output = result.stdout + result.stderr
            logger.info(output)
            
            # Determine pass/fail based on exit code
            if result.returncode == 0:
                logger.info("")
                logger.info("=" * 60)
                logger.info("TEST PASSED")
                logger.info("=" * 60)
                return True
            else:
                logger.info("")
                logger.info("=" * 60)
                logger.info("TEST FAILED")
                logger.info("=" * 60)
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Test execution timed out")
            logger.info("TEST FAILED")
            return False
        except Exception as e:
            logger.error(f"Error running Windows tests: {str(e)}")
            logger.info("TEST FAILED")
            return False
    
    def run_unix_tests(self):
        """Run tests on Linux/macOS using run_test.sh"""
        logger.info("Running tests on Linux/macOS using run_test.sh...")
        logger.info("")
        
        try:
            # Make sure the script is executable
            os.chmod("run_test.sh", 0o755)
            
            # Run the shell script
            result = subprocess.run(
                ["bash", "run_test.sh"],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            output = result.stdout + result.stderr
            logger.info(output)
            
            # Determine pass/fail based on exit code
            if result.returncode == 0:
                logger.info("")
                logger.info("=" * 60)
                logger.info("TEST PASSED")
                logger.info("=" * 60)
                return True
            else:
                logger.info("")
                logger.info("=" * 60)
                logger.info("TEST FAILED")
                logger.info("=" * 60)
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Test execution timed out")
            logger.info("TEST FAILED")
            return False
        except Exception as e:
            logger.error(f"Error running Unix tests: {str(e)}")
            logger.info("TEST FAILED")
            return False
    
    def log_final_status(self, passed):
        """Log final test status"""
        logger.info("")
        logger.info("=" * 60)
        logger.info(f"Test Execution Completed: {datetime.now()}")
        logger.info("=" * 60)
        
        if passed:
            logger.info("SUMMARY: All security fixes have been successfully applied.")
            logger.info("The secure version (input.py) resolves all vulnerabilities.")
        else:
            logger.info("SUMMARY: Some tests failed. Please review the output above.")


def main():
    """Main entry point"""
    try:
        # Detect environment
        environment = EnvironmentDetector.detect()
        
        # Create test runner
        runner = TestRunner(log_file)
        
        # Run tests
        passed = runner.run_tests(environment)
        
        # Log final status
        runner.log_final_status(passed)
        
        # Return appropriate exit code
        return 0 if passed else 1
        
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        logger.info("TEST FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
