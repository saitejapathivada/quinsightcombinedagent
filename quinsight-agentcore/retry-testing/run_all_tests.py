#!/usr/bin/env python3
"""
Run all retry logic tests.

This script runs all test files in the retry-testing folder and generates
a comprehensive test report.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get the directory where this script is located
TEST_DIR = Path(__file__).parent

# List of all test files
TEST_FILES = [
    "test_retry_logic.py",
    "test_all_retry_components.py",
    "test_sql_self_healing.py",
    "test_circuit_breaker.py",
    "test_retry_utils.py",
]


def run_test_file(test_file: str) -> tuple[bool, str]:
    """Run a test file and return (success, output)."""
    test_path = TEST_DIR / test_file
    
    if not test_path.exists():
        logger.warning(f"⚠️  Test file not found: {test_file}")
        return False, f"Test file not found: {test_file}"
    
    logger.info(f"Running: {test_file}")
    logger.info("=" * 70)
    
    try:
        # Run the test file
        result = subprocess.run(
            [sys.executable, str(test_path)],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout per test file
        )
        
        output = result.stdout + result.stderr
        
        if result.returncode == 0:
            logger.info(f"✅ PASS: {test_file}")
            return True, output
        else:
            logger.error(f"❌ FAIL: {test_file} (exit code: {result.returncode})")
            return False, output
            
    except subprocess.TimeoutExpired:
        logger.error(f"❌ TIMEOUT: {test_file} (exceeded 5 minute timeout)")
        return False, "Test timed out"
    except Exception as e:
        logger.error(f"❌ ERROR: {test_file} - {str(e)}")
        return False, str(e)


def main():
    """Run all test files and generate summary."""
    logger.info("")
    logger.info("🧪 Running All Retry Logic Tests")
    logger.info("=" * 70)
    logger.info("")
    
    results = []
    
    # Run all test files
    for test_file in TEST_FILES:
        success, output = run_test_file(test_file)
        results.append((test_file, success, output))
        logger.info("")
    
    # Print summary
    logger.info("=" * 70)
    logger.info("📊 Test Results Summary")
    logger.info("=" * 70)
    logger.info("")
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for test_file, success, _ in results:
        status = "✅ PASS" if success else "❌ FAIL"
        logger.info(f"{status}: {test_file}")
    
    logger.info("")
    logger.info(f"Total: {passed}/{total} test suites passed")
    logger.info("")
    
    # Show failed tests
    failed_tests = [test_file for test_file, success, _ in results if not success]
    if failed_tests:
        logger.warning("⚠️  Failed test suites:")
        for test_file in failed_tests:
            logger.warning(f"   - {test_file}")
        logger.info("")
    
    # Overall result
    if passed == total:
        logger.info("🎉 All test suites passed!")
        return 0
    else:
        logger.warning(f"⚠️  {total - passed} test suite(s) failed. Please review the logs above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())

