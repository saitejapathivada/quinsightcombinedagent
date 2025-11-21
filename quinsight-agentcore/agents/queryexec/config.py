"""
Configuration module for Query Execution Agent.
Loads settings from environment variables with sensible defaults.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""
    
    # Application
    APP_NAME = os.getenv("APP_NAME", "queryexec")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # AWS Bedrock
    BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-sonnet-20240229-v1:0")
    BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-west-2")
    AGENTCORE_RUNTIME_ARN = os.getenv("AGENTCORE_RUNTIME_ARN", "")

    # Amazon Redshift (Provisioned Cluster - same as FAQ Lambda)
    REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
    REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
    REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
    REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
    REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")

    # Query Execution
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_DELAY_SECONDS = int(os.getenv("RETRY_DELAY_SECONDS", "1"))
    QUERY_TIMEOUT_SECONDS = int(os.getenv("QUERY_TIMEOUT_SECONDS", "300"))
    DEFAULT_MAX_ROWS = int(os.getenv("DEFAULT_MAX_ROWS", "5000"))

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
            "query_timeout": cls.QUERY_TIMEOUT_SECONDS,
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

