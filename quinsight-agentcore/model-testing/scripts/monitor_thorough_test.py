#!/usr/bin/env python3
"""
Monitor thorough test completion and notify when ready
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path


def monitor_completion():
    """Monitor for test completion."""
    results_file = Path("thorough_all_models_results.json")
    log_file = Path("thorough_test.log")
    pid_file = Path(".thorough_test.pid")
    notification_file = Path("THOROUGH_TEST_COMPLETE.txt")
    
    check_interval = 30  # Check every 30 seconds
    max_checks = 240  # Check for up to 2 hours
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Monitoring thorough test completion...")
    print(f"   Results file: {results_file.absolute()}")
    print(f"   Check interval: {check_interval} seconds")
    print()
    
    check_count = 0
    
    try:
        while check_count < max_checks:
            check_count += 1
            elapsed = check_count * check_interval
            
            # Check if file exists and is stable
            if results_file.exists():
                # Wait a bit to ensure file is complete
                time.sleep(10)
                
                size1 = results_file.stat().st_size
                time.sleep(10)
                size2 = results_file.stat().st_size
                
                if size1 == size2:
                    # File is complete!
                    mtime = datetime.fromtimestamp(results_file.stat().st_mtime)
                    size_mb = size1 / 1024 / 1024
                    
                    print()
                    print("="*80)
                    print("✅ THOROUGH TEST COMPLETE!")
                    print("="*80)
                    print(f"File: {results_file.absolute()}")
                    print(f"Size: {size1:,} bytes ({size_mb:.2f} MB)")
                    print(f"Completed: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
                    print(f"Total wait time: {elapsed / 60:.1f} minutes")
                    print()
                    
                    # Load and show summary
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
                        
                        # Compare with previous
                        try:
                            with open('comprehensive_model_test_results.json', 'r') as f:
                                prev_data = json.load(f)
                            prev_success = prev_data.get('successful_tests', 0)
                            new_success = data.get('successful_tests', 0)
                            improvement = new_success - prev_success
                            if improvement > 0:
                                print()
                                print(f"🎉 IMPROVEMENT: +{improvement} successful tests!")
                                print(f"   Previous: {prev_success} successful")
                                print(f"   Now: {new_success} successful")
                        except:
                            pass
                        
                    except json.JSONDecodeError:
                        print("   ⚠️  File exists but JSON may be incomplete")
                    except Exception as e:
                        print(f"   ⚠️  Error reading file: {e}")
                    
                    print()
                    print("📝 NEXT STEPS:")
                    print(f"   1. Generate analysis report:")
                    print(f"      python scripts/analyze_model_results.py {results_file} --output MODEL_ANALYSIS_REPORT.md")
                    print(f"   2. Generate detailed report:")
                    print(f"      python scripts/generate_model_test_report.py {results_file} --output THOROUGH_MODEL_TEST_REPORT.md")
                    print()
                    
                    # Create notification file
                    with open(notification_file, 'w') as f:
                        f.write("="*80 + "\n")
                        f.write("THOROUGH MODEL TEST COMPLETE\n")
                        f.write("="*80 + "\n\n")
                        f.write(f"Results file: {results_file.absolute()}\n")
                        f.write(f"Completed: {mtime.strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(f"Size: {size1:,} bytes ({size_mb:.2f} MB)\n\n")
                        f.write("To generate reports, run:\n")
                        f.write(f"  python scripts/analyze_model_results.py {results_file} --output MODEL_ANALYSIS_REPORT.md\n")
                        f.write(f"  python scripts/generate_model_test_report.py {results_file} --output THOROUGH_MODEL_TEST_REPORT.md\n")
                    
                    print(f"✅ Notification saved to: {notification_file}")
                    print()
                    print("="*80)
                    
                    return True
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] File still being written... ({size1:,} → {size2:,} bytes)", end='\r')
            
            # Show progress every 2 minutes
            if check_count % 4 == 0:
                elapsed_min = elapsed / 60
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Still monitoring... ({elapsed_min:.1f} min elapsed)", end='\r')
            
            time.sleep(check_interval)
        
        print()
        print("⏱️  Monitoring timeout reached (2 hours)")
        print("   Test may still be running or may have encountered an issue")
        return False
        
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user")
        return False
    except Exception as e:
        print(f"\n\nError: {e}")
        return False


if __name__ == "__main__":
    # Change to script directory
    script_dir = Path(__file__).parent.parent
    os.chdir(script_dir)
    
    success = monitor_completion()
    sys.exit(0 if success else 1)
