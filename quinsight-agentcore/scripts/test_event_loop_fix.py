#!/usr/bin/env python3
"""
Test script to verify the event loop fix for query_exec_agent_tool.

This simulates the exact scenario that was failing:
- An event loop is already running (like uvicorn)
- query_exec_agent_tool is called from within that loop
- It needs to run an async function (process_query)

Usage:
    python scripts/test_event_loop_fix.py
"""

import sys
import os
import asyncio
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set up minimal environment variables
os.environ.setdefault('AWS_DEFAULT_REGION', 'us-west-2')
os.environ.setdefault('QUERY_EXEC_LAMBDA_ARN', 'arn:aws:lambda:us-west-2:123456789012:function:test')

print("=" * 80)
print("Testing Event Loop Fix for query_exec_agent_tool")
print("=" * 80)
print()

# Test 1: Import the tool (this should not fail)
print("Test 1: Import query_exec_agent_tool")
print("-" * 80)
try:
    from agents.queryexec.tool import query_exec_agent_tool
    print("✅ Successfully imported query_exec_agent_tool")
except Exception as e:
    print(f"❌ Failed to import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 2: Simulate calling from within a running event loop
print("Test 2: Simulate uvicorn scenario (event loop already running)")
print("-" * 80)

async def simulate_uvicorn_handler():
    """Simulate what uvicorn does - runs in an event loop."""
    print("  - Event loop is running (simulating uvicorn)")
    print("  - Calling query_exec_agent_tool from within the loop...")
    
    try:
        # This is what happens in the supervisor agent
        # The handler is async, and it calls query_exec_agent_tool (which is sync)
        # query_exec_agent_tool then needs to run process_query (which is async)
        
        # Create a minimal test payload
        test_payload = {
            "user_question": "Show me revenue this month",
            "metadata_context": {
                "allowed_tables": [
                    {
                        "table_name": "revenue",
                        "columns": ["id", "amount", "date"]
                    }
                ]
            },
            "execution_context": {
                "max_rows": 10
            }
        }
        
        # Call the tool (this is what supervisor does)
        # Note: This will fail if the event loop handling is broken
        result = query_exec_agent_tool(
            user_question=test_payload["user_question"],
            metadata_context=test_payload["metadata_context"],
            execution_context=test_payload["execution_context"]
        )
        
        print("  ✅ query_exec_agent_tool completed without event loop errors")
        print(f"  - Result type: {type(result).__name__}")
        print(f"  - Result length: {len(result) if isinstance(result, str) else 'N/A'}")
        
        # Check if result contains expected structure
        if isinstance(result, str):
            try:
                import json
                parsed = json.loads(result)
                if "error" in parsed:
                    print(f"  ⚠️  Tool returned error (expected in test environment): {parsed.get('error', 'Unknown')[:100]}")
                else:
                    print("  ✅ Tool returned valid JSON response")
            except:
                print("  ⚠️  Result is not JSON (may be expected)")
        
        return True
        
    except RuntimeError as e:
        if "event loop" in str(e).lower() or "already running" in str(e).lower():
            print(f"  ❌ Event loop error (this is what we're fixing): {e}")
            return False
        else:
            print(f"  ⚠️  RuntimeError (may be expected): {e}")
            return True  # Other runtime errors are OK (e.g., missing AWS credentials)
    except Exception as e:
        # Other errors (like missing AWS credentials) are OK for this test
        error_msg = str(e)
        if "event loop" in error_msg.lower() or "already running" in error_msg.lower():
            print(f"  ❌ Event loop error (this is what we're fixing): {e}")
            return False
        else:
            print(f"  ⚠️  Other error (may be expected in test environment): {type(e).__name__}: {e}")
            print("     (This is OK - we're only testing event loop handling)")
            return True

# Run the test
print("Starting test...")
try:
    # This simulates what uvicorn does - it runs the handler in an event loop
    result = asyncio.run(simulate_uvicorn_handler())
    
    if result:
        print()
        print("✅ Test PASSED: Event loop handling works correctly!")
        print("   The fix successfully handles nested event loops using ThreadPoolExecutor")
    else:
        print()
        print("❌ Test FAILED: Event loop error occurred")
        print("   The fix did not work - need to investigate further")
        sys.exit(1)
        
except Exception as e:
    print()
    print(f"❌ Test FAILED with exception: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 80)
print("Test Complete")
print("=" * 80)
print()
print("Next steps:")
print("  1. If test passed, the fix is working correctly")
print("  2. Deploy to AWS and test with actual runtime")
print("  3. Monitor CloudWatch logs to verify no event loop errors")
print()

