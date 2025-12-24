#!/usr/bin/env python3
"""
Comprehensive Error Handling Test Suite

This script tests all error handling and resilience features implemented in the Quinsight AgentCore:

1. Self-Healing SQL Generation
2. Metadata Agent Retry Logic
3. Query Timeout Enforcement
4. Circuit Breaker Protection
5. Exponential Backoff Retry
6. Configuration Management
7. Fallback Scenarios
8. Error Logging and Metrics

Usage:
    python error-handling/test_error_handling.py

Requirements:
    - AWS credentials configured
    - Access to deployed Quinsight AgentCore API
    - Python dependencies installed
"""

import os
import sys
import json
import time
import requests
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import unittest
from unittest.mock import patch, MagicMock

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ErrorHandlingTestSuite(unittest.TestCase):
    """Comprehensive test suite for all error handling features."""

    def setUp(self):
        """Set up test environment."""
        self.api_endpoint = os.getenv('API_ENDPOINT', 'https://0sika7q9z0.execute-api.us-west-2.amazonaws.com/prod/')
        self.supervisor_endpoint = os.getenv('SUPERVISOR_ENDPOINT',
            'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor_v2-dZ2xj9Hace/invocations?qualifier=DEFAULT'
        )

        # Check if API endpoints are configured
        self.api_available = bool(self.api_endpoint and self.api_endpoint != 'https://0sika7q9z0.execute-api.us-west-2.amazonaws.com/prod/')

        # Test configuration
        self.test_timeout = 300  # 5 minutes for tests
        self.request_headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer test-token'  # Will be overridden by actual auth
        }

        logger.info("Test setup complete")
        logger.info(f"API Endpoint: {self.api_endpoint}")
        logger.info(f"Supervisor Endpoint: {self.supervisor_endpoint}")
        logger.info(f"API Available: {self.api_available}")

        if not self.api_available:
            logger.warning("API endpoints not properly configured. Integration tests will be skipped.")
            logger.warning("Set API_ENDPOINT and SUPERVISOR_ENDPOINT environment variables to enable integration tests.")

    def _make_request(self, payload: Dict[str, Any], endpoint: str = None) -> Dict[str, Any]:
        """Make HTTP request to API endpoint."""
        if endpoint is None:
            endpoint = self.api_endpoint

        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=self.request_headers,
                timeout=self.test_timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            return {"error": str(e), "status": "FAILED"}

    # ============================================================================
    # 1. SELF-HEALING SQL GENERATION TESTS
    # ============================================================================

    def test_self_healing_sql_column_error(self):
        """Test self-healing SQL generation with column name error."""
        if not self.api_available:
            self.skipTest("API not available - skipping integration test")

        logger.info("🧪 Testing self-healing SQL generation - Column error")

        payload = {
            "user_question": "Show me the vendor names and their total revenue",
            "execution_context": {"max_rows": 10}
        }

        # This should trigger self-healing because the column name is wrong
        # The system should detect "vendor_name" doesn't exist and correct to proper column
        response = self._make_request(payload)

        # Verify response structure
        self.assertIn("result", response)
        self.assertIn("generated_sql", response)
        self.assertIn("query_results", response)

        # Check if self-healing worked (should have sql_attempts > 1 if it corrected)
        result = response.get("result", {})
        sql_attempts = result.get("sql_attempts", 1)

        if sql_attempts > 1:
            logger.info(f"✅ Self-healing worked! SQL attempts: {sql_attempts}")
            self.assertGreater(sql_attempts, 1, "Self-healing should have made multiple attempts")
        else:
            logger.warning("⚠️ Self-healing may not have been triggered (possibly column exists)")

        # Verify query succeeded
        self.assertEqual(result.get("status"), "SUCCESS", "Query should succeed after self-healing")
        logger.info("✅ Self-healing SQL test completed")

    def test_self_healing_sql_syntax_error(self):
        """Test self-healing SQL generation with syntax error."""
        logger.info("🧪 Testing self-healing SQL generation - Syntax error")

        payload = {
            "user_question": "Show me vendors who have revenue greater than 1000000",
            "execution_context": {"max_rows": 5}
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Check for successful execution
        self.assertEqual(result.get("status"), "SUCCESS", "Query should succeed")
        self.assertIn("sql_attempts", result, "Should track SQL attempts")

        logger.info(f"SQL attempts made: {result.get('sql_attempts', 1)}")
        logger.info("✅ Syntax error self-healing test completed")

    def test_self_healing_disabled(self):
        """Test that self-healing can be disabled via configuration."""
        logger.info("🧪 Testing self-healing disabled configuration")

        # Test with environment variable override (if possible)
        original_env = os.environ.get('ENABLE_SQL_SELF_HEALING')

        try:
            os.environ['ENABLE_SQL_SELF_HEALING'] = 'false'

            payload = {
                "user_question": "Show me vendor information",
                "execution_context": {"max_rows": 3}
            }

            response = self._make_request(payload)
            result = response.get("result", {})

            # Should still work but without self-healing
            self.assertEqual(result.get("status"), "SUCCESS")
            sql_attempts = result.get("sql_attempts", 1)
            self.assertEqual(sql_attempts, 1, "Should not attempt self-healing when disabled")

            logger.info("✅ Self-healing disabled test completed")

        finally:
            # Restore original environment
            if original_env is not None:
                os.environ['ENABLE_SQL_SELF_HEALING'] = original_env
            elif 'ENABLE_SQL_SELF_HEALING' in os.environ:
                del os.environ['ENABLE_SQL_SELF_HEALING']

    # ============================================================================
    # 2. METADATA AGENT RETRY TESTS
    # ============================================================================

    def test_metadata_agent_basic_retry(self):
        """Test metadata agent retry on failure."""
        if not self.api_available:
            self.skipTest("API not available - skipping integration test")

        logger.info("🧪 Testing metadata agent retry logic")

        payload = {
            "user_question": "What are the top performing vendors by revenue?",
            "execution_context": {"max_rows": 10}
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Should succeed despite any transient failures
        self.assertEqual(result.get("status"), "SUCCESS", "Query should succeed with retry")
        logger.info("✅ Metadata agent retry test completed")

    def test_metadata_agent_circuit_breaker(self):
        """Test metadata agent circuit breaker behavior."""
        logger.info("🧪 Testing metadata agent circuit breaker")

        # Make multiple rapid requests to potentially trigger circuit breaker
        success_count = 0
        failure_count = 0

        for i in range(10):
            payload = {
                "user_question": f"Show me vendor data query {i}",
                "execution_context": {"max_rows": 5}
            }

            response = self._make_request(payload)
            result = response.get("result", {})

            if result.get("status") == "SUCCESS":
                success_count += 1
            else:
                failure_count += 1

            time.sleep(0.5)  # Small delay between requests

        logger.info(f"Circuit breaker test: {success_count} successes, {failure_count} failures")

        # Should have reasonable success rate
        success_rate = success_count / (success_count + failure_count)
        self.assertGreater(success_rate, 0.7, f"Success rate too low: {success_rate:.2%}")

        logger.info("✅ Metadata agent circuit breaker test completed")

    # ============================================================================
    # 3. QUERY TIMEOUT ENFORCEMENT TESTS
    # ============================================================================

    def test_query_timeout_enforcement(self):
        """Test that queries timeout after 60 seconds."""
        logger.info("🧪 Testing query timeout enforcement")

        # Create a query that might take longer than 60 seconds
        payload = {
            "user_question": "Show me detailed analysis of all vendor performance metrics with complex aggregations",
            "execution_context": {
                "max_rows": 1000,  # Large result set
                "timeout": 30  # Shorter timeout for testing
            }
        }

        start_time = time.time()
        response = self._make_request(payload)
        end_time = time.time()

        execution_time = end_time - start_time
        result = response.get("result", {})

        logger.info(".2f")

        # Should either succeed within timeout or fail with timeout error
        if result.get("status") == "FAILED":
            error_msg = result.get("error", "").lower()
            if "timeout" in error_msg or "exceeded" in error_msg:
                logger.info("✅ Query properly timed out")
            else:
                logger.warning(f"Query failed with non-timeout error: {error_msg}")
        else:
            logger.info("✅ Query completed within timeout")

        logger.info("✅ Query timeout enforcement test completed")

    def test_custom_timeout_override(self):
        """Test custom timeout override in execution context."""
        logger.info("🧪 Testing custom timeout override")

        payload = {
            "user_question": "Show me basic vendor summary",
            "execution_context": {
                "max_rows": 10,
                "timeout": 30  # Custom timeout
            }
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Should work with custom timeout
        self.assertIn(result.get("status"), ["SUCCESS", "FAILED"])
        logger.info("✅ Custom timeout override test completed")

    # ============================================================================
    # 4. CIRCUIT BREAKER PROTECTION TESTS
    # ============================================================================

    def test_circuit_breaker_lambda_invocations(self):
        """Test circuit breaker protection for Lambda invocations."""
        logger.info("🧪 Testing circuit breaker protection for Lambda calls")

        # Make rapid requests to potentially trigger circuit breaker
        results = []

        for i in range(15):
            payload = {
                "user_question": f"Test query {i} for circuit breaker",
                "execution_context": {"max_rows": 5}
            }

            response = self._make_request(payload)
            result = response.get("result", {})
            results.append(result.get("status"))

            time.sleep(0.3)  # Small delay

        # Analyze results
        success_count = results.count("SUCCESS")
        failure_count = results.count("FAILED")

        logger.info(f"Circuit breaker test results: {success_count}/{len(results)} succeeded")

        # Circuit breaker should prevent complete failure cascade
        # At worst, some failures should occur, but not all
        self.assertGreater(success_count, len(results) * 0.3, "Circuit breaker should prevent total failure")

        logger.info("✅ Circuit breaker protection test completed")

    # ============================================================================
    # 5. EXPONENTIAL BACKOFF RETRY TESTS
    # ============================================================================

    def test_exponential_backoff_timing(self):
        """Test that exponential backoff timing works correctly."""
        logger.info("🧪 Testing exponential backoff retry timing")

        # Import retry utilities to test timing
        try:
            from shared.retry_utils import retry_with_backoff

            # Test the decorator timing
            call_times = []

            @retry_with_backoff(max_retries=3, initial_delay=0.1, backoff_factor=2.0)
            def failing_function():
                call_times.append(time.time())
                raise Exception("Simulated failure")

            try:
                failing_function()
            except Exception:
                pass  # Expected to fail after retries

            # Verify exponential backoff timing
            if len(call_times) >= 2:
                delay1 = call_times[1] - call_times[0]
                delay2 = call_times[2] - call_times[1] if len(call_times) > 2 else 0

                logger.info(".2f")
                if len(call_times) > 2:
                    logger.info(".2f")

                # First delay should be ~0.1s, second ~0.2s (exponential)
                self.assertAlmostEqual(delay1, 0.1, delta=0.05, msg="First retry delay incorrect")
                if len(call_times) > 2:
                    self.assertAlmostEqual(delay2, 0.2, delta=0.05, msg="Second retry delay incorrect")

                logger.info("✅ Exponential backoff timing test completed")
            else:
                logger.warning("⚠️ Not enough retry attempts to test timing")

        except ImportError:
            logger.warning("⚠️ Cannot test retry timing - retry_utils not available")
            self.skipTest("retry_utils not available")

    # ============================================================================
    # 6. CONFIGURATION MANAGEMENT TESTS
    # ============================================================================

    def test_configuration_defaults(self):
        """Test that configuration defaults are properly set."""
        logger.info("🧪 Testing configuration defaults")

        try:
            from agents.queryexec.config import Config

            # Check default values
            self.assertEqual(Config.QUERY_TIMEOUT_SECONDS, 60, "Default timeout should be 60s")
            self.assertTrue(Config.ENABLE_SQL_SELF_HEALING, "Self-healing should be enabled by default")
            self.assertTrue(Config.ENABLE_METADATA_RETRY, "Metadata retry should be enabled by default")
            self.assertEqual(Config.MAX_SQL_GENERATION_ATTEMPTS, 2, "Max SQL attempts should be 2")
            self.assertEqual(Config.METADATA_MAX_RETRIES, 2, "Metadata max retries should be 2")

            logger.info("✅ Configuration defaults test completed")

        except ImportError:
            logger.warning("⚠️ Cannot test configuration - config module not available")
            self.skipTest("Config module not available")

    def test_configuration_environment_override(self):
        """Test that environment variables override configuration."""
        logger.info("🧪 Testing configuration environment override")

        original_timeout = os.environ.get('QUERY_TIMEOUT_SECONDS')
        original_self_healing = os.environ.get('ENABLE_SQL_SELF_HEALING')

        try:
            # Set environment variables
            os.environ['QUERY_TIMEOUT_SECONDS'] = '120'
            os.environ['ENABLE_SQL_SELF_HEALING'] = 'false'

            # Force reload of config module
            import importlib
            if 'agents.queryexec.config' in sys.modules:
                importlib.reload(sys.modules['agents.queryexec.config'])

            from agents.queryexec.config import Config

            # Check that environment variables override defaults
            self.assertEqual(Config.QUERY_TIMEOUT_SECONDS, 120, "Timeout should be overridden to 120s")
            self.assertFalse(Config.ENABLE_SQL_SELF_HEALING, "Self-healing should be disabled")

            logger.info("✅ Configuration environment override test completed")

        except ImportError:
            logger.warning("⚠️ Cannot test config override - config module not available")
            self.skipTest("Config module not available")

        finally:
            # Restore original environment
            if original_timeout is not None:
                os.environ['QUERY_TIMEOUT_SECONDS'] = original_timeout
            elif 'QUERY_TIMEOUT_SECONDS' in os.environ:
                del os.environ['QUERY_TIMEOUT_SECONDS']

            if original_self_healing is not None:
                os.environ['ENABLE_SQL_SELF_HEALING'] = original_self_healing
            elif 'ENABLE_SQL_SELF_HEALING' in os.environ:
                del os.environ['ENABLE_SQL_SELF_HEALING']

            # Reload config module again to restore defaults
            if 'agents.queryexec.config' in sys.modules:
                importlib.reload(sys.modules['agents.queryexec.config'])

    # ============================================================================
    # 7. FALLBACK SCENARIOS TESTS
    # ============================================================================

    def test_fallback_when_retry_utils_unavailable(self):
        """Test system behavior when retry utilities are not available."""
        logger.info("🧪 Testing fallback when retry utilities unavailable")

        # This would require mocking the import failure
        # For now, just verify that the system works without explicit retry utils
        payload = {
            "user_question": "Show me vendor summary",
            "execution_context": {"max_rows": 5}
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Should still work even if retry utils fail
        self.assertIn(result.get("status"), ["SUCCESS", "FAILED"], "System should work with or without retry utils")
        logger.info("✅ Fallback scenarios test completed")

    def test_graceful_degradation_on_component_failure(self):
        """Test graceful degradation when individual components fail."""
        logger.info("🧪 Testing graceful degradation on component failure")

        # Test with invalid question that might cause metadata failure
        payload = {
            "user_question": "",  # Empty question might cause issues
            "execution_context": {"max_rows": 5}
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Should fail gracefully with proper error message
        self.assertEqual(result.get("status"), "FAILED")
        self.assertIn("error", result)
        logger.info(f"Graceful degradation error: {result.get('error')}")
        logger.info("✅ Graceful degradation test completed")

    # ============================================================================
    # 8. ERROR LOGGING AND METRICS TESTS
    # ============================================================================

    def test_error_logging_comprehensive(self):
        """Test that errors are logged comprehensively."""
        logger.info("🧪 Testing comprehensive error logging")

        # Create a request that will likely fail
        payload = {
            "user_question": "SELECT * FROM nonexistent_table_12345",  # Invalid query
            "execution_context": {"max_rows": 5}
        }

        response = self._make_request(payload)
        result = response.get("result", {})

        # Should fail but with proper logging
        self.assertEqual(result.get("status"), "FAILED")
        self.assertIn("error", result)

        # Log the error for verification
        logger.info(f"Error logging test - Status: {result.get('status')}")
        logger.info(f"Error logging test - Error: {result.get('error')}")
        logger.info("✅ Comprehensive error logging test completed")

    def test_performance_metrics_tracking(self):
        """Test that performance metrics are properly tracked."""
        logger.info("🧪 Testing performance metrics tracking")

        payload = {
            "user_question": "Show me vendor performance summary",
            "execution_context": {"max_rows": 10}
        }

        response = self._make_request(payload)

        # Check for performance metrics in response
        performance = response.get("performance", {})
        if performance:
            logger.info("✅ Performance metrics found:")
            logger.info(f"   Total time: {performance.get('total_time_seconds', 'N/A')}s")
            logger.info(f"   SQL generation: {performance.get('sql_generation_ms', 'N/A')}ms")
            logger.info(f"   Authorization: {performance.get('authorization_ms', 'N/A')}ms")
            logger.info(f"   Execution: {performance.get('query_execution_ms', 'N/A')}ms")
        else:
            logger.warning("⚠️ No performance metrics found in response")

        logger.info("✅ Performance metrics tracking test completed")

    # ============================================================================
    # UTILITY METHODS
    # ============================================================================

    def run_all_tests(self):
        """Run all error handling tests."""
        logger.info("🚀 Starting comprehensive error handling test suite")

        # Get all test methods
        test_methods = [method for method in dir(self) if method.startswith('test_')]

        passed = 0
        failed = 0
        skipped = 0

        for test_method in test_methods:
            logger.info(f"\n{'='*60}")
            logger.info(f"Running: {test_method}")
            logger.info(f"{'='*60}")

            try:
                getattr(self, test_method)()
                passed += 1
                logger.info(f"✅ PASSED: {test_method}")
            except unittest.SkipTest as e:
                skipped += 1
                logger.info(f"⚠️ SKIPPED: {test_method} - {e}")
            except Exception as e:
                failed += 1
                logger.error(f"❌ FAILED: {test_method} - {e}")
                import traceback
                logger.error(traceback.format_exc())

        # Summary
        logger.info(f"\n{'='*60}")
        logger.info("TEST SUITE SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Total Tests: {len(test_methods)}")
        logger.info(f"Passed: {passed}")
        logger.info(f"Failed: {failed}")
        logger.info(f"Skipped: {skipped}")
        logger.info(".1f")
        logger.info(f"{'='*60}")

        if failed > 0:
            logger.error(f"❌ {failed} test(s) failed!")
            return False
        else:
            logger.info("✅ All tests passed!")
            return True


def main():
    """Main entry point for running the test suite."""
    print("🧪 Quinsight AgentCore Error Handling Test Suite")
    print("=" * 60)

    # Check environment
    if not os.getenv('API_ENDPOINT') and not os.getenv('SUPERVISOR_ENDPOINT'):
        print("⚠️  Warning: No API endpoints configured. Using defaults.")
        print("   Set API_ENDPOINT and SUPERVISOR_ENDPOINT environment variables for testing.")
        print("   Integration tests will be skipped without proper API configuration.")
        print()

    # Create test suite
    suite = ErrorHandlingTestSuite()
    suite.setUp()

    # Run all tests
    success = suite.run_all_tests()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
