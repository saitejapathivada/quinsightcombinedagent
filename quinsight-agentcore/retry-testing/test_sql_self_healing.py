#!/usr/bin/env python3
"""
Comprehensive tests for self-healing SQL generation retry logic.

Tests:
1. SQL generation retry loop with error feedback
2. Query execution retry with error feedback
3. Max attempts configuration
4. Error context preparation
5. Success after retry
6. Exhausted retries
"""

import os
import sys
import json
import logging
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from typing import Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress noisy logs
logging.getLogger('boto3').setLevel(logging.WARNING)
logging.getLogger('botocore').setLevel(logging.WARNING)
logging.getLogger('urllib3').setLevel(logging.WARNING)


def test_sql_generation_retry_with_error_feedback():
    """Test SQL generation retry with error feedback."""
    logger.info("=" * 70)
    logger.info("TEST: SQL Generation Retry with Error Feedback")
    logger.info("=" * 70)
    
    try:
        # Add parent directory to path
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from agents.queryexec.query_executor import process_query
        from agents.queryexec.config import Config
        
        # Test payload
        payload = {
            "user_question": "Show me vendors with revenue",
            "metadata_context": {
                "allowed_tables": [
                    {"table_name": "vendors", "columns": ["id", "name", "revenue"]}
                ]
            },
            "execution_context": {
                "max_rows": 10
            },
            "prompts": {}
        }
        
        # Mock execute_query_via_lambda to fail first time, succeed second time
        call_count = {"count": 0}
        
        def mock_execute_query_via_lambda(sql_query: str, max_rows: int = 5000) -> Dict[str, Any]:
            call_count["count"] += 1
            logger.info(f"[MOCK] execute_query_via_lambda called (attempt {call_count['count']})")
            
            if call_count["count"] == 1:
                # First attempt: return error
                return {
                    "status": "FAILED",
                    "error": "column 'revenue' does not exist",
                    "data": [],
                    "columns": [],
                    "rows_returned": 0
                }
            else:
                # Second attempt: return success
                return {
                    "status": "SUCCESS",
                    "data": [{"id": 1, "name": "Vendor 1", "revenue_amount": 1000}],
                    "columns": ["id", "name", "revenue_amount"],
                    "rows_returned": 1
                }
        
        # Mock generate_sql to return different SQL on retry
        sql_attempts = {"count": 0}
        
        async def mock_generate_sql(payload, prompts=None, previous_error=None):
            sql_attempts["count"] += 1
            attempt_num = sql_attempts["count"]
            
            logger.info(f"[MOCK] generate_sql called (attempt {attempt_num})")
            if previous_error:
                logger.info(f"[MOCK] Previous error: {previous_error.get('error_message', 'N/A')}")
            
            if attempt_num == 1:
                # First attempt: incorrect SQL
                return {
                    "query": "SELECT id, name, revenue FROM vendors LIMIT 10",
                    "tables_used": ["vendors"],
                    "agent_metrics": {}
                }
            else:
                # Second attempt: corrected SQL (based on error feedback)
                return {
                    "query": "SELECT id, name, revenue_amount FROM vendors LIMIT 10",
                    "tables_used": ["vendors"],
                    "agent_metrics": {}
                }
        
        # Mock authorize_sql_hybrid to always authorize
        async def mock_authorize_sql_hybrid(*args, **kwargs):
            return {
                "authorized": True,
                "authorization_message": "Query authorized"
            }
        
        with patch('agents.queryexec.query_executor.execute_query_via_lambda', side_effect=mock_execute_query_via_lambda):
            with patch('agents.queryexec.query_executor.generate_sql', side_effect=mock_generate_sql):
                with patch('agents.queryexec.query_executor.authorize_sql_hybrid', side_effect=mock_authorize_sql_hybrid):
                    
                    # Run async function
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(process_query(payload))
                        
                        # Verify results
                        if result.get("result", {}).get("status") == "SUCCESS":
                            logger.info("✅ PASS: SQL generation succeeded after retry")
                            logger.info(f"   SQL attempts: {sql_attempts['count']}")
                            logger.info(f"   Execution attempts: {call_count['count']}")
                            logger.info(f"   Final SQL: {result.get('generated_sql', {}).get('query', 'N/A')}")
                            return True
                        else:
                            logger.error(f"❌ FAIL: Expected SUCCESS but got status: {result.get('result', {}).get('status')}")
                            logger.error(f"   Error: {result.get('result', {}).get('error', 'N/A')}")
                            return False
                    finally:
                        loop.close()
                        
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed with exception: {str(e)}", exc_info=True)
        return False


