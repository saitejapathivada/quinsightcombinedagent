#!/usr/bin/env python3
"""
Check status of comprehensive model test and notify when complete

Usage:
    python scripts/check_test_status.py [--watch] [--interval 30]
"""

import json
import os
import sys
import time
import argparse
from datetime import datetime
from pathlib import Path


def check_test_status(results_file="comprehensive_model_test_results.json", 
                     log_file="comprehensive_test.log",
                     watch=False,
                     interval=30):
    """Check status of test and optionally watch for completion."""
    
    results_path = Path(results_file)
    log_path = Path(log_file)
    
    print("="*80)
    print("COMPREHENSIVE MODEL TEST STATUS CHECKER")
    print("="*80)
    print(f"Results file: {results_path.absolute()}")
    print(f"Log file: {log_path.absolute()}")
    print(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    if results_path.exists():
        # File exists!
        size = results_path.stat().st_size
        mtime = datetime.fromtimestamp(results_path.stat().st_mtime)
        
        print("✅ FILE FOUND!")
        print(f"   Size: {size:,} bytes ({size/1024/1024:.2f} MB)")
        print(f"   Modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Age: {(datetime.now() - mtime).total_seconds():.0f} seconds ago")
        print()
        
        # Try to load and show summary
        try:
            with open(results_path, 'r') as f:
                data = json.load(f)
            
            print("📊 TEST SUMMARY:")
            print(f"   Total tests: {data.get('total_tests', 'N/A')}")
            print(f"   Successful: {data.get('successful_tests', 'N/A')}")
            print(f"   Failed: {data.get('failed_tests', 'N/A')}")
            print(f"   Success rate: {data.get('successful_tests', 0) / data.get('total_tests', 1) * 100:.1f}%")
            print(f"   Use cases tested: {', '.join(data.get('use_cases_tested', []))}")
            
            # Count unique models
            results = data.get('results', [])
            unique_models = len(set(r.get('model_id', '') for r in results))
            print(f"   Unique models tested: {unique_models}")
            
            # Check if test might still be running (file recently modified)
            if (datetime.now() - mtime).total_seconds() < 60:
                print()
                print("⚠️  File was recently modified - test may still be running")
                print("   Wait a moment and check again to ensure it's complete")
            
            print()
            print("✅ Test appears to be COMPLETE!")
            print()
            print("Next steps:")
            print(f"   1. Generate report: python scripts/generate_model_test_report.py {results_file} --output COMPREHENSIVE_MODEL_TEST_REPORT.md")
            print(f"   2. Review results: cat {results_file} | python -m json.tool | less")
            
            return True
            
        except json.JSONDecodeError as e:
            print(f"   ⚠️  File exists but JSON is incomplete or invalid: {e}")
            print("   Test may still be writing to file")
            return False
        except Exception as e:
            print(f"   ⚠️  Error reading file: {e}")
            return False
    else:
        print("⏳ File not found yet - test is still running")
        print()
        
        # Check log file
        if log_path.exists():
            log_size = log_path.stat().st_size
            log_mtime = datetime.fromtimestamp(log_path.stat().st_mtime)
            print(f"📝 Log file status:")
            print(f"   Size: {log_size:,} bytes")
            print(f"   Modified: {log_mtime.strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            # Show recent log lines
            try:
                with open(log_path, 'r') as f:
                    lines = f.readlines()
                    if lines:
                        print(f"   Last 10 lines:")
                        for line in lines[-10:]:
                            print(f"   {line.rstrip()}")
                    else:
                        print("   Log file is empty (output may be buffered)")
            except Exception as e:
                print(f"   Error reading log: {e}")
        else:
            print("   Log file not found")
        
        # Check if process is running
        import subprocess
        try:
            result = subprocess.run(
                ['ps', 'aux'],
                capture_output=True,
                text=True
            )
            if 'test_all_available_models' in result.stdout and 'comprehensive' in result.stdout:
                print()
                print("✅ Test process is still running")
            else:
                print()
                print("⚠️  Test process not found - may have completed or failed")
        except:
            pass
        
        if watch:
            print()
            print(f"👀 Watching for file (checking every {interval} seconds)...")
            print("   Press Ctrl+C to stop")
            print()
            
            check_count = 0
            try:
                while True:
                    check_count += 1
                    time.sleep(interval)
                    
                    if results_path.exists():
                        print()
                        print("="*80)
                        print("✅ FILE DETECTED!")
                        print("="*80)
                        # Recursively call to show summary
                        return check_test_status(results_file, log_file, watch=False, interval=interval)
                    else:
                        elapsed = check_count * interval
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] Still waiting... ({elapsed}s elapsed)", end='\r')
                        
            except KeyboardInterrupt:
                print("\n\nMonitoring stopped by user")
                return False
        
        return False


def main():
    parser = argparse.ArgumentParser(description='Check status of comprehensive model test')
    parser.add_argument('--watch', action='store_true', help='Watch for file and notify when ready')
    parser.add_argument('--interval', type=int, default=30, help='Check interval in seconds (default: 30)')
    parser.add_argument('--results-file', default='comprehensive_model_test_results.json', help='Results file to watch')
    parser.add_argument('--log-file', default='comprehensive_test.log', help='Log file to check')
    
    args = parser.parse_args()
    
    result = check_test_status(
        results_file=args.results_file,
        log_file=args.log_file,
        watch=args.watch,
        interval=args.interval
    )
    
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
