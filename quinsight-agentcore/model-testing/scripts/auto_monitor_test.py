#!/usr/bin/env python3
"""
Automatic monitoring for comprehensive_model_test_results.json
Runs in background and notifies when file is ready
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path


def monitor_test_completion():
    """Monitor for test completion and notify when ready."""
    results_file = Path("comprehensive_model_test_results.json")
    log_file = Path("comprehensive_test.log")
    status_file = Path(".test_monitor_status.txt")
    
    check_interval = 30  # Check every 30 seconds
    max_checks = 240  # Check for up to 2 hours (240 * 30s)
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting automatic monitoring...")
    print(f"   Monitoring: {results_file.absolute()}")
    print(f"   Check interval: {check_interval} seconds")
    print(f"   Max duration: {max_checks * check_interval / 60:.0f} minutes")
    print()
    
    check_count = 0
    last_log_size = 0
    
    try:
        while check_count < max_checks:
            check_count += 1
            elapsed = check_count * check_interval
            
            # Check if file exists
            if results_file.exists():
                # File found! Wait a moment to ensure it's complete
                time.sleep(5)
                
                # Check file size stability (if size hasn't changed in 10 seconds, likely complete)
                size1 = results_file.stat().st_size
                time.sleep(10)
                size2 = results_file.stat().st_size
                
                if size1 == size2:
                    # File appears complete
                    mtime = datetime.fromtimestamp(results_file.stat().st_mtime)
                    size_mb = size1 / 1024 / 1024
                    
                    print()
                    print("="*80)
                    print("✅ COMPREHENSIVE TEST COMPLETE!")
                    print("="*80)
                    print(f"File: {results_file.absolute()}")
                    print(f"Size: {size1:,} bytes ({size_mb:.2f} MB)")
                    print(f"Completed: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
                    print(f"Total wait time: {elapsed / 60:.1f} minutes")
                    print()
                    
                    # Try to load and show summary
                    try:
                        with open(results_file, 'r') as f:
                            data = json.load(f)
                        
                        print("📊 TEST SUMMARY:")
                        print(f"   Total tests: {data.get('total_tests', 'N/A')}")
                        print(f"   Successful: {data.get('successful_tests', 'N/A')}")
                        print(f"   Failed: {data.get('failed_tests', 'N/A')}")
                        if data.get('total_tests', 0) > 0:
                            success_rate = data.get('successful_tests', 0) / data.get('total_tests', 1) * 100
                            print(f"   Success rate: {success_rate:.1f}%")
                        print(f"   Use cases: {', '.join(data.get('use_cases_tested', []))}")
                        
                        results = data.get('results', [])
                        unique_models = len(set(r.get('model_id', '') for r in results))
                        print(f"   Models tested: {unique_models}")
                        
                    except json.JSONDecodeError:
                        print("   ⚠️  File exists but JSON may be incomplete")
                    except Exception as e:
                        print(f"   ⚠️  Error reading file: {e}")
                    
                    print()
                    print("📝 NEXT STEPS:")
                    print(f"   1. Generate report:")
                    print(f"      python scripts/generate_model_test_report.py {results_file} --output COMPREHENSIVE_MODEL_TEST_REPORT.md")
                    print(f"   2. Review results:")
                    print(f"      cat {results_file} | python -m json.tool | less")
                    print()
                    
                    # Save status
                    with open(status_file, 'w') as f:
                        f.write(f"COMPLETE\n")
                        f.write(f"File: {results_file}\n")
                        f.write(f"Completed: {mtime.isoformat()}\n")
                        f.write(f"Size: {size1} bytes\n")
                    
                    # Create notification file
                    notification_file = Path("TEST_COMPLETE_NOTIFICATION.txt")
                    with open(notification_file, 'w') as f:
                        f.write("="*80 + "\n")
                        f.write("COMPREHENSIVE MODEL TEST COMPLETE\n")
                        f.write("="*80 + "\n\n")
                        f.write(f"Results file: {results_file.absolute()}\n")
                        f.write(f"Completed: {mtime.strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(f"Size: {size1:,} bytes ({size_mb:.2f} MB)\n\n")
                        f.write("To generate report, run:\n")
                        f.write(f"  python scripts/generate_model_test_report.py {results_file} --output COMPREHENSIVE_MODEL_TEST_REPORT.md\n")
                    
                    print(f"✅ Notification saved to: {notification_file}")
                    print()
                    
                    return True
                else:
                    # File is still being written
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] File found but still being written... ({size1:,} → {size2:,} bytes)", end='\r')
            
            # Show progress
            if check_count % 4 == 0:  # Every 2 minutes
                elapsed_min = elapsed / 60
                
                # Check log file for activity
                log_activity = ""
                if log_file.exists():
                    current_log_size = log_file.stat().st_size
                    if current_log_size > last_log_size:
                        log_activity = " (log updated)"
                        last_log_size = current_log_size
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Still monitoring... ({elapsed_min:.1f} min elapsed){log_activity}")
            
            time.sleep(check_interval)
        
        # Timeout reached
        print()
        print("⏱️  Monitoring timeout reached (2 hours)")
        print("   Test may still be running or may have encountered an issue")
        print(f"   Check manually: python scripts/check_test_status.py")
        return False
        
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user")
        return False
    except Exception as e:
        print(f"\n\nError during monitoring: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Change to script directory
    script_dir = Path(__file__).parent.parent
    os.chdir(script_dir)
    
    success = monitor_test_completion()
    sys.exit(0 if success else 1)