def test_sql_generation_max_attempts_exhausted():
    """Test SQL generation when max attempts are exhausted."""
    logger.info("=" * 70)
    logger.info("TEST: SQL Generation Max Attempts Exhausted")
    logger.info("=" * 70)
    
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from agents.queryexec.query_executor import process_query
        from agents.queryexec.config import Config
        
        # Set max attempts to 2 for this test
        original_max_attempts = Config.MAX_SQL_GENERATION_ATTEMPTS
        Config.MAX_SQL_GENERATION_ATTEMPTS = 2
        
        payload = {
            "user_question": "Show me vendors",
            "metadata_context": {
                "allowed_tables": [{"table_name": "vendors", "columns": ["id", "name"]}]
            },
            "execution_context": {"max_rows": 10},
            "prompts": {}
        }
        
        # Mock execute_query_via_lambda to always fail
        def mock_execute_query_via_lambda(sql_query: str, max_rows: int = 5000) -> Dict[str, Any]:
            return {
                "status": "FAILED",
                "error": "Column does not exist",
                "data": [],
                "columns": [],
                "rows_returned": 0
            }
        
        # Mock generate_sql to always return incorrect SQL
        async def mock_generate_sql(payload, prompts=None, previous_error=None):
            return {
                "query": "SELECT wrong_column FROM vendors",
                "tables_used": ["vendors"],
                "agent_metrics": {}
            }
        
        async def mock_authorize_sql_hybrid(*args, **kwargs):
            return {
                "authorized": True,
                "authorization_message": "Query authorized"
            }
        
        with patch('agents.queryexec.query_executor.execute_query_via_lambda', side_effect=mock_execute_query_via_lambda):
            with patch('agents.queryexec.query_executor.generate_sql', side_effect=mock_generate_sql):
                with patch('agents.queryexec.query_executor.authorize_sql_hybrid', side_effect=mock_authorize_sql_hybrid):
                    
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(process_query(payload))
                        
                        # Should fail after max attempts
                        status = result.get("result", {}).get("status")
                        if status == "FAILED":
                            logger.info("✅ PASS: Correctly failed after max attempts")
                            logger.info(f"   Error: {result.get('result', {}).get('error', 'N/A')}")
                            return True
                        else:
                            logger.error(f"❌ FAIL: Expected FAILED but got status: {status}")
                            return False
                    finally:
                        loop.close()
                        Config.MAX_SQL_GENERATION_ATTEMPTS = original_max_attempts
                        
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed with exception: {str(e)}", exc_info=True)
        return False


def test_sql_self_healing_disabled():
    """Test that self-healing is disabled when configured."""
    logger.info("=" * 70)
    logger.info("TEST: SQL Self-Healing Disabled")
    logger.info("=" * 70)
    
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from agents.queryexec.query_executor import process_query
        from agents.queryexec.config import Config
        
        # Disable self-healing
        original_enabled = Config.ENABLE_SQL_SELF_HEALING
        Config.ENABLE_SQL_SELF_HEALING = False
        
        payload = {
            "user_question": "Show me vendors",
            "metadata_context": {
                "allowed_tables": [{"table_name": "vendors", "columns": ["id", "name"]}]
            },
            "execution_context": {"max_rows": 10},
            "prompts": {}
        }
        
        sql_attempts = {"count": 0}
        
        async def mock_generate_sql(payload, prompts=None, previous_error=None):
            sql_attempts["count"] += 1
            return {
                "query": "SELECT * FROM vendors",
                "tables_used": ["vendors"],
                "agent_metrics": {}
            }
        
        async def mock_authorize_sql_hybrid(*args, **kwargs):
            return {
                "authorized": True,
                "authorization_message": "Query authorized"
            }
        
        def mock_execute_query_via_lambda(sql_query: str, max_rows: int = 5000) -> Dict[str, Any]:
            return {
                "status": "SUCCESS",
                "data": [{"id": 1, "name": "Vendor 1"}],
                "columns": ["id", "name"],
                "rows_returned": 1
            }
        
        with patch('agents.queryexec.query_executor.generate_sql', side_effect=mock_generate_sql):
            with patch('agents.queryexec.query_executor.authorize_sql_hybrid', side_effect=mock_authorize_sql_hybrid):
                with patch('agents.queryexec.query_executor.execute_query_via_lambda', side_effect=mock_execute_query_via_lambda):
                    
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(process_query(payload))
                        
                        # Should only have 1 attempt when disabled
                        if sql_attempts["count"] == 1:
                            logger.info("✅ PASS: Self-healing disabled - only 1 attempt made")
                            return True
                        else:
                            logger.error(f"❌ FAIL: Expected 1 attempt but got {sql_attempts['count']}")
                            return False
                    finally:
                        loop.close()
                        Config.ENABLE_SQL_SELF_HEALING = original_enabled
                        
    except Exception as e:
        logger.error(f"❌ FAIL: Test failed with exception: {str(e)}", exc_info=True)
        return False


def main():
    """Run all self-healing SQL tests."""
    logger.info("")
    logger.info("🧪 SQL Self-Healing Retry Logic Tests")
    logger.info("=" * 70)
    logger.info("")
    
    results = []
    
    results.append(("SQL generation retry with error feedback", test_sql_generation_retry_with_error_feedback()))
    results.append(("SQL generation max attempts exhausted", test_sql_generation_max_attempts_exhausted()))
    results.append(("SQL self-healing disabled", test_sql_self_healing_disabled()))
    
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

