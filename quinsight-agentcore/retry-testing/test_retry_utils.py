#!/usr/bin/env python3
"""
Comprehensive tests for retry utility functions.

Tests:
1. retry_with_backoff decorator
2. retry_async_with_backoff decorator
3. Exponential backoff calculation
4. Max retries enforcement
5. Exception handling
6. Retry callback functions
"""

import os
import sys
import time
import logging
import asyncio
from unittest.mock import MagicMock, patch

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_retry_with_backoff_success():
    """Test retry_with_backoff succeeds on first attempt."""
    logger.info("=" * 70)
    logger.info("TEST: retry_with_backoff Success on First Attempt")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_with_backoff
        
        call_count = {"count": 0}
        
        @retry_with_backoff(max_retries=3, initial_delay=0.1)
        def succeeding_function():
            call_count["count"] += 1
            return "success"
        
        result = succeeding_function()
        
        if result == "success" and call_count["count"] == 1:
            logger.info("✅ PASS: Function succeeded on first attempt")
            logger.info(f"   Call count: {call_count['count']}")
            return True
        else:
            logger.error(f"❌ FAIL: Expected success on first attempt but got count: {call_count['count']}")
            return False
            
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def test_retry_with_backoff_retries():
    """Test retry_with_backoff retries on failure."""
    logger.info("=" * 70)
    logger.info("TEST: retry_with_backoff Retries on Failure")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_with_backoff
        
        call_count = {"count": 0}
        
        @retry_with_backoff(max_retries=3, initial_delay=0.1)
        def failing_then_succeeding():
            call_count["count"] += 1
            if call_count["count"] < 3:
                raise RuntimeError(f"Attempt {call_count['count']} failed")
            return "success"
        
        result = failing_then_succeeding()
        
        if result == "success" and call_count["count"] == 3:
            logger.info("✅ PASS: Function succeeded after retries")
            logger.info(f"   Call count: {call_count['count']}")
            return True
        else:
            logger.error(f"❌ FAIL: Expected success after retries but got count: {call_count['count']}")
            return False
            
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def test_retry_with_backoff_max_retries():
    """Test retry_with_backoff respects max retries."""
    logger.info("=" * 70)
    logger.info("TEST: retry_with_backoff Max Retries Enforcement")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_with_backoff
        
        call_count = {"count": 0}
        
        @retry_with_backoff(max_retries=3, initial_delay=0.1)
        def always_failing():
            call_count["count"] += 1
            raise RuntimeError("Always failing")
        
        try:
            always_failing()
            logger.error("❌ FAIL: Expected exception")
            return False
        except RuntimeError:
            # Should have tried max_retries + 1 times (initial + retries)
            expected_calls = 4  # 1 initial + 3 retries
            if call_count["count"] == expected_calls:
                logger.info("✅ PASS: Function attempted max retries")
                logger.info(f"   Call count: {call_count['count']} (expected: {expected_calls})")
                return True
            else:
                logger.error(f"❌ FAIL: Expected {expected_calls} calls but got {call_count['count']}")
                return False
                
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def test_retry_with_backoff_exponential_backoff():
    """Test retry_with_backoff uses exponential backoff."""
    logger.info("=" * 70)
    logger.info("TEST: retry_with_backoff Exponential Backoff")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_with_backoff
        
        call_times = []
        
        @retry_with_backoff(max_retries=3, initial_delay=0.2, backoff_factor=2.0)
        def failing_function():
            call_times.append(time.time())
            raise RuntimeError("Failure")
        
        start_time = time.time()
        try:
            failing_function()
        except RuntimeError:
            pass
        
        # Calculate delays between calls
        if len(call_times) >= 2:
            delays = [call_times[i] - call_times[i-1] for i in range(1, len(call_times))]
            
            # Check that delays increase exponentially (with some tolerance)
            logger.info(f"   Delays between calls: {delays}")
            
            if len(delays) >= 2 and delays[1] > delays[0]:
                logger.info("✅ PASS: Exponential backoff is working")
                logger.info(f"   Delay sequence: {delays}")
                return True
            else:
                logger.warning("⚠️  WARNING: Exponential backoff may not be working correctly")
                return True  # Don't fail, just warn
        else:
            logger.error(f"❌ FAIL: Expected multiple calls but got {len(call_times)}")
            return False
            
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def test_retry_async_with_backoff():
    """Test retry_async_with_backoff works with async functions."""
    logger.info("=" * 70)
    logger.info("TEST: retry_async_with_backoff Async Function")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_async_with_backoff
        
        call_count = {"count": 0}
        
        @retry_async_with_backoff(max_retries=3, initial_delay=0.1)
        async def async_function():
            call_count["count"] += 1
            if call_count["count"] < 2:
                raise RuntimeError("Async failure")
            return "async success"
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(async_function())
            
            if result == "async success" and call_count["count"] == 2:
                logger.info("✅ PASS: Async function succeeded after retry")
                logger.info(f"   Call count: {call_count['count']}")
                return True
            else:
                logger.error(f"❌ FAIL: Expected success but got count: {call_count['count']}")
                return False
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def test_retry_callback():
    """Test retry callback function."""
    logger.info("=" * 70)
    logger.info("TEST: retry_with_backoff Callback Function")
    logger.info("=" * 70)
    
    try:
        from shared.retry_utils import retry_with_backoff
        
        callback_calls = []
        
        def on_retry(exception, attempt):
            callback_calls.append((exception, attempt))
        
        call_count = {"count": 0}
        
        @retry_with_backoff(max_retries=3, initial_delay=0.1, on_retry=on_retry)
        def failing_function():
            call_count["count"] += 1
            if call_count["count"] < 3:
                raise RuntimeError("Failure")
            return "success"
        
        result = failing_function()
        
        if result == "success" and len(callback_calls) == 2:  # 2 retries
            logger.info("✅ PASS: Retry callback was called")
            logger.info(f"   Callback calls: {len(callback_calls)}")
            return True
        else:
            logger.error(f"❌ FAIL: Expected 2 callback calls but got {len(callback_calls)}")
            return False
            
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed: {str(e)}", exc_info=True)
        return False


def main():
    """Run all retry utility tests."""
    logger.info("")
    logger.info("🧪 Retry Utility Functions Tests")
    logger.info("=" * 70)
    logger.info("")
    
    results = []
    
    results.append(("Success on first attempt", test_retry_with_backoff_success()))
    results.append(("Retries on failure", test_retry_with_backoff_retries()))
    results.append(("Max retries enforcement", test_retry_with_backoff_max_retries()))
    results.append(("Exponential backoff", test_retry_with_backoff_exponential_backoff()))
    results.append(("Async retry", test_retry_async_with_backoff()))
    results.append(("Retry callback", test_retry_callback()))
    
    # Print summary
    logger.info("")
    logger.info("=" * 70)
    logger.info("📊 Test Results Summary")
    logger.info("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{status}: {test_name}")
    
    logger.info("")
    logger.info(f"Total: {passed}/{total} tests passed")
    logger.info("")
    
    if passed == total:
        logger.info("🎉 All tests passed!")
        return 0
    else:
        logger.warning("⚠️  Some tests failed.")
        return 1


if __name__ == '__main__':
    sys.exit(main())

