"""
Langfuse configuration helper for AgentCore runtimes.

This module centralizes Langfuse client initialization so it can be reused
across multiple agents (supervisor, queryexec, viz, metadata).

It is intentionally defensive: if Langfuse is not configured or the SDK is
not installed, the application continues to work without observability.
"""

from __future__ import annotations

import logging
from typing import Any, Optional
import base64
import os

logger = logging.getLogger(__name__)


def get_langfuse_client() -> Optional[Any]:
    """
    Initialize and return a Langfuse client instance if available.

    The client is configured via standard environment variables:
    - LANGFUSE_PUBLIC_KEY
    - LANGFUSE_SECRET_KEY
    - LANGFUSE_BASE_URL

    Returns:
        Langfuse client instance, or None if Langfuse is not available.
    """
    try:
        from langfuse import get_client  # type: ignore[import]
    except Exception as import_err:  # pragma: no cover - optional dependency
        logger.info(
            "Langfuse SDK not installed or failed to import, "
            "observability is disabled: %s",
            import_err,
        )
        return None

    try:
        # Initialize Langfuse client with environment variables
        client = get_client()
        logger.info("Langfuse client initialized successfully")
        return client
    except Exception as init_err:  # pragma: no cover - defensive
        logger.warning(
            "Langfuse client could not be initialized, "
            "observability is disabled: %s",
            init_err,
        )
        return None


def configure_otel_for_langfuse() -> None:
    """
    Configure OpenTelemetry exporter to send traces to Langfuse.
    
    This function sets up the OTEL exporter endpoint and headers based on
    Langfuse environment variables. It uses Basic Auth as per the official
    Langfuse AgentCore integration guide.
    
    Environment variables used:
    - LANGFUSE_PUBLIC_KEY
    - LANGFUSE_SECRET_KEY
    - LANGFUSE_BASE_URL
    """
    import os
    import base64
    
    public_key = os.environ.get("LANGFUSE_PUBLIC_KEY", "")
    secret_key = os.environ.get("LANGFUSE_SECRET_KEY", "")
    base_url = os.environ.get("LANGFUSE_BASE_URL", "")
    
    if not all([public_key, secret_key, base_url]):
        logger.info(
            "Langfuse credentials not fully configured, "
            "OTEL exporter will not be set up for Langfuse"
        )
        return
    
    try:
        # Build Basic Auth header for OTEL (as per official Langfuse docs)
        langfuse_auth = base64.b64encode(
            f"{public_key}:{secret_key}".encode()
        ).decode()
        
        # Configure OpenTelemetry endpoint & headers
        # According to Langfuse docs: endpoint should be /api/public/otel (not /v1/traces)
        otel_endpoint = f"{base_url}/api/public/otel"
        otel_headers = f"Authorization=Basic {langfuse_auth}"
        
        os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = otel_endpoint
        os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = otel_headers
        
        logger.info(f"OTEL exporter configured for Langfuse endpoint {otel_endpoint}")
    except Exception as e:
        logger.warning(f"Failed to configure OTEL exporter for Langfuse: {e}")

