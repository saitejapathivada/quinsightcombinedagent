#!/usr/bin/env python3
"""
Run All Error Handling Tests

Executes all error handling test suites in sequence.
Provides summary of results and detailed reporting.
"""

import os
import sys
import time
import subprocess
from typing import Dict, List

def run_test_script(script_path: str, description: str) -> Dict[str, any]:
    """Run a single test script and capture results."""
    print(f"\n{'='*60}")
    print(f"🚀 Running: {description}")
    print(f"📄 Script: {script_path}")
    print(f"{'='*60}")

    start_time = time.time()

    try:
        # Run the test script
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        end_time = time.time()
        duration = end_time - start_time

        return {
            'success': result.returncode == 0,
            'returncode': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'duration': duration,
            'description': description,
            'script': script_path
        }

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time

        return {
            'success': False,
            'returncode': -1,
            'stdout': '',
            'stderr': str(e),
            'duration': duration,
            'description': description,
            'script': script_path
        }

def print_test_result(result: Dict[str, any]) -> None:
    """Print formatted test result."""
    status = "✅ PASSED" if result['success'] else "❌ FAILED"
    duration = ".2f"

    print(f"{status}: {result['description']} ({duration})")

    if not result['success']:
        if result['stderr']:
            print(f"Error: {result['stderr'][:200]}...")
        if result['returncode'] != 0:
            print(f"Exit Code: {result['returncode']}")

def print_summary(results: List[Dict[str, any]]) -> None:
    """Print comprehensive test summary."""
    total_tests = len(results)
    passed_tests = sum(1 for result in results if result['success'])
    failed_tests = total_tests - passed_tests
    total_duration = sum(r['duration'] for r in results)

    print(f"\n{'='*80}")
    print("📊 ERROR HANDLING TEST SUITE SUMMARY")
    print(f"{'='*80}")
    print(f"Total Test Suites: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {failed_tests}")
    print(".2f")
    print(".1f")

    if failed_tests > 0:
        print(f"\n❌ Failed Test Suites:")
        for result in results:
            if not result['success']:
                print(f"   - {result['description']}")
                if result['stderr']:
                    print(f"     Error: {result['stderr'][:100]}...")

    if passed_tests == total_tests:
        print(f"\n🎉 ALL TESTS PASSED! Error handling is working correctly.")
    else:
        print(f"\n⚠️  {failed_tests} test suite(s) failed. Review errors above.")

    print(f"{'='*80}")

def main():
    """Main entry point."""
    print("🧪 Quinsight AgentCore Error Handling - Complete Test Suite")
    print("Running all error handling tests in sequence...\n")

    # Define test scripts to run
    test_scripts = [
        {
            'path': 'error-handling/test_config.py',
            'description': 'Configuration Management Tests'
        },
        {
            'path': 'error-handling/test_retry_utils.py',
            'description': 'Retry Utilities Unit Tests'
        },
        {
            'path': 'error-handling/test_error_handling.py',
            'description': 'End-to-End Error Handling Integration Tests'
        }
    ]

    results = []

    # Run each test script
    for test_script in test_scripts:
        result = run_test_script(
            test_script['path'],
            test_script['description']
        )
        results.append(result)

        # Print immediate result
        print_test_result(result)

        # Print stdout for failed tests (for debugging)
        if not result['success'] and result['stdout']:
            print("Test Output:")
            print(result['stdout'][:500] + "..." if len(result['stdout']) > 500 else result['stdout'])

    # Print comprehensive summary
    print_summary(results)

    # Exit with appropriate code
    success = all(r['success'] for r in results)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
