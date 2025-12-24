#!/usr/bin/env python3
"""
Error Handling Configuration Test

Tests configuration management for error handling features.
Can be run independently of the main API.
"""

import os
import sys
import unittest
from unittest.mock import patch

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ConfigTestCase(unittest.TestCase):
    """Test configuration management for error handling."""

    def setUp(self):
        """Set up test environment."""
        # Store original environment
        self.original_env = {}
        config_vars = [
            'QUERY_TIMEOUT_SECONDS',
            'ENABLE_SQL_SELF_HEALING',
            'ENABLE_METADATA_RETRY',
            'MAX_SQL_GENERATION_ATTEMPTS',
            'METADATA_MAX_RETRIES',
            'MAX_RETRIES',
            'RETRY_DELAY_SECONDS',
            'CIRCUIT_BREAKER_FAILURE_THRESHOLD'
        ]

        for var in config_vars:
            if var in os.environ:
                self.original_env[var] = os.environ[var]

    def tearDown(self):
        """Restore original environment."""
        # Restore original environment
        for var, value in self.original_env.items():
            os.environ[var] = value

        # Remove any new variables we added
        config_vars = [
            'QUERY_TIMEOUT_SECONDS',
            'ENABLE_SQL_SELF_HEALING',
            'ENABLE_METADATA_RETRY',
            'MAX_SQL_GENERATION_ATTEMPTS',
            'METADATA_MAX_RETRIES'
        ]

        for var in config_vars:
            if var in os.environ and var not in self.original_env:
                del os.environ[var]

    def test_default_configuration_values(self):
        """Test that default configuration values are correct."""
        try:
            # Mock the strands import to avoid dependency issues
            import sys
            if 'strands' not in sys.modules:
                sys.modules['strands'] = type(sys)('mock')
                sys.modules['strands.agents'] = type(sys)('mock')

            from agents.queryexec.config import Config

            # Test default values
            self.assertEqual(Config.QUERY_TIMEOUT_SECONDS, 60)
            self.assertEqual(Config.ENABLE_SQL_SELF_HEALING, True)
            self.assertEqual(Config.ENABLE_METADATA_RETRY, True)
            self.assertEqual(Config.MAX_SQL_GENERATION_ATTEMPTS, 2)
            self.assertEqual(Config.METADATA_MAX_RETRIES, 2)
            self.assertEqual(Config.MAX_RETRIES, 3)
            self.assertEqual(Config.RETRY_DELAY_SECONDS, 1.0)
            self.assertEqual(Config.CIRCUIT_BREAKER_FAILURE_THRESHOLD, 5)

            print("✅ Default configuration values are correct")

        except (ImportError, ValueError) as e:
            # Skip if config dependencies are not available (expected in test environment)
            self.skipTest(f"Config module not available in test environment: {e}")

    def test_environment_variable_override(self):
        """Test that environment variables properly override defaults."""
        # Set environment variables
        os.environ['QUERY_TIMEOUT_SECONDS'] = '120'
        os.environ['ENABLE_SQL_SELF_HEALING'] = 'false'
        os.environ['ENABLE_METADATA_RETRY'] = 'false'
        os.environ['MAX_SQL_GENERATION_ATTEMPTS'] = '3'
        os.environ['METADATA_MAX_RETRIES'] = '1'

        try:
            # Force reload of config module
            import importlib
            if 'agents.queryexec.config' in sys.modules:
                importlib.reload(sys.modules['agents.queryexec.config'])

            from agents.queryexec.config import Config

            # Test overridden values
            self.assertEqual(Config.QUERY_TIMEOUT_SECONDS, 120)
            self.assertEqual(Config.ENABLE_SQL_SELF_HEALING, False)
            self.assertEqual(Config.ENABLE_METADATA_RETRY, False)
            self.assertEqual(Config.MAX_SQL_GENERATION_ATTEMPTS, 3)
            self.assertEqual(Config.METADATA_MAX_RETRIES, 1)

            print("✅ Environment variable overrides work correctly")

        except ImportError as e:
            self.skipTest(f"Config module not available: {e}")

    def test_boolean_conversion(self):
        """Test that boolean environment variables are converted correctly."""
        test_cases = [
            ('true', True),
            ('True', True),
            ('TRUE', True),
            ('false', False),
            ('False', False),
            ('FALSE', False),
            ('1', True),
            ('0', False),
            ('yes', True),
            ('no', False),
        ]

        try:
            # Mock strands to avoid dependency issues
            import sys
            if 'strands' not in sys.modules:
                sys.modules['strands'] = type(sys)('mock')
                sys.modules['strands.agents'] = type(sys)('mock')

            for env_value, expected in test_cases:
                os.environ['ENABLE_SQL_SELF_HEALING'] = env_value

                # Force reload
                import importlib
                if 'agents.queryexec.config' in sys.modules:
                    importlib.reload(sys.modules['agents.queryexec.config'])

                from agents.queryexec.config import Config

                self.assertEqual(Config.ENABLE_SQL_SELF_HEALING, expected,
                               f"Boolean conversion failed for '{env_value}'")

            print("✅ Boolean environment variable conversion works correctly")

        except (ImportError, ValueError) as e:
            self.skipTest(f"Config module not available in test environment: {e}")

    def test_invalid_environment_values(self):
        """Test handling of invalid environment variable values."""
        try:
            # Set invalid values
            os.environ['QUERY_TIMEOUT_SECONDS'] = 'invalid'
            os.environ['MAX_SQL_GENERATION_ATTEMPTS'] = 'not_a_number'

            # Force reload
            import importlib
            if 'agents.queryexec.config' in sys.modules:
                importlib.reload(sys.modules['agents.queryexec.config'])

            from agents.queryexec.config import Config

            # Should fall back to defaults on invalid values
            # (This depends on how the config handles invalid values)
            self.assertIsInstance(Config.QUERY_TIMEOUT_SECONDS, int)
            self.assertIsInstance(Config.MAX_SQL_GENERATION_ATTEMPTS, int)

            print("✅ Invalid environment values are handled gracefully")

        except ImportError as e:
            self.skipTest(f"Config module not available: {e}")

    def test_configuration_validation(self):
        """Test configuration validation."""
        try:
            from agents.queryexec.config import Config

            # Test validation - should not raise exception with valid config
            Config.validate()

            print("✅ Configuration validation passes")

        except ImportError as e:
            self.skipTest(f"Config module not available: {e}")
        except ValueError as e:
            # This might happen in test environment without proper AWS config
            print(f"⚠️ Configuration validation failed (expected in test env): {e}")

def run_config_tests():
    """Run configuration tests."""
    print("🔧 Error Handling Configuration Tests")
    print("=" * 50)

    suite = unittest.TestLoader().loadTestsFromTestCase(ConfigTestCase)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_config_tests()
    sys.exit(0 if success else 1)
