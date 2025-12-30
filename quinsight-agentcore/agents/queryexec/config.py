"""
Configuration Module for Query Execution Agent

This module manages all configuration settings for the Query Execution Agent, loading
values from environment variables with sensible defaults. Configuration includes AWS
Bedrock model settings, Redshift connection details, query execution parameters, and
feature flags.

All configuration values can be set via environment variables, with defaults provided
for development. The module also provides validation and dictionary conversion methods
for debugging and logging purposes.

Environment Variables:
    AWS Bedrock:
        BEDROCK_MODEL_ID: Claude model ID (default: anthropic.claude-3-5-sonnet-20241022-v2:0)
        BEDROCK_REGION: AWS region for Bedrock (default: us-west-2)
    
    Redshift:
        REDSHIFT_HOST: Redshift cluster hostname
        REDSHIFT_PORT: Redshift port (default: 5439)
        REDSHIFT_USER: Redshift username
        REDSHIFT_PASSWORD: Redshift password
        REDSHIFT_DATABASE: Database name
    
    Query Execution:
        MAX_RETRIES: Maximum retry attempts (default: 3)
        RETRY_DELAY_SECONDS: Delay between retries (default: 1)
        QUERY_TIMEOUT_SECONDS: Query timeout (default: 300)
        DEFAULT_MAX_ROWS: Default row limit (default: None - no limit, returns all data)
    
    Features:
        ENABLE_QUERY_LOGGING: Enable query logging (default: true)
        ENABLE_CITATIONS: Enable citations (default: true)
        ENABLE_VIZ_HINTS: Enable visualization hints (default: true)
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()


class Config:
    """
    Application configuration loaded from environment variables.
    
    This class provides a centralized location for all configuration settings used
    throughout the Query Execution Agent. All settings can be overridden via
    environment variables.
    """
    
    # Application
    APP_NAME = os.getenv("APP_NAME", "queryexec")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # AWS Bedrock - Model ID loaded from centralized config (shared/model_config.json)
    @classmethod
    def _get_bedrock_model_id(cls):
        """Get Bedrock model ID from config file with fallback."""
        try:
            from shared.model_config import get_sql_generation_model
            return get_sql_generation_model()
        except Exception:
            return os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    
    BEDROCK_MODEL_ID = _get_bedrock_model_id.__func__(None)
    BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-west-2")
    AGENTCORE_RUNTIME_ARN = os.getenv("AGENTCORE_RUNTIME_ARN", "")

    # Amazon Redshift (Provisioned Cluster - same as FAQ Lambda)
    REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
    REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
    REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
    REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
    REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")

    # Query Execution - Retry Configuration
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_DELAY_SECONDS = float(os.getenv("RETRY_DELAY_SECONDS", "1.0"))
    RETRY_MAX_DELAY_SECONDS = float(os.getenv("RETRY_MAX_DELAY_SECONDS", "60.0"))
    RETRY_BACKOFF_FACTOR = float(os.getenv("RETRY_BACKOFF_FACTOR", "2.0"))
    # Redshift query execution timeout (actual query running on Redshift, not Lambda timeout)
    QUERY_TIMEOUT_SECONDS = int(os.getenv("QUERY_TIMEOUT_SECONDS", "60"))
    
    # Circuit Breaker Configuration
    CIRCUIT_BREAKER_FAILURE_THRESHOLD = int(os.getenv("CIRCUIT_BREAKER_FAILURE_THRESHOLD", "5"))
    CIRCUIT_BREAKER_TIMEOUT_SECONDS = int(os.getenv("CIRCUIT_BREAKER_TIMEOUT_SECONDS", "60"))
    CIRCUIT_BREAKER_SUCCESS_THRESHOLD = int(os.getenv("CIRCUIT_BREAKER_SUCCESS_THRESHOLD", "2"))
    
    # Self-Healing SQL Generation Configuration
    ENABLE_SQL_SELF_HEALING = os.getenv("ENABLE_SQL_SELF_HEALING", "true").lower() == "true"
    MAX_SQL_GENERATION_ATTEMPTS = int(os.getenv("MAX_SQL_GENERATION_ATTEMPTS", "2"))
    
    # Metadata Agent Retry Configuration
    ENABLE_METADATA_RETRY = os.getenv("ENABLE_METADATA_RETRY", "true").lower() == "true"
    METADATA_MAX_RETRIES = int(os.getenv("METADATA_MAX_RETRIES", "2"))
    
    # No row limit - return ALL data from Redshift
    DEFAULT_MAX_ROWS = None  # None means no LIMIT clause in SQL

    # Features
    ENABLE_QUERY_LOGGING = os.getenv("ENABLE_QUERY_LOGGING", "true").lower() == "true"
    ENABLE_CITATIONS = os.getenv("ENABLE_CITATIONS", "true").lower() == "true"
    ENABLE_VIZ_HINTS = os.getenv("ENABLE_VIZ_HINTS", "true").lower() == "true"
    
    @classmethod
    def validate(cls):
        """
        Validate that all required configuration values are set.
        
        Raises:
            ValueError: If required configuration is missing
        """
        required_vars = {
            "BEDROCK_MODEL_ID": cls.BEDROCK_MODEL_ID,
            "BEDROCK_REGION": cls.BEDROCK_REGION,
            "REDSHIFT_HOST": cls.REDSHIFT_HOST,
            "REDSHIFT_USER": cls.REDSHIFT_USER,
            "REDSHIFT_PASSWORD": cls.REDSHIFT_PASSWORD,
            "REDSHIFT_DATABASE": cls.REDSHIFT_DATABASE,
        }
        
        missing = [k for k, v in required_vars.items() if not v]
        
        if missing:
            raise ValueError(
                f"Missing required configuration: {', '.join(missing)}"
            )
    
    @classmethod
    def to_dict(cls):
        """
        Convert configuration to dictionary for logging/debugging.
        
        Returns:
            Dictionary of configuration values (excluding sensitive data)
        """
        return {
            "app_name": cls.APP_NAME,
            "log_level": cls.LOG_LEVEL,
            "bedrock_model_id": cls.BEDROCK_MODEL_ID,
            "bedrock_region": cls.BEDROCK_REGION,
            "redshift_host": cls.REDSHIFT_HOST,
            "redshift_port": cls.REDSHIFT_PORT,
            "redshift_database": cls.REDSHIFT_DATABASE,
            "max_retries": cls.MAX_RETRIES,
            "retry_delay": cls.RETRY_DELAY_SECONDS,
            "retry_max_delay": cls.RETRY_MAX_DELAY_SECONDS,
            "retry_backoff_factor": cls.RETRY_BACKOFF_FACTOR,
            "query_timeout": cls.QUERY_TIMEOUT_SECONDS,
            "circuit_breaker": {
                "failure_threshold": cls.CIRCUIT_BREAKER_FAILURE_THRESHOLD,
                "timeout": cls.CIRCUIT_BREAKER_TIMEOUT_SECONDS,
                "success_threshold": cls.CIRCUIT_BREAKER_SUCCESS_THRESHOLD,
            },
            "self_healing": {
                "enabled": cls.ENABLE_SQL_SELF_HEALING,
                "max_attempts": cls.MAX_SQL_GENERATION_ATTEMPTS,
            },
            "metadata_retry": {
                "enabled": cls.ENABLE_METADATA_RETRY,
                "max_retries": cls.METADATA_MAX_RETRIES,
            },
            "features": {
                "query_logging": cls.ENABLE_QUERY_LOGGING,
                "citations": cls.ENABLE_CITATIONS,
                "viz_hints": cls.ENABLE_VIZ_HINTS,
            }
        }


# Validate configuration on import (optional - fails gracefully)
try:
    Config.validate()
except ValueError as e:
    # Config validation will happen at runtime
    # This allows the module to be imported without all env vars set
    pass

