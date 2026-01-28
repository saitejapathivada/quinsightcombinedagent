"""
Supervisor Agent - Central Orchestration Component

The Supervisor Agent serves as the primary entry point for all user interactions in the
Quinstreet data analytics platform. It implements a routing and orchestration pattern
that coordinates multiple specialized agents and tools to provide comprehensive data
analytics capabilities.

ARCHITECTURE OVERVIEW:
---------------------
The Supervisor Agent operates within the AWS Bedrock AgentCore Runtime framework, receiving
HTTP POST requests and routing them through two distinct execution paths:

1. FAQ Path (Pre-configured Queries):
   - Input: question_id (e.g., "faq_001")
   - Flow: Supervisor → FAQ Lambda → DynamoDB (SQL template) → Redshift (execution) → Viz Agent → Response
   - Use Case: Fast retrieval of pre-validated SQL queries with known results structure

2. Non-FAQ Path (Natural Language Queries):
   - Input: question (natural language, e.g., "Show me top 10 vendors by revenue")
   - Flow: Supervisor → Metadata Agent → Grounding Payload → QueryExec Agent → Lambda → Redshift → Viz Agent → Response
   - Use Case: Dynamic SQL generation from natural language with schema discovery and authorization

AGENT COORDINATION PATTERN:
---------------------------
The Supervisor implements the "Agents as Tools" pattern using the Strands Agents SDK:
- Metadata Agent: Converts NL questions to structured grounding payloads (schema discovery)
- QueryExec Agent: Generates SQL from grounding payloads, validates, and executes
- Viz Agent: Generates visualizations, KPIs, and insights from query results

Each agent is implemented as a callable tool function, allowing the Supervisor to invoke
them programmatically rather than relying on LLM tool selection.

DATA FLOW:
----------
Non-FAQ Path (Complete Flow):
1. User Question → Supervisor receives natural language question
2. Metadata Agent → Analyzes question, discovers relevant tables/columns from schema
3. Grounding Payload → Structured JSON with tables, columns, filters, aggregations
4. QueryExec Agent → Generates SQL, performs authorization checks
5. QueryExec Lambda → Executes SQL on Redshift (shared service)
6. Query Results → Returns structured data with metadata
7. Viz Agent → Generates visualizations, KPIs, insights
8. Supervisor → Combines query, data, and visualization into final response

ERROR HANDLING STRATEGY:
------------------------
The Supervisor implements graceful degradation at each step:
- Metadata Agent failure → Return error with grounding payload attempt
- QueryExec Agent failure → Return error with grounding payload (backward compatible)
- QueryExec unavailable → Return grounding payload only (Harsha's behavior)
- Viz Agent failure → Return query results without visualization
- All errors are logged with request_id for traceability

PERFORMANCE OPTIMIZATIONS:
--------------------------
- Lazy initialization of AWS clients (Lambda, DynamoDB)
- Singleton pattern for agent instances (Metadata, QueryExec, Viz)
- Cached prompts and configurations
- Direct agent invocation (no LLM tool selection overhead)
- Complete data flow with no artificial limits

Version: 1.3.0 - Complete Non-FAQ Path Implementation
"""

from observability.langfuse_config import (
    get_langfuse_client,
    configure_otel_for_langfuse,
)
import sys
from strands import Agent, tool
from strands.models import BedrockModel
from strands.agent.conversation_manager import SummarizingConversationManager
from strands.types._events import (
    ModelStreamChunkEvent,
    TextStreamEvent,
    ToolUseStreamEvent,
    ModelStopReason
)
import strands.telemetry.tracer as strands_tracer
from typing import Dict, Any, Optional, List, Tuple
from contextlib import contextmanager
import json
import re
import boto3
import os
import logging
import time
import threading
import asyncio
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Import retry utilities for Lambda invocations
try:
    from shared.retry_utils import retry_with_backoff, get_circuit_breaker, CircuitBreakerError
    from agents.queryexec.config import Config
    RETRY_UTILS_AVAILABLE = True
except ImportError:
    RETRY_UTILS_AVAILABLE = False
    # Note: Logger will be initialized after logging.basicConfig() below

# Import model configuration for summarization agent
try:
    from shared.model_config import (
        get_summarization_model,
        get_conversation_summarization_enabled,
        get_summarization_ratio,
        get_preserve_recent_messages,
    )
    MODEL_CONFIG_AVAILABLE = True
except ImportError:
    MODEL_CONFIG_AVAILABLE = False
    # Fallback defaults if config not available
    def get_summarization_model():
        return "anthropic.claude-3-haiku-20240307-v1:0"
    def get_conversation_summarization_enabled():
        return True
    def get_summarization_ratio():
        return 0.3
    def get_preserve_recent_messages():
        return 10

# Ensure project root is on PYTHONPATH (Docker/runtime safety)
for _p in ("/app", "/app/observability"):
    if _p not in sys.path:
        sys.path.append(_p)

# Disable Strands' internal OTEL exporter to prevent duplicate traces
# Langfuse will be the single source of truth for observability


class _NoOpTracer:
    """Disable Strands' internal OTEL exporter so Langfuse stays single-trace."""

    def __getattr__(self, _name):  # type: ignore[override]
        def _noop(*_args, **_kwargs):
            return None

        return _noop


if os.environ.get("DISABLE_STRANDS_OTEL", "true").lower() in {"1", "true", "yes"}:
    _noop_tracer = _NoOpTracer()

    def _get_noop_tracer():
        return _noop_tracer

    # type: ignore[attr-defined]
    strands_tracer._tracer_instance = _noop_tracer
    strands_tracer.get_tracer = _get_noop_tracer  # type: ignore[assignment]
# Configure logging FIRST, before importing any child modules
# This ensures all loggers (including child module loggers) inherit the correct configuration
# All log entries are automatically captured by CloudWatch when running in AgentCore Runtime
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()],
    # Force reconfiguration even if basicConfig was called before (Python 3.8+)
    force=True
)

# Ensure root logger propagates to all child loggers and has proper handler
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
# Remove any existing handlers to avoid duplicates
root_logger.handlers.clear()
# Add StreamHandler for CloudWatch (stdout capture)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
root_logger.addHandler(stream_handler)
# Ensure child loggers propagate to root (default is True, but being explicit)
root_logger.propagate = True

# Import observability helpers for Langfuse integration

# Import specialized agent tools using "Agents as Tools" pattern
# Each agent is implemented as a callable tool function that can be invoked directly
# by the Supervisor without relying on LLM tool selection

# Visualization Agent Tool: Generates Recharts-compatible visualizations, KPIs, and insights
# from SQL query results. Uses Claude 3 Sonnet with heuristics-based data analysis.
try:
    from agents.viz import visualization_agent_tool
except ImportError as e:
    # Use temporary logger for import-time logging (before module logger is created)
    _temp_logger = logging.getLogger(__name__)
    _temp_logger.warning(
        "Failed to import visualization_agent_tool",
        extra={"component": "supervisor", "agent": "viz", "error": str(e)},
        exc_info=True
    )
    visualization_agent_tool = None

# Query Execution Agent Tool: Generates SQL from grounding payloads, performs LLM-based
# semantic authorization, and executes queries on Redshift via Lambda function.
try:
    from agents.queryexec import query_exec_agent_tool
except ImportError as e:
    _temp_logger = logging.getLogger(__name__)
    _temp_logger.warning(
        "Failed to import query_exec_agent_tool",
        extra={"component": "supervisor", "agent": "queryexec", "error": str(e)},
        exc_info=True
    )
    query_exec_agent_tool = None

# Metadata Agent Tool: Converts natural language questions to structured grounding payloads
# by analyzing the question and discovering relevant tables/columns from schema metadata.
# Loads instructions from DynamoDB and combines with system prompt for context-aware grounding.
try:
    from agents.metadata import metadata_agent_tool
except ImportError as e:
    _temp_logger = logging.getLogger(__name__)
    _temp_logger.warning(
        "Failed to import metadata_agent_tool",
        extra={"component": "supervisor", "agent": "metadata", "error": str(e)},
        exc_info=True
    )
    metadata_agent_tool = None

# Get logger for this module (after logging is configured)
logger = logging.getLogger(__name__)

# Ensure all existing loggers (from imported modules) propagate to root and have correct level
# This fixes the issue where child module loggers might not output to CloudWatch
for logger_name in logging.Logger.manager.loggerDict:
    child_logger = logging.getLogger(logger_name)
    # Only configure if no handlers (let it propagate to root)
    if not child_logger.handlers:
        child_logger.setLevel(logging.INFO)
        child_logger.propagate = True

# Log warning about retry utilities if not available (now that logger is configured)
if not RETRY_UTILS_AVAILABLE:
    logger.warning(
        "Retry utilities not available, Lambda invocations will not have retry logic",
        extra={"component": "supervisor", "feature": "retry_utils"}
    )

# Log startup for deployment verification
logger.info("Supervisor Agent initializing", extra={"component": "supervisor", "event": "startup"})

# Configure OTEL exporter for Langfuse and initialize client
logger.info("Initializing Langfuse Client", extra={"component": "supervisor", "event": "langfuse_init"})
configure_otel_for_langfuse()
langfuse_client = get_langfuse_client()

if langfuse_client:
    logger.info(
        "Langfuse client initialized - detailed tracing enabled",
        extra={"component": "supervisor", "event": "langfuse_init", "status": "success"}
    )
else:
    logger.warning(
        "Langfuse client not available - observability will be disabled",
        extra={"component": "supervisor", "event": "langfuse_init", "status": "disabled"}
    )

# Initialize BedrockAgentCoreApp - required entry point for AgentCore Runtime
# This app handles HTTP request/response conversion and async streaming support
app = BedrockAgentCoreApp()
# Use the same CloudWatch-configured logger everywhere (including inside decorators/contextmanagers).
# No stdout/print fallbacks.
app.logger = logger

# =============================================================================
# Summarization Agent Configuration (Dedicated Model for Context Management)
# =============================================================================
# Industry standard: Use a separate, lightweight model for summarization
# to avoid concurrent invocation conflicts with the main agent.
# When context limits are hit, the SummarizingConversationManager will use
# this dedicated agent instead of the main Supervisor agent.
#
# Configuration:
#   - Model: shared/model_config.py -> MODELS["summarization"]
#   - Environment override: SUMMARIZATION_MODEL_ID
#   - Enable/disable: ENABLE_CONVERSATION_SUMMARIZATION

_summarization_model = None
_summarization_agent = None


def _get_summarization_agent() -> Optional[Agent]:
    """
    Get or create the dedicated summarization agent (singleton).

    Uses a lightweight model (e.g., Claude Haiku) for fast, cost-effective
    summarization. This agent is completely separate from the main Supervisor
    agent, preventing concurrent invocation conflicts when context limits are hit.

    The SummarizingConversationManager will call this agent when it needs to
    reduce context size, rather than trying to use the busy main agent.

    Configuration:
        - Model: shared/model_config.py -> MODELS["summarization"]
        - Can be overridden via SUMMARIZATION_MODEL_ID environment variable

    Returns:
        Agent instance for summarization, or None if initialization fails
    """
    global _summarization_model, _summarization_agent

    if _summarization_agent is not None:
        return _summarization_agent

    # Check if summarization is enabled
    if not get_conversation_summarization_enabled():
        logger.info(
            "Conversation summarization is disabled",
            extra={
                "component": "supervisor",
                "event": "summarization_disabled"
            }
        )
        return None

    try:
        # Get model ID from config (supports env var override)
        summarization_model_id = get_summarization_model()

        logger.info(
            "Initializing summarization agent",
            extra={
                "component": "supervisor",
                "model_id": summarization_model_id,
                "event": "summarization_agent_initializing"
            }
        )

        _summarization_model = BedrockModel(
            model_id=summarization_model_id,
            max_tokens=2048,
            temperature=0.1  # Low temperature for consistent summaries
        )

        _summarization_agent = Agent(
            model=_summarization_model,
            name="summarization_agent",
            system_prompt="""You are a conversation summarizer for a data analytics platform.
Your task is to create concise summaries of conversation history.

WHAT TO KEEP:
- Key questions the user asked
- SQL queries that were executed (abbreviated if long)
- Important results: row counts, key metrics, findings
- User preferences and context needed for follow-up questions
- Any errors or issues encountered

WHAT TO REMOVE:
- Raw data rows (just note "returned X rows from [table]")
- Verbose tool outputs and intermediate steps
- Duplicate information
- Technical metadata not relevant to conversation

OUTPUT FORMAT:
- Use bullet points grouped by topic/query
- Be concise but preserve critical context
- Include query summaries like: "Query 1: Top 10 vendors by revenue → 10 rows returned"
"""
        )

        logger.info(
            "Summarization agent initialized successfully",
            extra={
                "component": "supervisor",
                "model_id": summarization_model_id,
                "event": "summarization_agent_initialized"
            }
        )

        return _summarization_agent

    except Exception as e:
        logger.error(
            "Failed to initialize summarization agent",
            extra={
                "component": "supervisor",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "summarization_agent_init_failed"
            },
            exc_info=True
        )
        return None


# =============================================================================
# Structured Logging Helper Functions
# =============================================================================
# Industry standard: Use structured logging with extra dict for CloudWatch Logs Insights queries
# All logs should include correlation IDs (request_id, session_id, user_id) when available

def _log_with_context(
    level: str,
    message: str,
    request_id: Optional[str] = None,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Helper function for structured logging with correlation IDs.
    
    Industry standard: Use extra dict for structured fields instead of f-strings.
    This enables CloudWatch Logs Insights queries like:
    fields @request_id, @session_id | filter @request_id = "req-123"
    
    Args:
        level: Log level ("info", "warning", "error", "debug")
        message: Log message (plain string, no f-strings)
        request_id: Request correlation ID
        session_id: Session correlation ID
        user_id: User correlation ID
        **kwargs: Additional structured fields to include in extra dict
    """
    extra = {
        "component": "supervisor",
        **kwargs
    }
    
    # Add correlation IDs if provided
    if request_id:
        extra["request_id"] = request_id
    if session_id:
        extra["session_id"] = session_id
    if user_id:
        extra["user_id"] = user_id
    
    # Call appropriate logger method
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(message, extra=extra)

# Environment variables loaded from CDK stack configuration
# FAQ_LAMBDA_ARN: ARN of the FAQ Lambda function for pre-configured query execution
FAQ_LAMBDA_ARN = os.environ.get('FAQ_LAMBDA_ARN', '')

# ============================================================
# Runtime AuthN/AuthZ (Azure AD JWT validation + role RBAC)
# ============================================================
# The AgentCore runtime endpoint is not protected by API Gateway authorizers,
# so we validate JWT here and enforce RBAC based on Azure AD group membership.

try:
    import jwt  # PyJWT

    _JWT_AVAILABLE = True
except Exception:
    _JWT_AVAILABLE = False

ROLE_MAPPINGS_JSON = os.environ.get("ROLE_MAPPINGS_JSON", "{}")
try:
    _ROLE_MAPPINGS: Dict[str, List[str]] = json.loads(
        ROLE_MAPPINGS_JSON) if ROLE_MAPPINGS_JSON else {}
except Exception:
    _ROLE_MAPPINGS = {}


def _validate_jwt_and_extract_identity(auth_header: str) -> tuple[str, str, List[str]]:
    """
    AgentCore inbound authorizer already validated the token.
    Decode claims (without signature verification) to extract (oid, email, groups).
    - oid: Used for header validation (frontend sends this in Custom-Userid header)
    - email: Used for internal user tracking (Langfuse, logging, etc.)
    """
    if not _JWT_AVAILABLE:
        raise RuntimeError("PyJWT not available in runtime container")

    if not auth_header or not isinstance(auth_header, str) or not auth_header.lower().startswith("bearer "):
        raise ValueError(
            "Missing or invalid Authorization header (expected 'Bearer <token>')")

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        raise ValueError("Empty bearer token")

    decoded = jwt.decode(
        token,
        options={
            "verify_signature": False,
            "verify_aud": False,
            "verify_exp": False,
        },
    )

    # Extract oid for header validation (frontend sends this in Custom-Userid header)
    oid = decoded.get("oid")
    if not oid:
        raise ValueError("Token missing oid claim")

    # Extract email for internal user tracking (Langfuse, logging, etc.)
    # Fallback to unique_name or email if upn not available
    email = decoded.get("upn") or decoded.get(
        "unique_name") or decoded.get("email")
    if not email:
        raise ValueError(
            "Token missing email claim (upn, unique_name, or email)")

    groups = decoded.get("groups", []) or []
    return str(oid), str(email), [str(g) for g in groups if g]


def _validate_role_access(user_groups: List[str], requested_role: Optional[str]) -> tuple[bool, str]:
    """RBAC: user_groups must intersect groups mapped to requested_role."""
    if not requested_role:
        return False, "activeRole is required"
    if requested_role not in _ROLE_MAPPINGS:
        return False, f"Unknown role: {requested_role}"
    allowed_groups = _ROLE_MAPPINGS.get(requested_role) or []
    if not allowed_groups:
        return False, f"Role {requested_role} has no groups configured"

    user_group_set = {str(g).lower().strip() for g in user_groups if g}
    allowed_group_set = {str(g).lower().strip() for g in allowed_groups if g}
    if not (user_group_set & allowed_group_set):
        return False, f"User groups do not match required groups for role {requested_role}"
    return True, "Authorized"


# AWS clients initialized lazily to avoid module-level failures during import
# Lambda client is created on first use to support both local development and Docker deployment
_lambda_client = None

# Initialize circuit breakers for Lambda invocations and metadata agent
if RETRY_UTILS_AVAILABLE:
    _faq_lambda_circuit_breaker = get_circuit_breaker(
        name="lambda_faq",
        failure_threshold=Config.CIRCUIT_BREAKER_FAILURE_THRESHOLD,
        timeout=Config.CIRCUIT_BREAKER_TIMEOUT_SECONDS,
        success_threshold=Config.CIRCUIT_BREAKER_SUCCESS_THRESHOLD
    )
    _queryexec_lambda_circuit_breaker = get_circuit_breaker(
        name="lambda_queryexec",
        failure_threshold=Config.CIRCUIT_BREAKER_FAILURE_THRESHOLD,
        timeout=Config.CIRCUIT_BREAKER_TIMEOUT_SECONDS,
        success_threshold=Config.CIRCUIT_BREAKER_SUCCESS_THRESHOLD
    )
    _metadata_agent_circuit_breaker = get_circuit_breaker(
        name="metadata_agent",
        failure_threshold=Config.CIRCUIT_BREAKER_FAILURE_THRESHOLD,
        timeout=Config.CIRCUIT_BREAKER_TIMEOUT_SECONDS,
        success_threshold=Config.CIRCUIT_BREAKER_SUCCESS_THRESHOLD
    )
    logger.info("Lambda and metadata agent circuit breakers initialized")
else:
    _faq_lambda_circuit_breaker = None
    _queryexec_lambda_circuit_breaker = None
    _metadata_agent_circuit_breaker = None


def get_lambda_client():
    """
    Get or create AWS Lambda client using lazy initialization pattern.

    Lazy initialization ensures the client is only created when needed, avoiding
    module-level initialization failures in environments where AWS credentials
    may not be immediately available (e.g., during import in local development).

    Returns:
        boto3 Lambda client instance (singleton pattern)
    """
    global _lambda_client
    if _lambda_client is None:
        # Get region from environment variable or default to us-west-2
        # Supports both AWS_REGION and AWS_DEFAULT_REGION for compatibility
        region = os.environ.get('AWS_REGION', os.environ.get(
            'AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client


def _invoke_lambda_with_retry(function_arn: str, payload: Dict[str, Any], circuit_breaker=None) -> Dict[str, Any]:
    """
    Invoke Lambda function with retry logic and circuit breaker protection.

    Args:
        function_arn: ARN of the Lambda function to invoke
        payload: Payload to send to the Lambda function
        circuit_breaker: Optional circuit breaker instance for protection

    Returns:
        Lambda response payload as dictionary

    Raises:
        RuntimeError: If Lambda invocation fails after all retries
        CircuitBreakerError: If circuit breaker is open
    """
    if RETRY_UTILS_AVAILABLE:
        # Use centralized retry configuration
        @retry_with_backoff(
            max_retries=Config.MAX_RETRIES,
            initial_delay=Config.RETRY_DELAY_SECONDS,
            max_delay=Config.RETRY_MAX_DELAY_SECONDS,
            backoff_factor=Config.RETRY_BACKOFF_FACTOR,
            exceptions=(Exception,)  # Retry on all exceptions
        )
        def _invoke():
            if circuit_breaker:
                # Wrap with circuit breaker
                return circuit_breaker._call_with_circuit_breaker(_do_invoke)
            else:
                return _do_invoke()

        def _do_invoke():
            response = get_lambda_client().invoke(
                FunctionName=function_arn,
                InvocationType='RequestResponse',
                Payload=json.dumps(payload)
            )

            # Check status code INSIDE retry loop - this will trigger retries for non-200 status codes
            status_code = response['StatusCode']
            if status_code != 200:
                # For non-200 status, try to read payload for error message
                # Note: We read the payload here to get error message, which means caller won't be able to read it
                # But since we're raising an exception (which triggers retry), caller won't get here anyway
                try:
                    error_payload_str = response['Payload'].read().decode(
                        'utf-8')
                    error_payload = json.loads(error_payload_str)
                    error_msg = error_payload.get(
                        'errorMessage', f'Lambda invocation failed with status {status_code}')
                except Exception as parse_error:
                    # If we can't parse the error payload, use generic message
                    error_msg = f'Lambda invocation failed with status {status_code}'
                raise RuntimeError(error_msg)

            # For 200 status, return response as-is so caller can parse it
            return response

        return _invoke()
    else:
        # Fallback: no retry, direct invocation
        response = get_lambda_client().invoke(
            FunctionName=function_arn,
            InvocationType='RequestResponse',
            Payload=json.dumps(payload)
        )
        return response


def _invoke_metadata_agent_with_retry(question: str, instructions_type: str, parent_span=None) -> str:
    """
    Invoke metadata agent with retry logic and circuit breaker protection.

    Args:
        question: User's natural language question
        instructions_type: Type of instructions to load (e.g., role name)
        parent_span: Optional parent span for tracing

    Returns:
        Grounding payload as JSON string

    Raises:
        Exception: If metadata agent invocation fails after all retries
        CircuitBreakerError: If circuit breaker is open
    """
    if not metadata_agent_tool:
        raise RuntimeError("Metadata agent tool is not available")

    if RETRY_UTILS_AVAILABLE and Config.ENABLE_METADATA_RETRY:
        # Use centralized retry configuration
        max_retries = Config.METADATA_MAX_RETRIES

        @retry_with_backoff(
            max_retries=max_retries,
            initial_delay=Config.RETRY_DELAY_SECONDS,
            max_delay=Config.RETRY_MAX_DELAY_SECONDS,
            backoff_factor=Config.RETRY_BACKOFF_FACTOR,
            exceptions=(Exception,)  # Retry on all exceptions
        )
        def _invoke():
            if _metadata_agent_circuit_breaker:
                # Wrap with circuit breaker
                return _metadata_agent_circuit_breaker._call_with_circuit_breaker(_do_invoke)
            else:
                return _do_invoke()

        def _do_invoke():
            logger.info("Invoking metadata agent tool")
            return metadata_agent_tool(
                question=question,
                instructions_type=instructions_type,
                parent_span=parent_span
            )

        return _invoke()
    else:
        # Fallback: no retry, direct invocation
        logger.info("Invoking metadata agent tool (no retry)")
        return metadata_agent_tool(
            question=question,
            instructions_type=instructions_type,
            parent_span=parent_span
        )


# =============================================================================
# Langfuse Helper Functions for Industry-Standard Error Tracking
# =============================================================================

def _update_span_with_error(span: Any, error: Exception, error_message: Optional[str] = None, **kwargs) -> None:
    """
    Industry standard: Update span with error status for easy filtering in Langfuse UI.
    
    Sets level="ERROR" and status_message for proper error tracking.
    This enables filtering failed spans in Langfuse dashboard.
    
    Args:
        span: Langfuse span object (can be None)
        error: Exception object or error string
        error_message: Optional human-readable error message
        **kwargs: Additional fields to include in output/metadata
    """
    if not span:
        return
    
    try:
        error_str = str(error) if error else error_message or "Unknown error"
        error_type = type(error).__name__ if isinstance(error, Exception) else "Error"
        
        # Industry standard: Use level="ERROR" and status_message
        update_kwargs = {
            "level": "ERROR",
            "status_message": error_str[:500],  # Langfuse limit
            "output": {
                "error": error_str,
                "error_type": error_type,
                **kwargs
            }
        }
        
        # Update span with error status
        if hasattr(span, 'update'):
            span.update(**update_kwargs)
        elif hasattr(span, 'update_trace'):
            span.update_trace(**update_kwargs)
            
    except Exception as update_err:
        app.logger.warning(
            "Failed to update span with error",
            extra={
                "component": "supervisor",
                "error": str(update_err),
                "event": "span_error_update_failed"
            },
            exc_info=True
        )


def _flush_langfuse_with_timeout(timeout: float = 2.0) -> bool:
    """
    Industry standard: Flush Langfuse with timeout to prevent blocking.
    
    In serverless/container environments, flush operations can block indefinitely.
    This function adds a timeout to prevent request timeouts.
    
    Args:
        timeout: Maximum time to wait for flush (default 2 seconds)
        
    Returns:
        True if flush succeeded, False if timeout or error
    """
    if not langfuse_client:
        return False
    
    try:
        # Use threading to implement timeout
        flush_complete = threading.Event()
        flush_error = [None]
        
        def _flush():
            try:
                langfuse_client.flush()
                flush_complete.set()
            except Exception as e:
                flush_error[0] = e
                flush_complete.set()
        
        flush_thread = threading.Thread(target=_flush, daemon=True)
        flush_thread.start()
        flush_thread.join(timeout=timeout)
        
        if flush_error[0]:
            raise flush_error[0]
        
        if not flush_complete.is_set():
            app.logger.warning(
                "Langfuse flush timed out",
                extra={
                    "component": "supervisor",
                    "timeout_seconds": timeout,
                    "event": "langfuse_flush_timeout"
                }
            )
            return False
        
        return True
        
    except Exception as flush_err:
        app.logger.warning(
            "Failed to flush Langfuse",
            extra={
                "component": "supervisor",
                "error": str(flush_err),
                "event": "langfuse_flush_failed"
            }
        )
        return False


@contextmanager
def _child_span(parent_span, name: str, *, span_type: str = "span", **span_kwargs):
    """
    Safely create a Langfuse child span using the Langfuse SDK v3 span-based API.
    
    Industry standard: Records child span failures in parent span metadata for visibility.

    Uses parent.start_span() for proper nesting.
    """
    if not parent_span or not hasattr(parent_span, 'start_span'):
        yield None
        return

    child_span = None
    span_creation_failed = False
    try:
        # Extract kwargs
        input_data = span_kwargs.get('input', {})
        metadata = span_kwargs.get('metadata', {})
        if not isinstance(metadata, dict):
            metadata = {}
        metadata['type'] = span_type

        # Create child span using parent.start_span() for proper nesting
        child_span = parent_span.start_span(
            name=name,
            input=input_data,
            metadata=metadata
        )

        # Add helper attributes for further nesting
        if hasattr(parent_span, 'trace_id'):
            child_span.trace_id = parent_span.trace_id
        if hasattr(parent_span, 'langfuse_client'):
            child_span.langfuse_client = parent_span.langfuse_client

        app.logger.info(
            "Created child span",
            extra={
                "component": "supervisor",
                "span_name": name,
                "parent_span_id": getattr(parent_span, "id", "unknown"),
                "event": "child_span_created"
            }
        )
        yield child_span

    except Exception as err:
        span_creation_failed = True
        app.logger.warning(
            "Failed to create child span",
            extra={
                "component": "supervisor",
                "span_name": name,
                "error": str(err),
                "event": "child_span_creation_failed"
            },
            exc_info=True
        )
        
        # Industry standard: Record child span failure in parent span metadata
        if parent_span and hasattr(parent_span, 'update'):
            try:
                parent_metadata = getattr(parent_span, 'metadata', {}) or {}
                if not isinstance(parent_metadata, dict):
                    parent_metadata = {}
                
                child_failures = parent_metadata.get('child_span_failures', [])
                child_failures.append({
                    "span_name": name,
                    "error": str(err),
                    "error_type": type(err).__name__
                })
                parent_metadata['child_span_failures'] = child_failures
                parent_span.update(metadata=parent_metadata)
            except Exception as meta_err:
                app.logger.debug(
                    "Failed to record child span failure in parent",
                    extra={
                        "component": "supervisor",
                        "error": str(meta_err),
                        "event": "parent_metadata_update_failed"
                    }
                )
        
        yield None
    finally:
        # End the child span
        if child_span and hasattr(child_span, 'end'):
            try:
                child_span.end()
            except Exception as end_err:
                app.logger.warning(
                    "Failed to end child span",
                    extra={
                        "component": "supervisor",
                        "span_name": name,
                        "error": str(end_err),
                        "event": "child_span_end_failed"
                    },
                    exc_info=True
                )


def _extract_agent_metrics_from_response(response_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Extract agent metrics from a tool response dictionary.

    Tools include metrics in a special _agent_metrics field in their JSON responses.
    This function extracts and returns those metrics.

    Args:
        response_dict: Parsed JSON dictionary from a tool response

    Returns:
        Dictionary with agent metrics if found, None otherwise
    """
    return response_dict.get("_agent_metrics")


def _combine_agent_metrics(agent_metrics_collected: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Combine and accumulate metrics from all agents into a single aggregated metrics object.

    This function takes individual agent metrics and creates a combined view with:
    - Total duration across all agents
    - Total cycles across all agents (sum of agent LLM cycles)
    - Total questions (always 1 per request)
    - Total tokens (input, output, total) across all agents
    - Total latency across all agents
    - Bedrock cost calculation based on token usage
    - List of agent names that contributed metrics

    Args:
        agent_metrics_collected: Dictionary mapping agent names to their metrics:
            {
                "metadata": {"duration": 1.5, "cycles": 1, "tokens": {...}, ...},
                "queryexec": {"duration": 2.3, "cycles": 1, "tokens": {...}, ...},
                "viz": {"duration": 6.6, "cycles": 1, "tokens": {...}, ...}
            }

    Returns:
        Dictionary with combined metrics:
        {
            "total_duration": float,  # Sum of all agent durations
            "total_cycles": int,       # Sum of all agent LLM cycles
            "total_questions": int,    # Question count (always 1 per request)
            "total_tokens": {
                "input": int,          # Sum of all input tokens
                "output": int,         # Sum of all output tokens
                "total": int           # Sum of all total tokens
            },
            "total_latency_ms": float, # Sum of all agent latencies
            "agent_count": int,        # Number of agents that contributed metrics
            "agents": List[str],       # List of agent names
            "cost": {                  # Bedrock cost breakdown
                "input_cost": float,   # Cost for input tokens (USD)
                "output_cost": float,  # Cost for output tokens (USD)
                "total_cost": float    # Total cost (USD)
            }
        }
    """
    if not agent_metrics_collected:
        return {}

    # Load cost configuration from model_config.py
    # Uses the configured model ID (all agents use the same model currently)
    try:
        from shared.model_config import get_bedrock_cost_per_token, get_metadata_model
        model_id = get_metadata_model()  # Get model ID from config (agents use same model)
        cost_config = get_bedrock_cost_per_token(model_id)
        INPUT_TOKEN_COST = cost_config["input"]
        OUTPUT_TOKEN_COST = cost_config["output"]
    except Exception as e:
        logger.warning(
            f"Failed to load cost config: {e}, using default pricing")
        # Default fallback: $0.15 per 1M tokens = $0.00000015 per token
        INPUT_TOKEN_COST = 0.00000015
        OUTPUT_TOKEN_COST = 0.00000015

    combined = {
        "total_duration": 0.0,
        "total_cycles": 0,  # Will accumulate agent cycles
        "total_tokens": {
            "input": 0,
            "output": 0,
            "total": 0
        },
        "total_latency_ms": 0.0,
        "agent_count": len(agent_metrics_collected),
        "agents": list(agent_metrics_collected.keys())
    }

    for agent_name, metrics in agent_metrics_collected.items():
        # Accumulate duration
        duration = metrics.get("duration", 0.0)
        if isinstance(duration, (int, float)):
            combined["total_duration"] += float(duration)

        # Accumulate cycles (sum of all agent LLM cycles)
        cycles = metrics.get("cycles", 0)
        if isinstance(cycles, int):
            combined["total_cycles"] += cycles

        # Accumulate tokens
        tokens = metrics.get("tokens", {})
        if isinstance(tokens, dict):
            combined["total_tokens"]["input"] += tokens.get("input", 0) or 0
            combined["total_tokens"]["output"] += tokens.get("output", 0) or 0
            combined["total_tokens"]["total"] += tokens.get("total", 0) or 0

        # Accumulate latency
        latency_ms = metrics.get("latency_ms", 0.0)
        if isinstance(latency_ms, (int, float)):
            combined["total_latency_ms"] += float(latency_ms)

    # Add total_questions (always 1 per request - each request represents one question)
    combined["total_questions"] = 1

    # Calculate Bedrock cost based on token usage from child agents only
    # Note: Supervisor agent tokens are not included as supervisor does not invoke LLM
    # Only tokens from metadata, queryexec, and viz agents are included
    input_tokens = combined["total_tokens"]["input"]
    output_tokens = combined["total_tokens"]["output"]

    input_cost = input_tokens * INPUT_TOKEN_COST
    output_cost = output_tokens * OUTPUT_TOKEN_COST
    total_cost = input_cost + output_cost

    combined["cost"] = {
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(total_cost, 6)
    }

    return combined


def _record_reasoning_step(
    parent_span,
    name: str,
    *,
    reason: Optional[str] = None,
    inputs: Optional[Dict[str, Any]] = None,
    outputs: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    span_type: str = "event",
) -> None:
    """Lightweight helper to document what the supervisor is thinking using Langfuse spans."""

    if not parent_span:
        return

    # Merge all input data
    payload_input: Dict[str, Any] = {}
    if reason:
        payload_input["reason"] = reason
    if inputs:
        payload_input.update(inputs)

    # Use _child_span to create Langfuse span
    with _child_span(
        parent_span,
        name,
        span_type=span_type,
        input=payload_input,
        metadata=metadata,
    ) as thinking_span:
        if thinking_span and outputs:
            try:
                thinking_span.update(output=outputs)
            except Exception as err:
                logger.warning(
                    "Failed to update reasoning span %s: %s", name, err)


def _is_general_greeting(question: str) -> bool:
    """
    Check if the question is a general greeting that should not trigger the non-FAQ path.

    Args:
        question: The user's question text

    Returns:
        True if the question is a general greeting, False otherwise
    """
    if not question:
        return False

    # Normalize the question: strip whitespace and convert to lowercase
    normalized = question.strip().lower()

    # Common greeting patterns
    greetings = [
        'hi', 'hello', 'hey', 'greetings', 'howdy',
        'hi there', 'hello there', 'hey there',
        'good morning', 'good afternoon', 'good evening',
        'morning', 'afternoon', 'evening'
    ]

    # Check if the normalized question matches any greeting exactly
    # or starts with a greeting followed by punctuation or whitespace
    for greeting in greetings:
        if normalized == greeting:
            return True
        if normalized.startswith(greeting):
            # Check if it's followed by punctuation, whitespace, or end of string
            remaining = normalized[len(greeting):].strip()
            if not remaining or remaining[0] in ',.!?;:':
                return True

    return False


def _emit_pipeline_progress(stage: str, status: str, request_id: str = None, session_id: str = None, stage_sequence: int = None, total_stages: int = 6, **kwargs) -> Dict[str, Any]:
    """
    Creates standardized pipeline progress events for streaming responses with industry-standard format.

    Args:
        stage: Pipeline stage name (router, guardrails, metadata, sql, execution, results, supervisor)
        status: Stage status (pending, in_progress, completed, error, skipped)
        request_id: Request ID for metadata
        session_id: Session ID for metadata
        stage_sequence: Sequence number of this stage (1-based)
        total_stages: Total number of stages in pipeline
        **kwargs: Optional fields to include:
            - message: Human-readable message
            - query: Generated SQL query (for sql stage)
            - rows: Number of rows returned (for execution stage)
            - data: Query result data array (for execution stage)
            - error: Error message (for error status)
            - result: Result data for completed stages

    Returns:
        Dictionary with industry-standard pipeline progress event structure
    """
    timestamp = int(time.time() * 1000)

    # Stage sequence mapping
    stage_sequences = {
        "router": 1,
        "guardrails": 2,
        "metadata": 3,
        "sql": 4,
        "execution": 5,
        "results": 6,
        "supervisor": 0  # Supervisor is not part of the main sequence
    }

    if stage_sequence is None:
        stage_sequence = stage_sequences.get(stage, 0)

    event = {
        "event_type": "pipeline_progress",
        "source": "orchestrator",
        "timestamp": timestamp,
        "data": {
            "stage": stage,
            "status": status,
            "stage_sequence": stage_sequence,
            "total_stages": total_stages
        },
        "metadata": {
            "request_id": request_id or "unknown",
            "session_id": session_id or request_id or "unknown"
        }
    }

    # Add optional fields to data
    if "message" in kwargs:
        event["data"]["message"] = kwargs["message"]
    if "query" in kwargs:
        event["data"]["result"] = {"query": kwargs["query"]}
    if "rows" in kwargs:
        if "result" not in event["data"]:
            event["data"]["result"] = {}
        event["data"]["result"]["rows"] = kwargs["rows"]
    if "data" in kwargs:
        if "result" not in event["data"]:
            event["data"]["result"] = {}
        event["data"]["result"]["data"] = kwargs["data"]
    if "error" in kwargs:
        event["data"]["error"] = kwargs["error"]
    if "result" in kwargs:
        event["data"]["result"] = kwargs["result"]

    return event


def _emit_agent_thinking(
    agent: str,
    thinking: str,
    stage: str = None,
    request_id: str = None,
    session_id: str = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Creates agent thinking events for streaming responses.

    These events surface the reasoning/thinking process of agents to the frontend,
    providing visibility into what the AI is doing at each step.

    Args:
        agent: Agent name (supervisor, metadata, sql, visualization)
        thinking: Human-readable thinking/reasoning text
        stage: Current pipeline stage (optional)
        request_id: Request ID for metadata
        session_id: Session ID for metadata
        **kwargs: Optional fields:
            - tool_name: Name of tool being called
            - inputs: Input data being processed
            - decision: Decision made by agent

    Returns:
        Dictionary with agent thinking event structure
    """
    timestamp = int(time.time() * 1000)

    event = {
        "event_type": "agent_thinking",
        "source": f"{agent}_agent",
        "timestamp": timestamp,
        "data": {
            "agent": agent,
            "thinking": thinking,
        },
        "metadata": {
            "request_id": request_id or "unknown",
            "session_id": session_id or request_id or "unknown"
        }
    }

    # Add optional fields
    if stage:
        event["data"]["stage"] = stage
    if "tool_name" in kwargs:
        event["data"]["tool_name"] = kwargs["tool_name"]
    if "inputs" in kwargs:
        event["data"]["inputs"] = kwargs["inputs"]
    if "decision" in kwargs:
        event["data"]["decision"] = kwargs["decision"]

    return event


def _extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON object from text that may contain markdown or other formatting.

    Uses bracket-matching to handle deeply nested JSON structures (e.g., visualization
    objects with multiple levels of nesting) that regex cannot reliably parse.

    Supports all chart types: line_chart, multi_line_chart, bar_chart, stacked_bar_chart,
    area_chart, stacked_area_chart, step_line, step_area, pie_chart, donut_chart,
    scatter, grouped_bar_chart, horizontal_bar_chart, composed_chart.

    Args:
        text: Text that may contain embedded JSON (e.g., markdown with JSON blocks)

    Returns:
        Parsed JSON dict if found and contains expected keys (query/visualization/data),
        None otherwise
    """
    if not text or not isinstance(text, str):
        return None

    # Strategy 1: Try to extract from markdown code blocks (```json ... ``` or ``` ... ```)
    code_block_patterns = [
        r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
        r'```\s*([\s\S]*?)\s*```',       # ``` ... ```
    ]

    for pattern in code_block_patterns:
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            try:
                parsed = json.loads(match.strip())
                if isinstance(parsed, dict) and ("query" in parsed or "visualization" in parsed or "data" in parsed):
                    logger.debug("Extracted JSON from markdown code block")
                    return parsed
            except json.JSONDecodeError:
                continue

    # Strategy 2: Bracket-matching to find balanced JSON objects
    # This handles deeply nested structures that regex cannot parse
    # Find all positions where '{' appears followed by expected keys
    start_positions = []

    # Look for JSON objects that contain expected keys
    for match in re.finditer(r'\{[^{}]*"(?:query|visualization|data)"', text):
        start_positions.append(match.start())

    # Also try from the first '{' character as fallback
    first_brace = text.find('{')
    if first_brace != -1 and first_brace not in start_positions:
        start_positions.insert(0, first_brace)

    for start_pos in start_positions:
        # Use bracket counting to find the matching closing brace
        # This correctly handles unlimited nesting depth
        depth = 0
        in_string = False
        escape_next = False
        end_pos = start_pos

        for i, char in enumerate(text[start_pos:], start=start_pos):
            if escape_next:
                escape_next = False
                continue

            if char == '\\' and in_string:
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                continue

            if in_string:
                continue

            if char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    end_pos = i + 1
                    break

        if depth == 0 and end_pos > start_pos:
            json_str = text[start_pos:end_pos]
            try:
                parsed = json.loads(json_str)
                if isinstance(parsed, dict) and ("query" in parsed or "visualization" in parsed or "data" in parsed):
                    logger.debug(
                        "Extracted JSON using bracket-matching",
                        extra={
                            "component": "supervisor",
                            "start_position": start_pos,
                            "event": "json_extraction"
                        }
                    )
                    return parsed
            except json.JSONDecodeError:
                continue

    return None


def _clean_dict_for_json(obj: Any) -> Any:
    """
    Recursively clean a dict/list to remove non-JSON-serializable objects.

    Filters out:
    - Object references (anything with __dict__ that's not a known type)
    - UUID objects (converts to string)
    - Other non-serializable types

    Returns:
        Cleaned dict/list with only JSON-serializable values, or None if object should be filtered
    """
    import uuid

    # Handle None
    if obj is None:
        return None

    # Handle primitive types
    if isinstance(obj, (str, int, float, bool)):
        return obj

    # Handle UUID - convert to string
    if isinstance(obj, uuid.UUID):
        return str(obj)

    # Check for object references BEFORE processing dict/list
    # This catches objects like Agent, Trace, etc. that have __dict__
    if hasattr(obj, '__dict__'):
        # Only process if it's a known serializable type
        if isinstance(obj, uuid.UUID):
            return str(obj)
        # Skip all other objects with __dict__ (Agent, Trace, Span, etc.)
        return None

    # Handle dict - recursively clean values
    if isinstance(obj, dict):
        cleaned = {}
        for key, value in obj.items():
            # Skip keys that commonly contain object references
            if key in ('agent', 'event_loop_cycle_trace', 'event_loop_cycle_span', 'trace', 'span', 'parent_span'):
                continue

            # Check if value is an object reference
            if hasattr(value, '__dict__') and not isinstance(value, (dict, list, str, int, float, bool, type(None))):
                # Check if it's a known serializable type
                if isinstance(value, uuid.UUID):
                    cleaned[key] = str(value)
                else:
                    # Skip object references (Agent, Trace, etc.)
                    continue
            else:
                # Recursively clean nested structures
                cleaned_value = _clean_dict_for_json(value)
                if cleaned_value is not None:
                    cleaned[key] = cleaned_value
        return cleaned if cleaned else None

    # Handle list/tuple - recursively clean items
    if isinstance(obj, (list, tuple)):
        cleaned = []
        for item in obj:
            # Check if item is an object reference
            if hasattr(item, '__dict__') and not isinstance(item, (dict, list, str, int, float, bool, type(None))):
                if isinstance(item, uuid.UUID):
                    cleaned.append(str(item))
                else:
                    # Skip object references
                    continue
            else:
                # Recursively clean nested structures
                cleaned_item = _clean_dict_for_json(item)
                if cleaned_item is not None:
                    cleaned.append(cleaned_item)
        return cleaned if cleaned else None

    # Skip unknown object types
    return None


def _convert_event_to_json(event: Any, request_id: str, session_id: str = None, accumulated_text_length: int = 0) -> Optional[Dict[str, Any]]:
    """
    Convert streaming events to JSON-serializable format with industry-standard structure.

    Handles:
    - AgentResult objects (extract final message, metrics, stop_reason)
    - TextStreamEvent, ModelStreamChunkEvent, ToolUseStreamEvent, ModelStopReason
    - Dict events (pass through or filter internal events)
    - Other Python objects (convert to dict if possible)

    Args:
        event: Event object from Strands SDK stream
        request_id: Request ID for logging
        session_id: Session ID for tracking
        accumulated_text_length: Current length of accumulated text

    Returns:
        JSON-serializable dict with industry-standard format or None (if event should be filtered)
    """
    timestamp = int(time.time() * 1000)  # Milliseconds since epoch
    metadata = {
        "request_id": request_id,
        "session_id": session_id or request_id
    }

    # Handle dict events - pass through (filter internal debug events)
    if isinstance(event, dict):
        # Filter internal debug events (optional - can be removed if client needs them)
        internal_event_keys = {"init_event_loop", "start", "start_event_loop"}
        if any(key in event for key in internal_event_keys) and len(event) == 1:
            # Skip internal events like {"init_event_loop": true}
            return None

        # Handle message events from SDK
        if "message" in event:
            # Clean message data to remove object references
            cleaned_message = _clean_dict_for_json(event["message"])
            return {
                "event_type": "supervisor_message",
                "source": "supervisor_agent",
                "timestamp": timestamp,
                "data": cleaned_message if cleaned_message is not None else {},
                "metadata": metadata
            }

        # Handle event wrapper from SDK
        if "event" in event:
            event_data = event["event"]
            # Handle messageStart
            if "messageStart" in event_data:
                return {
                    "event_type": "supervisor_message_start",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "role": event_data["messageStart"].get("role", "assistant"),
                        "content_block_count": 1
                    },
                    "metadata": metadata
                }
            # Handle contentBlockDelta - check for thinking/reasoning content first
            if "contentBlockDelta" in event_data:
                delta_data = event_data["contentBlockDelta"]
                delta = delta_data.get("delta", {}) if isinstance(delta_data.get("delta"), dict) else {}

                # Check for extended thinking/reasoning content (Claude's internal reasoning)
                # Bedrock returns thinking in delta.reasoningContent.text
                reasoning_content = delta.get("reasoningContent", {})
                thinking_text = reasoning_content.get("text", "") if isinstance(reasoning_content, dict) else ""

                if thinking_text:
                    # This is extended thinking content - emit as agent_thinking
                    return {
                        "event_type": "agent_thinking",
                        "source": "supervisor_agent",
                        "timestamp": timestamp,
                        "data": {
                            "thinking": thinking_text,
                            "content_block_index": delta_data.get("contentBlockIndex", 0),
                            "is_extended_thinking": True
                        },
                        "metadata": metadata
                    }

                # Regular text delta
                delta_text = delta.get("text", "")
                return {
                    "event_type": "supervisor_text_delta",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "delta": delta_text,
                        "content_block_index": delta_data.get("contentBlockIndex", 0),
                        "accumulated_length": accumulated_text_length + len(delta_text)
                    },
                    "metadata": metadata
                }
            # Handle contentBlockStop - Filter out (not needed by frontend)
            if "contentBlockStop" in event_data:
                return None  # Filter out - not needed by frontend
            # Handle messageStop
            if "messageStop" in event_data:
                return {
                    "event_type": "supervisor_message_stop",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "stop_reason": event_data["messageStop"].get("stopReason", "end_turn"),
                        "total_length": accumulated_text_length
                    },
                    "metadata": metadata
                }
            # Handle metadata - Filter out (not needed by frontend)
            if "metadata" in event_data:
                return None  # Filter out - not needed by frontend

        # Clean and pass through other dict events (remove object references)
        cleaned_event = _clean_dict_for_json(event)
        if cleaned_event is None or (isinstance(cleaned_event, dict) and not cleaned_event):
            # If cleaning removed everything or returned None, filter out the event
            return None

        # If the cleaned event still has useful data, return it with proper structure
        if isinstance(cleaned_event, dict):
            # Check if this looks like a text delta event (has 'data' and 'delta' keys)
            if "data" in cleaned_event and "delta" in cleaned_event:
                # This might be a text delta - extract and format properly
                delta_text = cleaned_event.get("delta", {}).get("text", "") if isinstance(
                    cleaned_event.get("delta"), dict) else cleaned_event.get("data", "")
                if delta_text:
                    return {
                        "event_type": "supervisor_text_delta",
                        "source": "supervisor_agent",
                        "timestamp": timestamp,
                        "data": {
                            "delta": delta_text if isinstance(delta_text, str) else str(delta_text),
                            "content_block_index": 0,
                            "accumulated_length": accumulated_text_length + len(delta_text) if isinstance(delta_text, str) else accumulated_text_length
                        },
                        "metadata": metadata
                    }

            # For other dict events, wrap in standardized format
            return {
                "event_type": "streaming_event",
                "source": "supervisor_agent",
                "timestamp": timestamp,
                "data": cleaned_event,
                "metadata": metadata
            }

        return None

    # Handle AgentResult objects - extract final message and metrics
    if hasattr(event, 'stop_reason') and hasattr(event, 'message') and hasattr(event, 'metrics'):
        # This is likely an AgentResult object
        try:
            stop_reason = getattr(event, 'stop_reason', None)

            # Extract message
            message = getattr(event, 'message', None)
            message_dict = None
            if message:
                if isinstance(message, dict):
                    message_dict = message
                elif hasattr(message, '__dict__'):
                    # Convert message object to dict
                    message_dict = {
                        "role": getattr(message, 'role', None),
                        "content": getattr(message, 'content', [])
                    }
                else:
                    message_dict = {"text": str(message)}

            # Extract metrics
            metrics_obj = getattr(event, 'metrics', None)
            metrics_dict = {}
            tool_execution_summary = {
                "total_tools_called": 0,
                "successful_tools": 0,
                "failed_tools": 0,
                "tools": {}
            }

            if metrics_obj:
                try:
                    # Extract token usage
                    if hasattr(metrics_obj, 'accumulated_usage'):
                        usage = getattr(metrics_obj, 'accumulated_usage', {})
                        input_tokens = getattr(usage, 'inputTokens', usage.get('inputTokens', 0)) if hasattr(
                            usage, 'inputTokens') else usage.get('inputTokens', 0)
                        output_tokens = getattr(usage, 'outputTokens', usage.get('outputTokens', 0)) if hasattr(
                            usage, 'outputTokens') else usage.get('outputTokens', 0)
                        total_tokens = getattr(usage, 'totalTokens', usage.get('totalTokens', 0)) if hasattr(
                            usage, 'totalTokens') else usage.get('totalTokens', 0)

                        metrics_dict["token_usage"] = {
                            "input_tokens": input_tokens,
                            "output_tokens": output_tokens,
                            "total_tokens": total_tokens
                        }

                        # Extract performance metrics
                        if hasattr(metrics_obj, 'accumulated_metrics'):
                            acc_metrics = getattr(
                                metrics_obj, 'accumulated_metrics', {})
                            latency_ms = acc_metrics.get('latencyMs', 0) if isinstance(
                                acc_metrics, dict) else getattr(acc_metrics, 'latencyMs', 0)

                            cycle_count = getattr(
                                metrics_obj, 'cycle_count', 0)
                            cycle_durations = getattr(
                                metrics_obj, 'cycle_durations', [])

                            metrics_dict["performance"] = {
                                "total_duration_ms": latency_ms,
                                "latency_ms": latency_ms,
                                "cycle_count": cycle_count,
                                "cycle_durations": cycle_durations if isinstance(cycle_durations, list) else []
                            }

                        # Extract tool metrics if available
                        if hasattr(metrics_obj, 'tool_metrics'):
                            tool_metrics = getattr(
                                metrics_obj, 'tool_metrics', {})
                            if tool_metrics:
                                for tool_name, tool_metric in tool_metrics.items():
                                    if hasattr(tool_metric, '__dict__'):
                                        call_count = getattr(
                                            tool_metric, 'call_count', 0)
                                        success_count = getattr(
                                            tool_metric, 'success_count', 0)
                                        error_count = getattr(
                                            tool_metric, 'error_count', 0)
                                        total_time = getattr(
                                            tool_metric, 'total_time', 0)

                                        tool_execution_summary["total_tools_called"] += call_count
                                        tool_execution_summary["successful_tools"] += success_count
                                        tool_execution_summary["failed_tools"] += error_count

                                        tool_execution_summary["tools"][tool_name] = {
                                            "call_count": call_count,
                                            "success_count": success_count,
                                            "error_count": error_count,
                                            "total_time_ms": total_time * 1000 if total_time else 0,
                                            "status": "success" if success_count > 0 and error_count == 0 else "error" if error_count > 0 else "unknown"
                                        }

                        metrics_dict["tool_execution_summary"] = tool_execution_summary
                    else:
                        # Fallback: try to convert metrics to dict
                        if hasattr(metrics_obj, '__dict__'):
                            # Extract only serializable fields
                            metrics_dict = {}
                            for key, value in metrics_obj.__dict__.items():
                                if not key.startswith('_'):
                                    try:
                                        json.dumps(value)
                                        metrics_dict[key] = value
                                    except (TypeError, ValueError):
                                        # Skip non-serializable values (like object references)
                                        pass
                        else:
                            # Skip non-dict, non-object metrics
                            metrics_dict = {}
                except Exception as metrics_error:
                    logger.debug(
                        f"Failed to extract metrics from AgentResult: {metrics_error}")
                    metrics_dict = {}

            # Build AgentResult event
            return {
                "event_type": "agent_result",
                "source": "supervisor_agent",
                "timestamp": timestamp,
                "data": {
                    "stop_reason": stop_reason,
                    "message": message_dict,
                    "metrics": metrics_dict
                },
                "metadata": {
                    **metadata,
                    "completion_status": "success" if stop_reason == "end_turn" else "interrupted"
                }
            }
        except Exception as e:
            logger.warning(
                f"Failed to convert AgentResult to dict: {e}, id={request_id}")
            return None

    # Handle TextStreamEvent
    if isinstance(event, TextStreamEvent):
        delta = getattr(event, 'delta', {})
        content_block_index = getattr(event, 'content_block_index', 0)

        # Check for extended thinking/reasoning content
        if isinstance(delta, dict):
            reasoning_content = delta.get("reasoningContent", {})
            thinking_text = reasoning_content.get("text", "") if isinstance(reasoning_content, dict) else ""

            if thinking_text:
                # This is extended thinking content - emit as agent_thinking
                return {
                    "event_type": "agent_thinking",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "thinking": thinking_text,
                        "content_block_index": content_block_index,
                        "is_extended_thinking": True
                    },
                    "metadata": metadata
                }

        # Regular text delta
        delta_text = delta.get("text", "") if isinstance(delta, dict) else str(delta)
        return {
            "event_type": "supervisor_text_delta",
            "source": "supervisor_agent",
            "timestamp": timestamp,
            "data": {
                "delta": delta_text,
                "content_block_index": content_block_index,
                "accumulated_length": accumulated_text_length + len(delta_text)
            },
            "metadata": metadata
        }

    # Handle ModelStreamChunkEvent
    if isinstance(event, ModelStreamChunkEvent):
        # ModelStreamChunkEvent is typically for internal use, but we can log it
        logger.debug(
            f"[STREAM] ModelStreamChunkEvent received - id={request_id}")
        return None  # Filter out - not needed by client

    # Handle ToolUseStreamEvent
    if isinstance(event, ToolUseStreamEvent):
        current_tool_use = getattr(event, 'current_tool_use', {})
        if isinstance(current_tool_use, dict):
            tool_use_id = current_tool_use.get("toolUseId", "")
            tool_name = current_tool_use.get("name", "")
            tool_input = current_tool_use.get("input", {})
        else:
            tool_use_id = getattr(current_tool_use, 'toolUseId', '')
            tool_name = getattr(current_tool_use, 'name', '')
            tool_input = getattr(current_tool_use, 'input', {})

        return {
            "event_type": "supervisor_tool_request",
            "source": "supervisor_agent",
            "timestamp": timestamp,
            "data": {
                "tool_use_id": tool_use_id,
                "tool_name": tool_name,
                "tool_input": tool_input,
                "request_sequence": 1  # Will be updated by caller if needed
            },
            "metadata": metadata
        }

    # Handle ModelStopReason
    if isinstance(event, ModelStopReason):
        stop_reason = getattr(event, 'stop_reason', None)
        message = getattr(event, 'message', None)
        usage = getattr(event, 'usage', None)
        metrics = getattr(event, 'metrics', None)

        # Convert message to dict if it's an object
        message_dict = None
        if message:
            if isinstance(message, dict):
                message_dict = message
            elif hasattr(message, '__dict__'):
                message_dict = {
                    "role": getattr(message, 'role', None),
                    "content": getattr(message, 'content', [])
                }
            else:
                message_dict = {"text": str(message) if message else None}

        # Convert usage to dict if it's an object
        usage_dict = None
        if usage:
            if isinstance(usage, dict):
                usage_dict = usage
            elif hasattr(usage, '__dict__'):
                usage_dict = {
                    "inputTokens": getattr(usage, 'inputTokens', 0),
                    "outputTokens": getattr(usage, 'outputTokens', 0),
                    "totalTokens": getattr(usage, 'totalTokens', 0)
                }
            else:
                usage_dict = None  # Skip non-serializable usage objects

        # Convert metrics to dict if it's an object
        metrics_dict = None
        if metrics:
            if isinstance(metrics, dict):
                metrics_dict = metrics
            elif hasattr(metrics, '__dict__'):
                # Extract only serializable fields
                metrics_dict = {}
                for key, value in metrics.__dict__.items():
                    if not key.startswith('_'):
                        try:
                            json.dumps(value)
                            metrics_dict[key] = value
                        except (TypeError, ValueError):
                            pass  # Skip non-serializable values
            else:
                metrics_dict = None  # Skip non-serializable metrics objects

        return {
            "event_type": "supervisor_stop_reason",
            "source": "supervisor_agent",
            "timestamp": timestamp,
            "data": {
                "stop_reason": stop_reason,
                "message": message_dict,
                "usage": usage_dict,
                "metrics": metrics_dict
            },
            "metadata": metadata
        }

    # Handle other objects with __dict__ attribute
    if hasattr(event, '__dict__'):
        try:
            # Try to convert to dict, filtering out object references
            event_dict = {}
            for key, value in event.__dict__.items():
                # Skip private attributes and object references
                if not key.startswith('_'):
                    # Skip object references (check for memory address patterns)
                    if isinstance(value, (str, int, float, bool, type(None))):
                        event_dict[key] = value
                    elif isinstance(value, (list, tuple)):
                        # Recursively clean list/tuple items
                        cleaned_list = []
                        for item in value:
                            if isinstance(item, (str, int, float, bool, type(None), dict)):
                                cleaned_list.append(item)
                            elif isinstance(item, list):
                                cleaned_list.append([i for i in item if isinstance(
                                    i, (str, int, float, bool, type(None), dict))])
                            else:
                                # Skip object references in lists
                                pass
                        event_dict[key] = cleaned_list
                    elif isinstance(value, dict):
                        # Recursively clean dict values
                        cleaned_dict = {}
                        for k, v in value.items():
                            if isinstance(v, (str, int, float, bool, type(None), dict, list)):
                                cleaned_dict[k] = v
                            else:
                                # Skip object references in dicts
                                pass
                        event_dict[key] = cleaned_dict
                    else:
                        # Skip non-serializable objects (don't stringify - just skip)
                        pass

            if event_dict:
                return {
                    "event_type": "streaming_event",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "event_class": type(event).__name__,
                        "event_data": event_dict
                    },
                    "metadata": metadata
                }
        except Exception as e:
            logger.debug(
                f"Failed to convert object to dict: {e}, id={request_id}")

    # Fallback: filter out unknown events instead of stringifying them
    logger.debug(
        f"Unknown event type filtered: {type(event).__name__}, id={request_id}")
    return None  # Filter out unknown events instead of stringifying


@tool
def fetch_faq_data(question_id: str, user_id: Optional[str] = None, business_unit: Optional[str] = None) -> Dict[str, Any]:
    """
    Fetch FAQ data or Saved Query data from DynamoDB and execute SQL query on Redshift.

    Routing:
    - If question_id starts with "faq_": Fetches from FAQ table
    - If question_id starts with "saved_": Fetches from Saved Queries table (requires user_id and business_unit)

    This tool implements the FAQ and Saved Query execution flow. It invokes a dedicated Lambda
    function that handles the complete query lifecycle:
    1. For FAQ: Retrieves pre-configured SQL template from FAQ DynamoDB table
    2. For Saved Query: Retrieves user's saved query from Saved Queries DynamoDB table
       (requires user_id and business_unit for access validation)
    3. Executes SQL query on Redshift provisioned cluster via direct connection
    4. Returns query and results (visualization is handled separately by Supervisor)

    ARCHITECTURE:
    The FAQ Lambda function is a shared service that:
    - Routes to FAQ table or Saved Queries table based on question_id format
    - Accesses DynamoDB to retrieve SQL templates
    - Connects directly to Redshift using redshift-connector library
    - Executes queries with proper error handling and result formatting
    - Returns structured response with query and data

    The Supervisor calls this tool when question_id is provided, indicating either
    a pre-configured FAQ query or a user's saved query.

    Args:
        question_id: The question identifier (FAQ format: "faq_001" or Saved Query: "saved_uuid")
        user_id: (Required for saved queries) User ID who owns the saved query
        business_unit: (Required for saved queries) Business unit for access validation

    Returns:
        Dictionary containing:
        {
            "sql_query": str,           # SQL query executed on Redshift
            "results": List[Dict],      # Query results as list of dictionaries
            "question_id": str          # Original question_id for reference
        }

        On error, returns:
        {
            "error": str                # Error message describing failure
        }
    """
    start_time = time.time()
    try:
        # Determine if this is a saved query
        is_saved_query = question_id.startswith("saved_")

        if is_saved_query:
            if not user_id or not business_unit:
                logger.error(
                    "Saved query requires user_id and business_unit - question_id=%s", question_id)
                return {"error": "Saved query requires user_id and business_unit"}
            logger.info(
                f"Tool invoked: fetch_faq_data (saved query), question_id={question_id}, user_id={user_id}, business_unit={business_unit}")
        else:
            logger.info(
                f"Tool invoked: fetch_faq_data (FAQ), question_id={question_id}")

        # Build payload - include user_id and business_unit for saved queries
        payload = {'question_id': question_id}
        if is_saved_query:
            payload['user_id'] = user_id
            payload['business_unit'] = business_unit

        # Invoke FAQ Lambda function synchronously with retry logic and circuit breaker
        # RequestResponse invocation type ensures we wait for the Lambda to complete
        # before proceeding. The Lambda handles DynamoDB lookup and Redshift execution.
        lambda_start = time.time()
        logger.info(
            "[PERF] Invoking FAQ Lambda with retry logic - question_id=%s", question_id)
        try:
            response = _invoke_lambda_with_retry(
                function_arn=FAQ_LAMBDA_ARN,
                payload=payload,
                circuit_breaker=_faq_lambda_circuit_breaker
            )
            lambda_duration = time.time() - lambda_start
        except CircuitBreakerError as e:
            lambda_duration = time.time() - lambda_start
            logger.error(
                "FAQ Lambda circuit breaker is open",
                extra={
                    "component": "supervisor",
                    "request_id": request_id if 'request_id' in locals() else None,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "event": "circuit_breaker_open"
                }
            )
            return {
                "error": f"FAQ service is temporarily unavailable. Please try again later."
            }
        except Exception as e:
            lambda_duration = time.time() - lambda_start
            logger.error(
                "FAQ Lambda invocation failed after retries: %s", str(e), exc_info=True)
            return {
                "error": f"Failed to invoke FAQ Lambda after retries: {str(e)}"
            }

        # Parse Lambda response payload
        # Lambda responses are returned as bytes in the Payload field
        parse_start = time.time()
        payload_str = response['Payload'].read().decode('utf-8')
        payload = json.loads(payload_str)
        parse_time = time.time() - parse_start

        # Check Lambda invocation status code
        # StatusCode 200 indicates successful invocation (not necessarily successful query execution)
        status_code = response['StatusCode']
        logger.info(
            "[PERF] FAQ Lambda responded - question_id=%s, status=%d, lambda_time=%.3fs, parse_time=%.3fs",
            question_id, status_code, lambda_duration, parse_time
        )

        if status_code != 200:
            # Lambda invocation failed (e.g., function not found, timeout, etc.)
            error_msg = payload.get('errorMessage', 'Unknown error')
            logger.error(
                f"Lambda invocation failed: status={status_code}, error={error_msg}")
            return {
                "error": f"Lambda invocation failed: {error_msg}"
            }

        # Handle Lambda proxy response format (if Lambda is behind API Gateway)
        # Direct Lambda invocation may return payload directly or wrapped in 'body' field
        if 'body' in payload:
            # API Gateway proxy format - body contains the actual response
            body = json.loads(payload['body']) if isinstance(
                payload['body'], str) else payload['body']
        else:
            # Direct Lambda response format
            body = payload

        # Check for application-level errors in Lambda response
        # Lambda may return 200 status but include error in response body
        if 'error' in body:
            logger.error(
                "FAQ Lambda returned error",
                extra={
                    "component": "supervisor",
                    "request_id": request_id if 'request_id' in locals() else None,
                    "error": body.get('error', 'Unknown error'),
                    "event": "faq_lambda_error"
                }
            )
            return {"error": body['error']}

        # Extract SQL query and results from Lambda response
        # FAQ Lambda returns: {"query": "...", "result": [...]}
        sql_query = body.get("query", "")
        results = body.get("result", [])
        row_count = len(results)

        total_duration = time.time() - start_time
        logger.info(
            "[PERF] fetch_faq_data complete - question_id=%s, rows=%d, lambda_time=%.3fs, total_time=%.3fs",
            question_id, row_count, lambda_duration, total_duration
        )

        # Return structured response for Supervisor to process
        # Supervisor will call Viz Agent with these results if visualization is needed
        return {
            "sql_query": sql_query,
            "results": results,
            "question_id": question_id
        }

    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(
            f"Error fetching FAQ data: question_id={question_id}, error={str(e)}, duration={total_duration:.2f}s", exc_info=True)
        return {
            "error": f"Failed to fetch FAQ data: {str(e)}"
        }


# Load system prompt from file for Supervisor Agent
# The system prompt defines the Supervisor's role, available tools, and routing logic
from shared.prompt_loader import load_prompt

try:
    _system_prompt = load_prompt('supervisor', 'system.md')
    logger.info(
        "Loaded supervisor system prompt",
        extra={
            "component": "supervisor",
            "event": "prompt_loaded"
        }
    )
except FileNotFoundError as e:
    logger.error(
        "Supervisor system prompt not found",
        extra={
            "component": "supervisor",
            "error": str(e),
            "event": "prompt_not_found"
        }
    )
    raise

# Collect tools list for Supervisor Agent
# Tools are registered with the Strands Agent so they can be invoked by the LLM
# Note: fetch_faq_data is NOT included - FAQ data is pre-fetched in handler before routing to Supervisor
_tools = []

# Visualization Agent Tool: Registered as tool for LLM to invoke when visualization is needed
if visualization_agent_tool:
    _tools.append(visualization_agent_tool)
    logger.info("Visualization agent tool added to supervisor tools")
else:
    logger.warning(
        "Visualization agent tool not available - supervisor will work without visualization capability")

# Query Execution Agent Tool: Registered as tool for LLM to invoke when SQL generation/execution is needed
if query_exec_agent_tool:
    _tools.append(query_exec_agent_tool)
    logger.info("Query execution agent tool added to supervisor tools")
else:
    logger.warning(
        "Query execution agent tool not available - supervisor will work without query execution capability")

# Metadata Agent Tool: Added to _tools list for LLM-driven orchestration
# The Supervisor Agent LLM will invoke this tool when processing natural language questions
if metadata_agent_tool:
    _tools.append(metadata_agent_tool)
    logger.info(
        "Metadata agent tool added to supervisor tools - available for LLM orchestration")
else:
    logger.warning(
        "Metadata agent tool not available - supervisor will not be able to process natural language questions")

# Initialize BedrockModel and Supervisor Agent
# Model ID is loaded from centralized config (shared/model_config.json)
try:
    from shared.model_config import (
        get_supervisor_model,
        get_extended_thinking_enabled,
        get_extended_thinking_budget
    )
    model_id = get_supervisor_model()
    logger.info(
        "Loaded Supervisor model from config",
        extra={
            "component": "supervisor",
            "model_id": model_id,
            "event": "model_config_loaded"
        }
    )
except Exception as e:
    logger.warning(
        "Failed to load model config, using fallback",
        extra={
            "component": "supervisor",
            "error": str(e),
            "event": "model_config_fallback"
        },
        exc_info=True
    )
    model_id = os.getenv("BEDROCK_MODEL_ID",
                         "anthropic.claude-3-5-sonnet-20241022-v2:0")

# Log model ID prominently for deployment verification and debugging
# This helps verify the correct model is being used in production
logger.info("=" * 80)
logger.info(
    "SUPERVISOR AGENT STARTING",
    extra={
        "component": "supervisor",
        "model_id": model_id,
        "event": "agent_startup"
    }
)
logger.info("=" * 80)
image_version = os.getenv("IMAGE_VERSION")
if image_version:
    logger.info(
        "Docker Image Version",
        extra={
            "component": "supervisor",
            "image_version": image_version,
            "event": "image_version"
        }
    )
logger.info("=" * 80)

# Initialize BedrockModel with configured model ID
# BedrockModel is the Strands SDK wrapper for AWS Bedrock model invocation
# Extended thinking enables Claude's internal reasoning (like ChatGPT o1)
additional_request_fields = {}
if get_extended_thinking_enabled():
    additional_request_fields["thinking"] = {
        "type": "enabled",
        "budget_tokens": get_extended_thinking_budget()
    }
    logger.info(
        "Extended thinking enabled for supervisor",
        extra={
            "component": "supervisor",
            "thinking_budget": get_extended_thinking_budget(),
            "event": "extended_thinking_enabled"
        }
    )

model = BedrockModel(
    model_id=model_id,
    additional_request_fields=additional_request_fields if additional_request_fields else None
)
logger.info(
    "BedrockModel initialized successfully",
    extra={
        "component": "supervisor",
        "model_id": model_id,
        "extended_thinking": get_extended_thinking_enabled(),
        "event": "bedrock_model_initialized"
    }
)

# Session-Based Conversation Manager Cache
# Maintains conversation history per session while creating new agents per request.
# This enables:
# - Conversation context preserved within a session (same session_id = same conversation manager)
# - No lock contention between concurrent requests (new agent per request)
# - Session isolation (different session_id = different conversation manager)
#
# What stays shared (stateless/immutable):
# - model = BedrockModel(...) - stateless
# - _system_prompt (string) - immutable
# - _tools (list of tool functions) - stateless
#
# What is per-session (has state but shared within session):
# - SummarizingConversationManager() - tracks conversation history per session
#
# What is per-request (isolates concurrency):
# - Agent() instance - has internal state and locks

# Cache for session-based conversation state
# We need to store BOTH the conversation_manager AND the messages history
# because the Agent doesn't automatically load messages from the conversation_manager
# Key: session_id, Value: dict with 'conversation_manager' and 'messages'
_session_state: Dict[str, Dict[str, Any]] = {}

# Maximum number of sessions to cache (LRU-style cleanup)
_MAX_SESSION_CACHE_SIZE = 1000

# Storage for pre-executed FAQ data (used when FAQ path routes through Supervisor)
# Key: request_id, Value: dict with 'sql_query', 'results', 'columns'
# This allows the Supervisor to pass FAQ results to visualization_agent_tool
_current_request_faq_data: Dict[str, Dict[str, Any]] = {}


def _get_session_state(session_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Get or create session state (conversation_manager + messages) for the given session.

    Uses SummarizingConversationManager with a DEDICATED summarization agent
    (configured in shared/model_config.py) to avoid concurrent invocation
    conflicts when context limits are hit.

    The dedicated summarization agent uses a lightweight model (e.g., Claude Haiku)
    that is completely separate from the main Supervisor agent. This prevents the
    "Agent is already processing a request" error that occurs when the conversation
    manager tries to summarize while the main agent is busy.

    Configuration (via shared/model_config.py):
        - Model: MODELS["summarization"]
        - Ratio: FEATURES["summarization_ratio"]
        - Preserve: FEATURES["preserve_recent_messages"]
        - Enable/Disable: FEATURES["conversation_summarization"]

    Args:
        session_id: Session identifier for conversation continuity (optional)

    Returns:
        Dict with 'conversation_manager' and 'messages' keys
    """
    global _session_state

    def _create_conversation_manager():
        """Helper to create conversation manager with dedicated summarization agent."""
        if not get_conversation_summarization_enabled():
            logger.info(
                "Conversation summarization disabled, using no conversation manager",
                extra={"component": "supervisor", "event": "summarization_disabled"}
            )
            return None

        try:
            # Get dedicated summarization agent (uses lightweight model like Haiku)
            summarization_agent = _get_summarization_agent()

            if summarization_agent is None:
                logger.warning(
                    "Summarization agent not available, using default conversation manager",
                    extra={"component": "supervisor", "event": "summarization_agent_unavailable"}
                )
                # Fall back to default (will use main agent - may cause concurrent invocation issues)
                return SummarizingConversationManager(
                    summary_ratio=get_summarization_ratio(),
                    preserve_recent_messages=get_preserve_recent_messages()
                )

            # Create conversation manager with dedicated summarization agent
            # This is the KEY fix: when context limit is hit, the conversation manager
            # will use this separate agent instead of the busy main agent
            conversation_manager = SummarizingConversationManager(
                summary_ratio=get_summarization_ratio(),
                preserve_recent_messages=get_preserve_recent_messages(),
                summarization_agent=summarization_agent  # ← Dedicated agent prevents conflicts!
            )

            logger.info(
                "Created SummarizingConversationManager with dedicated summarization agent",
                extra={
                    "component": "supervisor",
                    "summarization_model": get_summarization_model(),
                    "summary_ratio": get_summarization_ratio(),
                    "preserve_recent_messages": get_preserve_recent_messages(),
                    "event": "conversation_manager_created"
                }
            )

            return conversation_manager

        except Exception as e:
            logger.error(
                "Failed to create conversation manager with dedicated agent",
                extra={
                    "component": "supervisor",
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "event": "conversation_manager_creation_failed"
                },
                exc_info=True
            )
            return None

    # If no session_id, create fresh state (no history)
    if not session_id:
        logger.debug("No session_id provided, creating fresh session state")
        return {
            'conversation_manager': _create_conversation_manager(),
            'messages': []
        }

    # Check if we already have state for this session
    if session_id in _session_state:
        msg_count = len(_session_state[session_id].get('messages', []))
        logger.info(
            "Reusing session state",
            extra={
                "component": "supervisor",
                "session_id": session_id[:20] if session_id else None,
                "message_count": msg_count,
                "event": "session_reuse"
            }
        )
        return _session_state[session_id]

    # Create new state for this session
    logger.info(
        "Creating new session state with dedicated summarization agent",
        extra={
            "component": "supervisor",
            "session_id": session_id[:20] if session_id else None,
            "event": "session_create"
        }
    )

    state = {
        'conversation_manager': _create_conversation_manager(),
        'messages': []
    }

    # Cache cleanup if too many sessions (simple LRU-style: remove oldest)
    if len(_session_state) >= _MAX_SESSION_CACHE_SIZE:
        # Remove first (oldest) item
        oldest_session = next(iter(_session_state))
        del _session_state[oldest_session]
        logger.info(
            "Session cache full, removed oldest session",
            extra={
                "component": "supervisor",
                "oldest_session_id": oldest_session[:20] if oldest_session else None,
                "cache_size": len(_session_state),
                "max_cache_size": _MAX_SESSION_CACHE_SIZE,
                "event": "session_cache_cleanup"
            }
        )

    # Cache the new state
    _session_state[session_id] = state

    return state


def _save_session_messages(session_id: Optional[str], messages: List[Any]):
    """
    Save the agent's messages back to the session state after a request completes.

    Args:
        session_id: Session identifier
        messages: The agent's messages list after processing
    """
    global _session_state

    if not session_id or session_id not in _session_state:
        return

    _session_state[session_id]['messages'] = list(messages)  # Make a copy
    logger.info(
        "Saved messages to session",
        extra={
            "component": "supervisor",
            "session_id": session_id[:20] if session_id else None,
            "message_count": len(messages),
            "event": "session_messages_saved"
        }
    )


def _validate_and_clean_messages(messages: List[Any]) -> List[Any]:
    """
    Validate and clean conversation messages before sending to Claude API.

    Fixes 3 common Bedrock API validation errors:
    1. "If an assistant message contains thinking blocks, first block must be thinking"
       - Reorders content blocks: thinking first, then text, then toolUse
    2. "tool_use ids found without tool_result blocks immediately after"
       - Removes orphan toolUse blocks that have no matching toolResult
    3. "number of toolResult blocks exceeds number of toolUse blocks"
       - Removes extra toolResult blocks that have no matching toolUse

    Args:
        messages: List of conversation messages

    Returns:
        Cleaned list of messages safe for Claude API
    """
    if not messages:
        return []

    cleaned_messages = []

    # First pass: collect all toolUse IDs from assistant messages
    # and all toolResult IDs from user messages
    all_tool_use_ids = set()
    all_tool_result_ids = set()

    for msg in messages:
        if not msg:
            continue

        # Get message role and content
        role = msg.get('role') if isinstance(msg, dict) else getattr(msg, 'role', None)
        content = msg.get('content', []) if isinstance(msg, dict) else getattr(msg, 'content', [])

        if not content or not isinstance(content, list):
            continue

        for block in content:
            if not isinstance(block, dict):
                continue

            # Track toolUse IDs (from assistant messages)
            if 'toolUse' in block:
                tool_use = block['toolUse']
                tool_use_id = tool_use.get('toolUseId') if isinstance(tool_use, dict) else getattr(tool_use, 'toolUseId', None)
                if tool_use_id:
                    all_tool_use_ids.add(tool_use_id)

            # Track toolResult IDs (from user messages)
            if 'toolResult' in block:
                tool_result = block['toolResult']
                tool_result_id = tool_result.get('toolUseId') if isinstance(tool_result, dict) else getattr(tool_result, 'toolUseId', None)
                if tool_result_id:
                    all_tool_result_ids.add(tool_result_id)

    # Find matched pairs (toolUse IDs that have corresponding toolResults)
    matched_tool_ids = all_tool_use_ids & all_tool_result_ids

    orphan_tool_use_count = len(all_tool_use_ids - matched_tool_ids)
    orphan_tool_result_count = len(all_tool_result_ids - matched_tool_ids)

    if orphan_tool_use_count > 0 or orphan_tool_result_count > 0:
        logger.info(
            "Message validation: found orphan tool blocks to clean",
            extra={
                "component": "supervisor",
                "total_tool_use_ids": len(all_tool_use_ids),
                "total_tool_result_ids": len(all_tool_result_ids),
                "matched_tool_ids": len(matched_tool_ids),
                "orphan_tool_use": orphan_tool_use_count,
                "orphan_tool_result": orphan_tool_result_count,
                "event": "message_validation_analysis"
            }
        )

    # Second pass: clean each message
    for msg in messages:
        if not msg:
            continue

        # Handle both dict and object-style messages
        if isinstance(msg, dict):
            role = msg.get('role')
            content = msg.get('content', [])
        else:
            role = getattr(msg, 'role', None)
            content = getattr(msg, 'content', [])

        if not role:
            continue

        # Process content blocks
        if not content or not isinstance(content, list):
            # Keep messages with simple string content or empty content
            cleaned_messages.append(msg)
            continue

        # Clean content blocks based on role
        cleaned_content = []

        if role == 'assistant':
            # For assistant messages:
            # 1. Separate content by type
            # 2. Reorder: thinking first, then text, then toolUse
            # 3. Only include toolUse blocks that have matching toolResults

            thinking_blocks = []
            text_blocks = []
            tool_use_blocks = []
            other_blocks = []

            for block in content:
                if not isinstance(block, dict):
                    other_blocks.append(block)
                    continue

                # Identify block type
                if 'thinking' in block or 'reasoningContent' in block:
                    thinking_blocks.append(block)
                elif 'text' in block:
                    text_blocks.append(block)
                elif 'toolUse' in block:
                    # Only include if there's a matching toolResult
                    tool_use = block['toolUse']
                    tool_use_id = tool_use.get('toolUseId') if isinstance(tool_use, dict) else getattr(tool_use, 'toolUseId', None)
                    if tool_use_id and tool_use_id in matched_tool_ids:
                        tool_use_blocks.append(block)
                    else:
                        logger.debug(
                            "Removing orphan toolUse block",
                            extra={
                                "component": "supervisor",
                                "tool_use_id": tool_use_id[:20] if tool_use_id else None,
                                "event": "orphan_tool_use_removed"
                            }
                        )
                else:
                    other_blocks.append(block)

            # Rebuild content in correct order: thinking -> text -> toolUse -> other
            cleaned_content = thinking_blocks + text_blocks + tool_use_blocks + other_blocks

        elif role == 'user':
            # For user messages:
            # Only include toolResult blocks that have matching toolUse
            for block in content:
                if not isinstance(block, dict):
                    cleaned_content.append(block)
                    continue

                if 'toolResult' in block:
                    tool_result = block['toolResult']
                    tool_result_id = tool_result.get('toolUseId') if isinstance(tool_result, dict) else getattr(tool_result, 'toolUseId', None)
                    if tool_result_id and tool_result_id in matched_tool_ids:
                        cleaned_content.append(block)
                    else:
                        logger.debug(
                            "Removing orphan toolResult block",
                            extra={
                                "component": "supervisor",
                                "tool_result_id": tool_result_id[:20] if tool_result_id else None,
                                "event": "orphan_tool_result_removed"
                            }
                        )
                else:
                    cleaned_content.append(block)
        else:
            # For other roles (system, etc.), keep as-is
            cleaned_content = content

        # Skip empty assistant messages (all content was removed)
        if role == 'assistant' and not cleaned_content:
            logger.debug(
                "Removing empty assistant message after cleaning",
                extra={"component": "supervisor", "event": "empty_message_removed"}
            )
            continue

        # Create cleaned message
        if isinstance(msg, dict):
            cleaned_msg = dict(msg)
            cleaned_msg['content'] = cleaned_content
        else:
            # For object-style messages, create a dict copy
            cleaned_msg = {
                'role': role,
                'content': cleaned_content
            }
            # Copy other attributes if present
            for attr in ['name', 'tool_call_id']:
                if hasattr(msg, attr):
                    cleaned_msg[attr] = getattr(msg, attr)

        cleaned_messages.append(cleaned_msg)

    if len(cleaned_messages) != len(messages):
        logger.info(
            "Message validation: removed empty messages",
            extra={
                "component": "supervisor",
                "original_message_count": len(messages),
                "cleaned_message_count": len(cleaned_messages),
                "event": "message_validation_complete"
            }
        )

    return cleaned_messages


def _create_supervisor_agent(session_id: Optional[str] = None) -> Tuple[Any, Optional[str]]:
    """
    Create a new Supervisor Agent instance per request with session-based conversation history.

    Each request gets its own agent instance (isolated state, no lock contention),
    but conversation history is preserved within the same session by initializing
    the agent with previous messages.

    Args:
        session_id: Session identifier for conversation continuity (optional)
                   If provided, loads previous messages from session cache.
                   If None, starts fresh (no history).

    Returns:
        Tuple of (Agent instance, session_id used)
    """
    # Get or create session state
    state = _get_session_state(session_id)
    conversation_manager = state['conversation_manager']
    previous_messages = state['messages']

    # Validate and clean messages before using them
    # This fixes 3 Bedrock API validation errors:
    # 1. Thinking blocks must come first in assistant messages
    # 2. toolUse must have matching toolResult
    # 3. toolResult must have matching toolUse
    cleaned_messages = _validate_and_clean_messages(previous_messages) if previous_messages else None

    # Create agent with cleaned messages to maintain conversation context
    # The 'messages' parameter initializes the agent's conversation history
    agent = Agent(
        model=model,                          # Shared (stateless)
        name="supervisor_agent",
        system_prompt=_system_prompt,         # Shared (immutable)
        tools=_tools,                         # Shared (stateless)
        callback_handler=None,                # No custom callback handler
        conversation_manager=conversation_manager,
        messages=cleaned_messages  # Load validated previous conversation
    )

    if previous_messages:
        logger.info(
            "Initialized agent with validated messages from session",
            extra={
                "component": "supervisor",
                "session_id": session_id[:20] if session_id else None,
                "original_message_count": len(previous_messages),
                "cleaned_message_count": len(cleaned_messages) if cleaned_messages else 0,
                "event": "agent_initialized_with_history"
            }
        )

    return agent, session_id


tool_names = [t.__name__ if hasattr(t, '__name__') else str(t) for t in _tools]
logger.info(
    "Supervisor Agent factory initialized (per-request pattern)",
    extra={
        "component": "supervisor",
        "tool_count": len(_tools),
        "tools": tool_names,
        "event": "agent_factory_initialized"
    }
)


@contextmanager
def _langfuse_observation_context(trace_id: Optional[str], parent_obs_id: Optional[str], name: str, session_id: Optional[str] = None, trace_input: Optional[Dict[str, Any]] = None, user_id: Optional[str] = None):
    """
    Context manager for Langfuse span creation using the Langfuse SDK v3 span-based API.

    Creates a root span directly with the given name. This creates the trace automatically.
    Uses start_as_current_observation() with trace_context dict as per official Langfuse documentation.

    Reference: https://langfuse.com/docs/observability/features/trace-ids-and-distributed-tracing
    Reference: https://langfuse.com/docs/observability/features/users

    Args:
        trace_id: Trace ID (32-character hexadecimal string, will be converted to lowercase)
        parent_obs_id: Parent observation ID from caller (optional, for nested traces, 16 hex chars)
        name: Name for the root span (e.g., "Supervisor Agent")
        session_id: Session ID for grouping traces in Langfuse dashboard (optional)
        trace_input: Input data to set at trace level (optional, shows in Langfuse UI Input panel)
        user_id: User ID for user tracking and session grouping (optional, groups sessions by user)

    Yields:
        Langfuse span object or None
    """
    if not langfuse_client or not trace_id:
        # No client or trace_id - proceed without tracing
        if not langfuse_client:
            app.logger.warning(
                "Langfuse client not available",
                extra={
                    "component": "supervisor",
                    "span_name": name,
                    "event": "langfuse_client_unavailable"
                }
            )
        yield None
        return

    span = None
    observation_cm = None
    try:
        # Convert trace_id to lowercase (Langfuse requirement: 32-char lowercase hex string)
        # https://langfuse.com/docs/observability/features/trace-ids-and-distributed-tracing
        trace_id_lower = trace_id.lower() if trace_id else None
        parent_obs_id_lower = parent_obs_id.lower() if parent_obs_id else None

        app.logger.info(
            "Starting Langfuse span",
            extra={
                "component": "supervisor",
                "span_name": name,
                "trace_id": trace_id_lower[:30] if trace_id_lower else None,
                "session_id": session_id[:30] if session_id else None,
                "user_id": user_id[:30] if user_id else None,
                "event": "langfuse_span_start"
            }
        )

        # Create trace context as dict (per official Langfuse documentation)
        # Reference: https://langfuse.com/docs/observability/features/trace-ids-and-distributed-tracing
        trace_context_dict = {
            "trace_id": trace_id_lower,  # 32-character lowercase hexadecimal string
        }
        if parent_obs_id_lower:
            # 16-character lowercase hexadecimal string
            trace_context_dict["parent_span_id"] = parent_obs_id_lower

        # Create root span using start_as_current_observation() as per Langfuse documentation
        # This returns a context manager that must be entered to get the span object
        observation_cm = langfuse_client.start_as_current_observation(
            as_type="span",
            name=name,
            trace_context=trace_context_dict,  # Use dict, not TraceContext object
            metadata={"agent": "supervisor", "type": "main"}
        )

        # Enter the context manager to get the actual span object
        span = observation_cm.__enter__()
        app.logger.info(
            "Langfuse span started",
            extra={
                "component": "supervisor",
                "span_name": name,
                "span_id": getattr(span, "id", "unknown"),
                "trace_id": trace_id_lower[:30] if trace_id_lower else None,
                "event": "langfuse_span_started"
            }
        )

        # Import propagate_attributes for user tracking
        # Reference: https://langfuse.com/docs/observability/features/users
        try:
            from langfuse import propagate_attributes
        except ImportError:
            propagate_attributes = None
            app.logger.warning(
                "propagate_attributes not available, user_id will not be propagated to child observations",
                extra={
                    "component": "supervisor",
                    "event": "propagate_attributes_unavailable"
                }
            )

        # Update trace with session_id, user_id, and input if provided
        # Setting both user_id and session_id together groups sessions by user in Langfuse
        # Reference: https://langfuse.com/docs/observability/sdk/instrumentation
        # Reference: https://langfuse.com/docs/observability/features/users
        try:
            # Build update dict with all trace-level attributes
            trace_updates = {}

            if session_id:
                trace_updates["session_id"] = session_id
                app.logger.debug(
                    "Updating Langfuse trace with session_id",
                    extra={
                        "component": "supervisor",
                        "trace_id": trace_id_lower[:30] if trace_id_lower else None,
                        "session_id": str(session_id)[:30] if session_id else None,
                        "event": "trace_session_id_update"
                    }
                )

            if user_id:
                # Langfuse requires string, max 200 chars
                trace_updates["user_id"] = str(user_id)
                app.logger.debug(
                    "Updating Langfuse trace with user_id",
                    extra={
                        "component": "supervisor",
                        "trace_id": trace_id_lower[:30] if trace_id_lower else None,
                        "user_id": str(user_id)[:30] if user_id else None,
                        "event": "trace_user_id_update"
                    }
                )

            if trace_input:
                trace_updates["input"] = trace_input
                app.logger.debug(
                    "Updating Langfuse trace with input (trace_id=%s)", trace_id_lower[:30])

            # Update trace with all attributes at once
            if trace_updates:
                span.update_trace(**trace_updates)
                app.logger.debug(
                    "Successfully updated Langfuse trace",
                    extra={
                        "component": "supervisor",
                        "trace_updates": list(trace_updates.keys()),
                        "event": "trace_update_success"
                    }
                )
            else:
                app.logger.debug(
                    "No trace updates to apply",
                    extra={
                        "component": "supervisor",
                        "event": "trace_no_updates"
                    }
                )

        except Exception as update_err:
            app.logger.warning(
                "Failed to update Langfuse trace",
                extra={
                    "component": "supervisor",
                    "error": str(update_err),
                    "error_type": type(update_err).__name__,
                    "event": "trace_update_failed"
                },
                exc_info=True
            )

        # Add helper attributes to span for child operations
        span.trace_id = trace_id_lower
        span.langfuse_client = langfuse_client

        # Use propagate_attributes to propagate user_id to all child observations
        # This ensures all nested observations (metadata, queryexec, viz agents) have user_id
        # Reference: https://langfuse.com/docs/observability/features/users
        if user_id and propagate_attributes:
            with propagate_attributes(user_id=str(user_id)):
                yield span
        else:
            yield span
        app.logger.info(
            "Langfuse span yielded",
            extra={
                "component": "supervisor",
                "span_name": name,
                "event": "langfuse_span_yielded"
            }
        )

    except Exception as e:
        app.logger.error(
            "Failed to create Langfuse span",
            extra={
                "component": "supervisor",
                "span_name": name,
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "langfuse_span_creation_failed"
            },
            exc_info=True
        )
        yield None
    finally:
        # Exit the context manager (which handles ending the span) and flush
        # The context manager's __exit__ will properly close the span
        if observation_cm:
            try:
                observation_cm.__exit__(None, None, None)
                app.logger.info(
                    "Langfuse span ended",
                    extra={
                        "component": "supervisor",
                        "span_name": name,
                        "event": "langfuse_span_ended"
                    }
                )
                # Industry standard: Use timeout for flush to prevent blocking
                flush_success = _flush_langfuse_with_timeout(timeout=2.0)
                if flush_success:
                    app.logger.info(
                        "Langfuse flushed",
                        extra={
                            "component": "supervisor",
                            "span_name": name,
                            "event": "langfuse_flushed"
                        }
                    )
            except Exception as e:
                app.logger.error(
                    "Failed to exit/flush Langfuse span",
                    extra={
                        "component": "supervisor",
                        "span_name": name,
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "event": "langfuse_span_exit_failed"
                    },
                    exc_info=True
                )


def _update_trace_output(obs: Any, result: Dict[str, Any], request_id: str, is_error: bool = False) -> None:
    """
    Update Langfuse trace with the final output payload.
    
    Industry standard: Includes error status codes and retry logic.

    Uses the actual result dictionary that gets yielded to the client,
    ensuring the trace output matches exactly what was returned.

    Reference: https://langfuse.com/faq/all/empty-trace-input-and-output

    Args:
        obs: Langfuse observation/span object (can be None)
        result: Final result dictionary to set as trace output
        request_id: Request ID for logging
        is_error: Whether this is an error result (sets level="ERROR")
    """
    if not obs:
        return

    # Industry standard: Retry logic for trace updates (network resilience)
    max_retries = 3
    retry_delay = 0.1
    
    for attempt in range(max_retries):
        try:
            # Build update dict with error status if needed
            update_kwargs = {"output": result}
            
            if is_error:
                error_msg = result.get("error", "Unknown error")
                update_kwargs["level"] = "ERROR"
                update_kwargs["status_message"] = str(error_msg)[:500]  # Langfuse limit
            
            # Use the actual result payload as trace output
            obs.update_trace(**update_kwargs)
            logger.debug(
                "Langfuse trace updated with output",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "is_error": is_error,
                    "attempt": attempt + 1,
                    "event": "trace_output_updated"
                }
            )
            return  # Success
            
        except Exception as output_err:
            if attempt < max_retries - 1:
                # Retry with exponential backoff
                import time
                time.sleep(retry_delay * (2 ** attempt))
                continue
            else:
                # Final attempt failed
                logger.warning(
                    "Failed to update trace output after retries",
                    extra={
                        "component": "supervisor",
                        "request_id": request_id,
                        "error": str(output_err),
                        "error_type": type(output_err).__name__,
                        "attempts": max_retries,
                        "event": "trace_output_update_failed"
                    }
                )


@app.entrypoint
async def handler(payload: Dict[str, Any], context):
    """
    Main request handler for AgentCore Runtime.

    This is the entry point for all HTTP POST requests to the Supervisor Agent.
    The handler implements deterministic routing based on request parameters:
    - question_id present → FAQ path (pre-configured queries)
    - question present → Non-FAQ path (natural language queries with full flow)

    REQUEST FORMATS SUPPORTED:
    --------------------------
    The handler supports multiple payload formats for compatibility:
    1. Direct format: {"question_id": "...", "question": "...", "headers": {"X-Amzn-Trace-Id": "...", "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": "..."}}
    2. AWS SDK wrapper: {"input": {"question_id": "...", "question": "...", "headers": {...}}}
    3. String JSON: '{"question_id": "...", "question": "...", "headers": {...}}'

    Note: trace_id and session_id are extracted from headers, not from payload fields.

    TRACE_ID and SESSION_ID EXTRACTION:
    -----------------------------------
    The handler extracts trace_id and session_id from AWS Bedrock AgentCore headers:
    - X-Amzn-Trace-Id: Trace identifier (auto-generated if header not found)
    - X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: Session identifier (optional, None if header not found)

    ROUTING LOGIC:
    --------------
    FAQ Path (question_id provided):
    - Calls fetch_faq_data tool to retrieve SQL from DynamoDB and execute on Redshift
    - Calls visualization_agent_tool with query results
    - Returns: {query, data, visualization}

    Non-FAQ Path (question provided):
    - Invokes Supervisor Agent LLM with the natural language question
    - Supervisor Agent LLM orchestrates specialized agents as tools:
      * Calls metadata_agent_tool to generate grounding payload
      * Calls query_exec_agent_tool with grounding payload
      * Calls visualization_agent_tool with query results
    - Returns: {query, data, visualization}

    LANGFUSE TRACING:
    -----------------
    The handler supports distributed tracing via Langfuse by accepting:
    - trace_id: Trace identifier from AWS X-Amzn-Trace-Id header (auto-generated if header not found)
    - parent_obs_id: Parent observation ID to link this execution in trace hierarchy
    - session_id: Session identifier from X-Amzn-Bedrock-AgentCore-Runtime-Session-Id header (optional, enables session view in Langfuse)

    ERROR HANDLING:
    --------------
    All errors are caught and returned as structured error responses with request_id
    for traceability. Errors are logged to CloudWatch with full context.

    Args:
        payload: Request payload dictionary or string containing:
            - question_id (optional): FAQ question identifier
            - question (optional): Natural language question
            - headers (optional): Dictionary with X-Amzn-Trace-Id and X-Amzn-Bedrock-AgentCore-Runtime-Session-Id
            - parent_obs_id (optional): Langfuse parent observation ID (legacy support)

    Yields:
        Dict[str, Any]: Response dictionary with structure:
            - Success: {query: str, data: List[Dict], visualization: Dict}
            - Error: {query: None, data: [], error: str, ...}

        BedrockAgentCoreApp automatically handles JSON encoding of yielded dictionaries.
    """
    request_start = time.time()
    # Generate unique request ID for traceability across all log entries
    request_id = f"req-{int(request_start * 1000)}"

    # Initialize trace_id to None (will be set in try block)
    trace_id = None

    # Declare stream at handler scope for proper cleanup in finally block
    stream = None

    try:
        _log_with_context("info", "Request received", request_id=request_id, event="request_start")

        # Handle string payload (JSON string format)
        if isinstance(payload, str):
            _log_with_context("debug", "Parsing string payload", request_id=request_id, event="payload_parse")
            payload = json.loads(payload)

        # Handle AWS SDK format: {"input": {...}} or direct format: {...}
        # AWS SDK may wrap the actual payload in an "input" field
        if isinstance(payload, dict) and "input" in payload:
            _log_with_context("debug", "Extracting payload from SDK wrapper", request_id=request_id, event="payload_extract")
            payload = payload["input"]

        # Extract request parameters for routing decision
        # question_id indicates FAQ path, question indicates non-FAQ path
        question_id = payload.get('question_id')
        question = payload.get('question')

        # STRICT OPTION-B:
        # Read request headers ONLY from AgentCore context (no payload["headers"] fallback).
        headers = getattr(context, "request_headers", None)
        if not isinstance(headers, dict):
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Unauthorized: AgentCore context.request_headers not available",
            }
            return

        # Do NOT trust user_id/activeRole from payload.
        user_id = None
        active_role = None

        # Extract trace_id and session_id from AgentCore headers.
        # Priority: Standard Bedrock AgentCore headers first, then custom headers for backward compatibility.
        # Standard headers are used for proper session management across invocations.

        # Trace ID: Check standard header first, then custom header, then auto-generate
        trace_id = (
            headers.get("X-Amzn-Trace-Id")  # Standard Bedrock AgentCore header
            or headers.get("x-amzn-trace-id")
            # Custom header (backward compatibility)
            or headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-trace-id")
        )
        if not trace_id:
            import uuid
            trace_id = uuid.uuid4().hex  # 32-char hex, no dashes
            _log_with_context(
                "warning",
                "Trace header missing; auto-generated trace_id for Langfuse correlation",
                request_id=request_id,
                trace_id=trace_id,
                event="trace_id_generated"
            )
        else:
            _log_with_context(
                "info",
                "Found trace_id from header",
                request_id=request_id,
                trace_id=trace_id[:30] if trace_id else None,
                event="trace_id_found"
            )

        # Session ID: Check standard Bedrock AgentCore header first (for session consistency), then custom header
        # Standard header: X-Amzn-Bedrock-AgentCore-Runtime-Session-Id (used by Bedrock AgentCore for session management)
        session_id = (
            # Standard Bedrock AgentCore header
            headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Session-Id")
            or headers.get("x-amzn-bedrock-agentcore-runtime-session-id")
            # Custom header (backward compatibility)
            or headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-session-id")
        )
        if session_id:
            _log_with_context(
                "info",
                "Found session_id from header",
                request_id=request_id,
                session_id=session_id,
                session_id_length=len(session_id),
                event="session_id_found"
            )
        else:
            _log_with_context(
                "warning",
                "Session header not found, session_id will be None (each invocation will be a new session)",
                request_id=request_id,
                event="session_id_missing"
            )

        parent_obs_id = payload.get('parent_obs_id')

        # ============================================================
        # AuthN/AuthZ (JWT validation + RBAC)
        # - Source of truth: JWT (oid for validation, email for tracking) and groups
        # - Frontend sends oid in Custom-Userid header (validated against JWT oid)
        # - Internally use email (upn) for user tracking (Langfuse, logging, etc.)
        # ============================================================
        auth_header = (
            headers.get("Authorization")
            or headers.get("authorization")
            or ""
        )
        try:
            token_oid, token_email, token_groups = _validate_jwt_and_extract_identity(
                auth_header)
        except Exception as auth_err:
            error_msg = f"Unauthorized: {str(auth_err)}"
            logger.error(
                "JWT validation failed",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "error": str(auth_err),
                    "error_type": type(auth_err).__name__,
                    "event": "auth_failed"
                },
                exc_info=True
            )
            # Industry standard: Create error trace even for early failures
            if langfuse_client and trace_id:
                try:
                    error_trace_id = trace_id.lower() if trace_id else None
                    if error_trace_id:
                        error_cm = langfuse_client.start_as_current_observation(
                            as_type="span",
                            name="Supervisor Agent - Auth Failed",
                            trace_context={"trace_id": error_trace_id},
                            session_id=session_id,
                            level="ERROR",
                            status_message=error_msg[:500],
                            input={"request_id": request_id, "error_type": "auth_failed"},
                            output={"error": error_msg},
                            metadata={"error_type": type(auth_err).__name__, "agent": "supervisor"}
                        )
                        error_obs = error_cm.__enter__()
                        error_cm.__exit__(None, None, None)
                except Exception:
                    pass  # Don't fail on trace creation error  # Don't fail on trace creation error
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": error_msg,
            }
            return

        custom_userid = (
            headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-userid")
        )
        if not custom_userid:
            error_msg = "Bad Request: X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid header is required"
            # Industry standard: Create error trace for early failures
            if langfuse_client and trace_id:
                try:
                    error_trace_id = trace_id.lower() if trace_id else None
                    if error_trace_id:
                        error_cm = langfuse_client.start_as_current_observation(
                            as_type="span",
                            name="Supervisor Agent - Validation Failed",
                            trace_context={"trace_id": error_trace_id},
                            session_id=session_id,
                            level="ERROR",
                            status_message=error_msg[:500],
                            input={"request_id": request_id, "error_type": "missing_userid_header"},
                            output={"error": error_msg},
                            metadata={"agent": "supervisor"}
                        )
                        error_obs = error_cm.__enter__()
                        error_cm.__exit__(None, None, None)
                except Exception:
                    pass  # Don't fail on trace creation error
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": error_msg,
            }
            return

        # Validate header against oid (security check - frontend sends oid in header)
        if str(custom_userid) != token_oid:
            error_msg = "Unauthorized: Custom-Userid does not match JWT user"
            # Industry standard: Create error trace for early failures
            if langfuse_client and trace_id:
                try:
                    error_trace_id = trace_id.lower() if trace_id else None
                    if error_trace_id:
                        error_cm = langfuse_client.start_as_current_observation(
                            as_type="span",
                            name="Supervisor Agent - Auth Failed",
                            trace_context={"trace_id": error_trace_id},
                            session_id=session_id,
                            level="ERROR",
                            status_message=error_msg[:500],
                            input={"request_id": request_id, "error_type": "userid_mismatch"},
                            output={"error": error_msg},
                            metadata={"agent": "supervisor"}
                        )
                        error_obs = error_cm.__enter__()
                        error_cm.__exit__(None, None, None)
                except Exception:
                    pass  # Don't fail on trace creation error
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": error_msg,
            }
            return

        # Role is taken from the custom header (required).
        custom_role = (
            headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-role")
        )
        if not custom_role:
            error_msg = "Bad Request: X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role header is required"
            # Industry standard: Create error trace for early failures
            if langfuse_client and trace_id:
                try:
                    error_trace_id = trace_id.lower() if trace_id else None
                    if error_trace_id:
                        error_cm = langfuse_client.start_as_current_observation(
                            as_type="span",
                            name="Supervisor Agent - Validation Failed",
                            trace_context={"trace_id": error_trace_id},
                            session_id=session_id,
                            level="ERROR",
                            status_message=error_msg[:500],
                            input={"request_id": request_id, "error_type": "missing_role_header"},
                            output={"error": error_msg},
                            metadata={"agent": "supervisor"}
                        )
                        error_obs = error_cm.__enter__()
                        error_cm.__exit__(None, None, None)
                except Exception:
                    pass  # Don't fail on trace creation error
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": error_msg,
            }
            return
        active_role = str(custom_role)

        # Source of truth from JWT
        # Use email for internal user tracking (Langfuse, logging, etc.) - frontend still sends oid for validation
        user_id = token_email
        user_groups = token_groups

        has_access, reason = _validate_role_access(user_groups, active_role)
        if not has_access:
            error_msg = f"Access Denied: {reason}"
            # Industry standard: Create error trace for early failures
            if langfuse_client and trace_id:
                try:
                    error_trace_id = trace_id.lower() if trace_id else None
                    if error_trace_id:
                        error_cm = langfuse_client.start_as_current_observation(
                            as_type="span",
                            name="Supervisor Agent - Access Denied",
                            trace_context={"trace_id": error_trace_id},
                            session_id=session_id,
                            user_id=user_id,
                            level="ERROR",
                            status_message=error_msg[:500],
                            input={"request_id": request_id, "error_type": "access_denied", "reason": reason},
                            output={"error": error_msg},
                            metadata={"agent": "supervisor"}
                        )
                        error_obs = error_cm.__enter__()
                        error_cm.__exit__(None, None, None)
                except Exception:
                    pass  # Don't fail on trace creation error
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": error_msg,
            }
            return

        logger.info(
            f"Request parsed: id={request_id}, question_id={question_id}, has_question={bool(question)}, trace_id={trace_id}, session_id={session_id}")

        # Prepare trace-level input (shows in Langfuse UI Input panel)
        trace_input = {
            "question_id": question_id,
            # Truncate for display
            "question": question[:200] if question else None,
            "request_id": request_id,
            "has_question": bool(question),
            "has_question_id": bool(question_id)
        }

        # Stage 1: Router - Routing decision
        routing_decision = None
        if question_id:
            routing_decision = "FAQ path"
        elif question:
            # Check if the question is a general greeting
            if _is_general_greeting(question):
                routing_decision = "Greeting response"
            else:
                routing_decision = "Non-FAQ path"
        else:
            routing_decision = "error"

        yield _emit_pipeline_progress("router", "completed", message=f"Request routed to {routing_decision}")

        # Note: Template thinking events removed - organic thinking is now captured from model's actual text output
        # in the streaming handler. This provides real AI reasoning instead of hardcoded templates.

        # Stage 2: Guardrails - Request validation
        # Note: Guardrails validation is skipped, but we still validate basic request parameters for error handling
        if not question_id and not question:
            # Validation failed - missing required parameters
            # Commented out: Guardrails error emission since guardrails are skipped
            # yield _emit_pipeline_progress("guardrails", "error", error="Either question_id or question must be provided")
            result = {
                "query": None,
                "data": [],
                "error": "Either question_id or question must be provided"
            }
            total_duration = time.time() - request_start
            logger.error(
                "Request validation failed",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "reason": "missing_parameters",
                    "event": "validation_failed"
                }
            )
            logger.info(
                "Request completed",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "path": "error",
                    "duration_seconds": total_duration,
                    "event": "request_complete"
                }
            )
            yield result
            return

        # All requests (including greetings) now go through Supervisor Agent
        # Removed greeting path - Supervisor Agent handles all Non-FAQ requests
        yield _emit_pipeline_progress("guardrails", "completed", request_id=request_id, session_id=session_id, message="Guardrails validation completed")
        # Route based on input parameters
        # FAQ path takes precedence if question_id is provided
        if question_id:
            # FAQ Path - Pre-configured query execution flow
            # This path handles pre-validated SQL queries stored in DynamoDB
            # Flow: Supervisor → FAQ Lambda → DynamoDB (SQL template) → Redshift → Viz Agent → Response
            logger.info(
                f"Routing decision: FAQ path selected for question_id={question_id}, id={request_id}")

            # Wrap execution in Langfuse observation context for distributed tracing
            # This creates "Request" root span and "Supervisor Agent" child span automatically
            logger.info(
                f"🔍 [DEBUG] Creating Langfuse context - trace_id: {trace_id[:30] if trace_id else None}..., session_id: {session_id[:30] if session_id else None}..., user_id: {user_id[:30] if user_id else None}...")
            with _langfuse_observation_context(trace_id, parent_obs_id, "Supervisor Agent", session_id=session_id, trace_input=trace_input, user_id=user_id) as obs:

                # Step 0: Parse request - capture input parsing with timing
                parse_start = time.time()
                _record_reasoning_step(
                    obs,
                    "parse_request",
                    span_type="event",
                    inputs={"question_id": question_id,
                            "request_id": request_id},
                    outputs={
                        "path": "faq",
                        "validated": True,
                        "duration_seconds": time.time() - parse_start
                    }
                )

                # Step 1: Agent thinking - routing decision with timing
                routing_start = time.time()
                _record_reasoning_step(
                    obs,
                    "agent_thinking",
                    span_type="chain",
                    reason="Analyzing request and determining execution path",
                    inputs={"question_id": question_id},
                    outputs={
                        "routing_decision": "FAQ path",
                        "reason": "question_id provided",
                        "duration_seconds": time.time() - routing_start
                    }
                )

                # Step 2: Execute FAQ path
                with _child_span(obs, "execute_faq_path", span_type="chain") as faq_path_span:

                    # Stage 3: Metadata - Skipped for FAQ path (using pre-configured SQL)
                    yield _emit_pipeline_progress("metadata", "skipped", message="Metadata discovery skipped - using pre-configured SQL query")

                    # Stage 4: SQL - Start retrieving pre-configured SQL query
                    yield _emit_pipeline_progress("sql", "in_progress", message="Retrieving pre-configured SQL query from FAQ")

                    # Step 2a: Fetch FAQ data by invoking FAQ Lambda
                    # The Lambda retrieves SQL template from DynamoDB and executes on Redshift
                    faq_start = time.time()
                    logger.info(
                        "[PERF] FAQ path - Invoking FAQ Lambda for question_id=%s, id=%s", question_id, request_id)

                    with _child_span(faq_path_span, "fetch_faq_data", span_type="tool", input={"question_id": question_id}) as faq_tool_span:
                        # Check if it's a saved query (requires user_id and activeRole)
                        if question_id and question_id.startswith("saved_"):
                            if not user_id or not active_role:
                                faq_result = {
                                    "error": "Saved queries require activeRole"
                                }
                            else:
                                faq_result = fetch_faq_data(
                                    question_id=question_id,
                                    user_id=token_oid,
                                    business_unit=active_role
                                )
                        else:
                            # Regular FAQ query
                            faq_result = fetch_faq_data(question_id)
                        faq_time = time.time() - faq_start

                        if faq_tool_span:
                            faq_tool_span.update(
                                output={
                                    "sql_query_length": len(faq_result.get("sql_query", "")),
                                    "result_count": len(faq_result.get("results", [])),
                                    "has_error": "error" in faq_result,
                                    "duration_seconds": faq_time
                                }
                            )

                # Check for errors in FAQ Lambda response
                if "error" in faq_result:
                    # SQL stage error (failed to retrieve SQL)
                    yield _emit_pipeline_progress("sql", "error", error=faq_result["error"])
                    total_time = time.time() - request_start
                    logger.error(
                        "[PERF] FAQ processing failed - id=%s, faq_lambda_time=%.3fs, total_time=%.3fs, error=%s",
                        request_id, faq_time, total_time, faq_result['error']
                    )
                    result = {
                        "event_type": "final_response",
                        "query": None,
                        "data": [],
                        "error": faq_result["error"]
                    }
                    # Industry standard: Update trace output with error status
                    _update_trace_output(obs, result, request_id, is_error=True)
                    yield result
                else:
                    # Extract SQL query and results from FAQ Lambda response
                    sql_query = faq_result.get("sql_query", "")
                    results = faq_result.get("results", [])
                    row_count = len(results)
                    query_length = len(sql_query)
                    columns = list(results[0].keys()) if results else []
                    logger.info(
                        "[PERF] FAQ Lambda complete - id=%s, rows=%d, query_length=%d, faq_lambda_time=%.3fs",
                        request_id, row_count, query_length, faq_time
                    )

                    # Stage 4: SQL - SQL query retrieved successfully (fast - DynamoDB fetch completed quickly)
                    yield _emit_pipeline_progress("sql", "completed", query=sql_query, message="Pre-configured SQL query retrieved from FAQ")

                    # Stage 5: Execution - Execution happened during Lambda (slower - Redshift query execution)
                    yield _emit_pipeline_progress("execution", "in_progress", message="Executing query on Redshift")

                    # Execution already completed in Lambda, so we acknowledge completion
                    yield _emit_pipeline_progress("execution", "completed", rows=row_count, data=results, message=f"Query executed successfully, returned {row_count} rows")

                    # =========================================================================
                    # FAQ PATH ROUTING THROUGH SUPERVISOR (for conversation context preservation)
                    # =========================================================================
                    # Instead of calling visualization_agent_tool directly, we route through the
                    # Supervisor Agent so that FAQ questions are stored in conversation history.
                    # This enables follow-up questions to have context from the FAQ query.

                    # Store FAQ data for visualization_agent_tool to access
                    # The Supervisor will call viz_tool, which will use this stored data
                    _current_request_faq_data[request_id] = {
                        'sql_query': sql_query,
                        'results': results,
                        'columns': columns,
                        'question_id': question_id
                    }

                    # Build context message for Supervisor (INCLUDE actual results data)
                    faq_context_message = f"""This is a pre-executed FAQ query.

FAQ Question ID: {question_id}
SQL Query (already executed):
{sql_query}

Results Summary:
- Rows returned: {row_count}
- Columns: {', '.join(columns)}

Results Data (JSON - use this EXACT data):
{json.dumps(results, default=str)}
Instructions:
- DO NOT call metadata_agent_tool
- DO NOT call query_exec_agent_tool
- ONLY call visualization_agent_tool with:
  sql_query="{sql_query}"
 results={json.dumps(results, default=str)}
- Return the standard JSON response format with query, data, visualization, and insights
"""

                    logger.info(
                        "FAQ path - Routing through Supervisor for context preservation",
                        extra={
                            "component": "supervisor",
                            "request_id": request_id,
                            "question_id": question_id,
                            "row_count": row_count,
                            "event": "faq_supervisor_routing"
                        }
                    )

                    # Step 2b: Route through Supervisor Agent for visualization and context preservation
                    # This ensures FAQ questions are stored in conversation history for follow-ups
                    # Uses the SAME streaming logic as non-FAQ path for consistent response format
                    if results and visualization_agent_tool:
                        # Stage 6: Results - Start Supervisor processing
                        yield _emit_pipeline_progress("results", "in_progress", message="Processing through Supervisor for visualization")
                        try:
                            supervisor_start = time.time()
                            logger.info(
                                "[PERF] FAQ path - Routing through Supervisor - id=%s, rows=%d", request_id, row_count)

                            with _child_span(faq_path_span, "Supervisor Agent LLM (FAQ)", span_type="llm") as supervisor_faq_span:
                                if supervisor_faq_span:
                                    supervisor_faq_span.update(
                                        input={
                                            "question_id": question_id,
                                            "sql_query_length": len(sql_query),
                                            "result_count": row_count,
                                            "source": "faq_path_supervisor_routing"
                                        }
                                    )

                                # Create per-request supervisor agent with session-based conversation history
                                supervisor_agent, used_session_id = _create_supervisor_agent(session_id=session_id)
                                logger.info(
                                    "FAQ path - Created supervisor agent for context preservation",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "session_id": used_session_id[:20] if used_session_id else None,
                                        "event": "faq_supervisor_created"
                                    }
                                )

                                # Invoke Supervisor Agent with FAQ context
                                # Supervisor will call visualization_agent_tool as instructed
                                stream = supervisor_agent.stream_async(faq_context_message)

                                # Process streaming events from Supervisor (SAME logic as non-FAQ path)
                                accumulated_text = ""
                                final_message = None
                                supervisor_message_raw_content = None
                                supervisor_message_parsed_data = None
                                text_received_from_deltas = False
                                supervisor_duration = 0

                                async for event in stream:
                                    # Handle TextStreamEvent - extract text from delta (same as non-FAQ path)
                                    if isinstance(event, TextStreamEvent):
                                        delta_text = event.delta.get("text", "") if isinstance(event.delta, dict) else ""
                                        if delta_text:
                                            accumulated_text += delta_text
                                            text_received_from_deltas = True

                                            # Yield streaming event to client (same as non-FAQ path)
                                            yield {
                                                "event_type": "supervisor_text_delta",
                                                "source": "supervisor_agent",
                                                "timestamp": int(time.time() * 1000),
                                                "data": {
                                                    "delta": delta_text,
                                                    "content_block_index": 0,
                                                    "accumulated_length": len(accumulated_text)
                                                },
                                                "metadata": {
                                                    "request_id": request_id,
                                                    "session_id": session_id or request_id
                                                }
                                            }

                                    # Handle AgentResult - extract final_message (authoritative source, same as non-FAQ path)
                                    elif hasattr(event, 'stop_reason') and hasattr(event, 'message') and hasattr(event, 'metrics'):
                                        supervisor_duration = time.time() - supervisor_start
                                        final_message = getattr(event, 'message', None)
                                        stop_reason = getattr(event, 'stop_reason', None)

                                        # Extract text from final_message.content (same as non-FAQ path)
                                        if final_message:
                                            final_message_text = ""
                                            if isinstance(final_message, dict):
                                                content = final_message.get("content", [])
                                            elif hasattr(final_message, 'content'):
                                                content = getattr(final_message, 'content', [])
                                            else:
                                                content = []

                                            for content_block in content:
                                                if isinstance(content_block, dict) and "text" in content_block:
                                                    text_content = content_block["text"]
                                                    if text_content:
                                                        final_message_text += text_content

                                            # Use final_message content if longer/more complete (same as non-FAQ path)
                                            if len(final_message_text) > len(accumulated_text):
                                                logger.info(
                                                    "FAQ path - Using final_message content (length=%d) over accumulated deltas (length=%d)",
                                                    len(final_message_text), len(accumulated_text),
                                                    extra={"component": "supervisor", "request_id": request_id}
                                                )
                                                accumulated_text = final_message_text
                                                supervisor_message_raw_content = final_message_text

                                        logger.info(
                                            "FAQ path - Supervisor stream completed",
                                            extra={
                                                "component": "supervisor",
                                                "request_id": request_id,
                                                "duration_seconds": supervisor_duration,
                                                "accumulated_text_length": len(accumulated_text),
                                                "stop_reason": stop_reason,
                                                "event": "faq_supervisor_complete"
                                            }
                                        )

                                        if stop_reason == "end_turn":
                                            break

                                    # Handle dict events with message (same as non-FAQ path)
                                    elif isinstance(event, dict) and "message" in event:
                                        message_data = event.get("message", {})
                                        if isinstance(message_data, dict) and "content" in message_data:
                                            text_content = ""
                                            for content_block in message_data.get("content", []):
                                                if isinstance(content_block, dict) and "text" in content_block:
                                                    text_content += content_block.get("text", "")
                                            if text_content:
                                                supervisor_message_raw_content = text_content
                                                # Try to parse as JSON
                                                try:
                                                    json_text = text_content.strip()
                                                    if json_text.startswith('```json'):
                                                        json_text = json_text.replace('```json', '').replace('```', '').strip()
                                                    elif json_text.startswith('```'):
                                                        json_text = json_text.replace('```', '').strip()
                                                    supervisor_message_parsed_data = json.loads(json_text)
                                                except json.JSONDecodeError:
                                                    supervisor_message_parsed_data = _extract_json_from_text(text_content)

                                # Save messages to session for context preservation
                                if hasattr(supervisor_agent, 'messages'):
                                    _save_session_messages(used_session_id, supervisor_agent.messages)

                                # Clean up FAQ data from storage
                                if request_id in _current_request_faq_data:
                                    del _current_request_faq_data[request_id]

                                # Parse response from multiple sources (same priority as non-FAQ path)
                                # 1. supervisor_message_parsed_data (from message events)
                                # 2. accumulated_text (from streaming)
                                # 3. supervisor_message_raw_content (from final_message)
                                supervisor_result = None

                                if supervisor_message_parsed_data and isinstance(supervisor_message_parsed_data, dict):
                                    supervisor_result = supervisor_message_parsed_data
                                    logger.info(
                                        "FAQ path - Using supervisor_message_parsed_data",
                                        extra={
                                            "component": "supervisor",
                                            "request_id": request_id,
                                            "keys": list(supervisor_message_parsed_data.keys()),
                                            "event": "faq_using_parsed_data"
                                        }
                                    )
                                elif accumulated_text.strip():
                                    try:
                                        json_text = accumulated_text.strip()
                                        if json_text.startswith('```json'):
                                            json_text = json_text.replace('```json', '').replace('```', '').strip()
                                        elif json_text.startswith('```'):
                                            json_text = json_text.replace('```', '').strip()
                                        supervisor_result = json.loads(json_text)
                                    except json.JSONDecodeError:
                                        supervisor_result = _extract_json_from_text(accumulated_text)
                                        if supervisor_result:
                                            logger.info(
                                                "FAQ path - Extracted JSON using bracket-matching",
                                                extra={"component": "supervisor", "request_id": request_id}
                                            )

                                if supervisor_faq_span:
                                    supervisor_faq_span.update(
                                        output={
                                            "response_length": len(accumulated_text) if accumulated_text else 0,
                                            "has_visualization": "visualization" in str(supervisor_result) if supervisor_result else False,
                                            "duration_seconds": supervisor_duration
                                        }
                                    )

                            # Build final response in SAME format as non-FAQ path
                            total_duration = time.time() - request_start

                            if supervisor_result and isinstance(supervisor_result, dict):
                                # Extract visualization and insights from Supervisor response
                                final_visualization = supervisor_result.get("visualization", {}) or {}
                                final_insights = supervisor_result.get("insights", {}) or {}
                                final_message_text = supervisor_result.get("message", "not_required")

                                # Enrich visualization metadata with row counts
                                if isinstance(final_visualization, dict):
                                    viz_metadata = final_visualization.setdefault("metadata", {})
                                    viz_metadata.setdefault("total_rows", row_count)
                                    viz_metadata.setdefault("visualization_rows", len(results))

                                # Stage 6: Results - Completed successfully
                                yield _emit_pipeline_progress("results", "completed", message="Visualization generated successfully via Supervisor")

                                # Build final response (SAME format as non-FAQ path)
                                result = {
                                    "event_type": "final_response",
                                    "source": "orchestrator",
                                    "timestamp": int(time.time() * 1000),
                                    "data": {
                                        "query": sql_query,  # Use pre-fetched FAQ query
                                        "data": results,  # Use pre-fetched FAQ results
                                        "data_total_rows": row_count,
                                        "data_truncated": False,
                                        "visualization": final_visualization,
                                        "message": final_message_text,
                                        "insights": final_insights
                                    },
                                    "metadata": {
                                        "request_id": request_id,
                                        "session_id": session_id or request_id,
                                        "total_duration_ms": int(total_duration * 1000),
                                        "status": "success"
                                    }
                                }

                                logger.info(
                                    "FAQ path complete - response built successfully",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "supervisor_time_seconds": supervisor_duration,
                                        "total_time_seconds": total_duration,
                                        "has_visualization": bool(final_visualization),
                                        "has_insights": bool(final_insights),
                                        "event": "faq_path_complete"
                                    }
                                )

                                # Industry standard: Update trace output (success)
                                _update_trace_output(obs, result, request_id, is_error=False)
                                yield result
                            else:
                                # Supervisor didn't return valid JSON - log error but still return data
                                logger.error(
                                    "FAQ path - Failed to parse Supervisor response",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "accumulated_text_length": len(accumulated_text) if accumulated_text else 0,
                                        "accumulated_text_preview": accumulated_text[:500] if accumulated_text else None,
                                        "event": "faq_parse_failed"
                                    }
                                )

                                # Stage 6: Results - Completed with warning
                                yield _emit_pipeline_progress("results", "completed", message="Query completed (visualization parsing failed)")

                                # Return data without visualization (SAME format as non-FAQ path)
                                result = {
                                    "event_type": "final_response",
                                    "source": "orchestrator",
                                    "timestamp": int(time.time() * 1000),
                                    "data": {
                                        "query": sql_query,
                                        "data": results,
                                        "data_total_rows": row_count,
                                        "data_truncated": False,
                                        "visualization": {},
                                        "message": "not_required",
                                        "insights": {}
                                    },
                                    "metadata": {
                                        "request_id": request_id,
                                        "session_id": session_id or request_id,
                                        "total_duration_ms": int(total_duration * 1000),
                                        "status": "partial"
                                    }
                                }
                                _update_trace_output(obs, result, request_id, is_error=False)
                                yield result

                        except Exception as e:
                            error_msg = f"FAQ Supervisor processing failed: {str(e)}"
                            logger.error(
                                "FAQ path - Supervisor processing failed",
                                extra={
                                    "component": "supervisor",
                                    "request_id": request_id,
                                    "error": str(e),
                                    "error_type": type(e).__name__,
                                    "event": "faq_supervisor_failed"
                                },
                                exc_info=True
                            )

                            # Clean up FAQ data on error
                            if request_id in _current_request_faq_data:
                                del _current_request_faq_data[request_id]

                            # Industry standard: Update span with error status
                            if 'supervisor_faq_span' in locals() and supervisor_faq_span:
                                _update_span_with_error(
                                    supervisor_faq_span,
                                    error=e,
                                    error_message=error_msg,
                                    duration_seconds=time.time() - supervisor_start if 'supervisor_start' in locals() else 0
                                )

                            # Results stage error
                            yield _emit_pipeline_progress("results", "error", error=error_msg)

                            # Return error response (SAME format as non-FAQ path)
                            total_duration = time.time() - request_start
                            result = {
                                "event_type": "final_response",
                                "source": "orchestrator",
                                "timestamp": int(time.time() * 1000),
                                "data": {
                                    "query": sql_query,
                                    "data": results,
                                    "data_total_rows": row_count,
                                    "data_truncated": False,
                                    "visualization": {},
                                    "message": "not_required",
                                    "insights": {},
                                    "error": error_msg
                                },
                                "metadata": {
                                    "request_id": request_id,
                                    "session_id": session_id or request_id,
                                    "total_duration_ms": int(total_duration * 1000),
                                    "status": "error"
                                }
                            }
                            _update_trace_output(obs, result, request_id, is_error=True)
                            yield result

                    else:
                        # No data or visualization tool not available - return basic response
                        if not results:
                            logger.warning(
                                f"No results returned from FAQ query: id={request_id}")
                        if not visualization_agent_tool:
                            logger.warning(
                                f"Visualization tool not available: id={request_id}")

                        # Stage 6: Results - Skipped (no data or tool unavailable)
                        yield _emit_pipeline_progress("results", "completed", message="Visualization skipped - no data or tool unavailable")

                        total_duration = time.time() - request_start
                        result = {
                            "event_type": "final_response",
                            "source": "orchestrator",
                            "timestamp": int(time.time() * 1000),
                            "data": {
                                "query": sql_query,
                                "data": results,
                                "data_total_rows": row_count if 'row_count' in locals() else 0,
                                "data_truncated": False,
                                "visualization": {},
                                "message": "not_required",
                                "insights": {}
                            },
                            "metadata": {
                                "request_id": request_id,
                                "session_id": session_id or request_id,
                                "total_duration_ms": int(total_duration * 1000),
                                "status": "success"
                            }
                        }
                        _update_trace_output(obs, result, request_id, is_error=False)
                        yield result

                # Log FAQ path completion
                if 'result' in locals() and result:
                    response_size = len(json.dumps(result))
                    total_duration = time.time() - request_start
                    logger.info(
                        "[PERF] FAQ path complete (via Supervisor) - id=%s, total_time=%.3fs, faq_lambda_time=%.3fs, "
                        "supervisor_time=%.3fs, response_size=%d bytes",
                        request_id, total_duration, faq_time,
                        supervisor_duration if 'supervisor_duration' in locals() else 0, response_size
                    )

        elif question:
            # Non-FAQ Path - Natural language query with complete execution flow
            # This path implements the full agent orchestration: Metadata → QueryExec → Lambda → Viz
            # Flow: Supervisor → Metadata Agent → Grounding Payload → QueryExec Agent → Lambda → Redshift → Viz Agent → Response
            logger.info(
                f"Routing decision: Non-FAQ path selected, id={request_id}, question='{question}'")

            # Wrap execution in Langfuse observation context for distributed tracing
            with _langfuse_observation_context(trace_id, parent_obs_id, "Supervisor Agent", session_id=session_id, trace_input=trace_input, user_id=user_id) as obs:

                # Step 0: Parse request - capture input parsing with timing
                parse_start = time.time()
                _record_reasoning_step(
                    obs,
                    "parse_request",
                    span_type="event",
                    inputs={"question": question[:100],
                            "request_id": request_id},
                    outputs={
                        "path": "non-faq",
                        "validated": True,
                        "duration_seconds": time.time() - parse_start
                    }
                )

                # Step 1: Agent thinking - routing decision with timing
                routing_start = time.time()
                _record_reasoning_step(
                    obs,
                    "agent_thinking",
                    span_type="chain",
                    reason="Analyzing request and determining execution path",
                    inputs={"question": question[:100]},
                    outputs={
                        "routing_decision": "Non-FAQ path",
                        "reason": "natural language question provided",
                        "duration_seconds": time.time() - routing_start
                    }
                )

                try:
                    # Step 2: Execute Non-FAQ path via Supervisor Agent LLM
                    # The Supervisor Agent LLM will orchestrate the specialized agents (metadata, queryexec, viz)
                    with _child_span(obs, "execute_non_faq_path", span_type="chain") as nonfaq_path_span:

                        # Stage: Supervisor - Invoke Supervisor Agent LLM for orchestration
                        yield _emit_pipeline_progress("supervisor", "in_progress", message="Supervisor Agent orchestrating specialized agents")
                        # Note: Template thinking removed - organic thinking is captured from model's actual text output

                        supervisor_start = time.time()
                        logger.info(
                            "Non-FAQ path - Invoking Supervisor Agent LLM",
                            extra={
                                "component": "supervisor",
                                "request_id": request_id,
                                "session_id": session_id,
                                "question_length": len(question),
                                "event": "supervisor_llm_invoke",
                                "performance": True
                            }
                        )

                        # Build context message for Supervisor Agent
                        # Include role information for metadata agent tool
                        context_message = question
                        if active_role:
                            context_message += f"\n\nUser role: {active_role}"

                        # Wrap Supervisor Agent invocation with timing span
                        with _child_span(nonfaq_path_span, "Supervisor Agent LLM", span_type="llm",
                                         input={"question": question[:100], "role": active_role}) as supervisor_llm_span:
                            try:
                                # Create per-request supervisor agent with session-based conversation history
                                # - New agent per request = no lock contention
                                # - Same session_id = shared conversation manager = context preserved
                                # Returns tuple (agent, session_id) - session_id may have been passed through
                                supervisor_agent, used_session_id = _create_supervisor_agent(session_id=session_id)
                                logger.info(
                                    "Created per-request supervisor agent",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "session_id": used_session_id[:20] if used_session_id else None,
                                        "event": "agent_created",
                                        "performance": True
                                    }
                                )

                                # Invoke Supervisor Agent LLM with streaming - it will orchestrate tools (metadata, queryexec, viz)
                                # The Supervisor Agent will decide which tools to call and in what order
                                # Using stream_async for real-time streaming of responses
                                stream = supervisor_agent.stream_async(
                                    context_message)

                                # Initialize streaming state variables
                                accumulated_text = ""
                                tool_calls = []
                                final_message = None
                                usage_metrics = None
                                stream_metrics = None
                                first_byte_time = None
                                chunk_count = 0
                                agent_metrics_collected = {}
                                extracted_query = None
                                extracted_data = []
                                extracted_viz = {}
                                supervisor_message_parsed_data = None  # Store parsed JSON from supervisor_message
                                supervisor_message_raw_content = None  # Store raw supervisor_message content (1:1 passthrough)
                                stream_completed_successfully = False  # Track if stream completed with end_turn
                                # Track if we received text from deltas (to avoid double accumulation from final_message)
                                text_received_from_deltas = False

                                # Text batching buffer for reducing event count
                                text_batch_buffer = ""
                                last_batch_time = None
                                BATCH_CHAR_THRESHOLD = 100  # Send batch every 100 characters for real-time streaming
                                BATCH_TIME_THRESHOLD_MS = 200  # Send batch every 200ms for responsiveness
                                IMMEDIATE_SEND_THRESHOLD = 10  # Send small deltas immediately (< 10 chars)
                                previous_delta = ""  # Track previous delta to detect consecutive duplicates
                                
                                # Response size optimization constants
                                MAX_RESPONSE_DATA_ROWS = 1000  # Maximum rows in data array
                                MAX_VISUALIZATION_SIZE_KB = 500  # Maximum visualization object size (KB)
                                MAX_TOTAL_RESPONSE_SIZE_MB = 5  # Hard limit on total response size (MB)

                                # Process streaming events
                                tool_request_sequence = 0
                                try:
                                    async for event in stream:
                                        try:
                                            chunk_count += 1

                                            # Convert event to JSON-serializable format with industry-standard structure
                                            converted_event = _convert_event_to_json(
                                                event, request_id, session_id, len(accumulated_text))

                                            # Track time to first byte (for metrics/logging)
                                            if first_byte_time is None and isinstance(event, (TextStreamEvent, ModelStreamChunkEvent)):
                                                first_byte_time = time.time()
                                                time_to_first_byte = first_byte_time - supervisor_start
                                                logger.info(
                                                    "[PERF] Supervisor Agent time to first byte - id=%s, ttfbb=%.3fs",
                                                    request_id, time_to_first_byte
                                                )

                                            # Handle AgentResult objects - extract final message
                                            if hasattr(event, 'stop_reason') and hasattr(event, 'message') and hasattr(event, 'metrics'):
                                                # This is an AgentResult - extract final_message
                                                final_message = getattr(
                                                    event, 'message', None)
                                                usage_metrics = getattr(
                                                    event, 'metrics', None)
                                                stop_reason = getattr(
                                                    event, 'stop_reason', None)

                                                # Extract usage metrics
                                                if usage_metrics and hasattr(usage_metrics, 'accumulated_usage'):
                                                    accumulated_usage = getattr(
                                                        usage_metrics, 'accumulated_usage', {})
                                                    if hasattr(accumulated_usage, 'inputTokens'):
                                                        usage_metrics = {
                                                            "inputTokens": getattr(accumulated_usage, 'inputTokens', 0),
                                                            "outputTokens": getattr(accumulated_usage, 'outputTokens', 0),
                                                            "totalTokens": getattr(accumulated_usage, 'totalTokens', 0)
                                                        }

                                                logger.info(
                                                    "[PERF] Supervisor Agent streaming complete - id=%s, stop_reason=%s, chunks=%d",
                                                    request_id, stop_reason, chunk_count
                                                )

                                                # Extract text from final message - use as authoritative source
                                                # final_message.content contains the complete response, while accumulated_text
                                                # from streaming deltas may be incomplete due to batching/timing issues
                                                if final_message:
                                                    final_message_text = ""
                                                    if isinstance(final_message, dict):
                                                        content = final_message.get(
                                                            "content", [])
                                                    elif hasattr(final_message, 'content'):
                                                        content = getattr(
                                                            final_message, 'content', [])
                                                    else:
                                                        content = []

                                                    for content_block in content:
                                                        if isinstance(content_block, dict) and "text" in content_block:
                                                            text_content = content_block["text"]
                                                            if text_content:
                                                                final_message_text += text_content

                                                    # Use final_message content if it's longer/more complete than accumulated deltas
                                                    if len(final_message_text) > len(accumulated_text):
                                                        logger.info(
                                                            "[STREAM] Using final_message content (length=%d) over accumulated deltas (length=%d) - id=%s",
                                                            len(final_message_text), len(accumulated_text), request_id
                                                        )
                                                        accumulated_text = final_message_text

                                                # Don't yield AgentResult events - data is captured for final_response
                                                # This reduces response size by not sending intermediate agent results

                                                # Flush any remaining text batch before breaking
                                                if text_batch_buffer:
                                                    yield {
                                                        "event_type": "supervisor_text_delta",
                                                        "source": "supervisor_agent",
                                                        "timestamp": int(time.time() * 1000),
                                                        "data": {
                                                            "delta": text_batch_buffer,
                                                            "content_block_index": 0,
                                                            "accumulated_length": len(accumulated_text),
                                                            "batched": True,
                                                            "batch_size": len(text_batch_buffer)
                                                        },
                                                        "metadata": {
                                                            "request_id": request_id,
                                                            "session_id": session_id or request_id
                                                        }
                                                    }
                                                    text_batch_buffer = ""

                                                # Break if end_turn, continue if tool_use
                                                if stop_reason == "end_turn":
                                                    stream_completed_successfully = True  # Mark as successful completion
                                                    break
                                                elif stop_reason == "tool_use":
                                                    continue
                                                else:
                                                    break

                                            # Handle TextStreamEvent - accumulate text deltas with batching
                                            elif isinstance(event, TextStreamEvent):
                                                delta_text = event.delta.get("text", "") if isinstance(
                                                    event.delta, dict) else ""
                                                if delta_text:
                                                    # The Strands SDK sometimes sends duplicate deltas
                                                    # Deduplicate: Remove duplicate word sequences within the delta
                                                    # Example: "WelcomeWelcome! I'm your Quinstreet!" -> "Welcome! I'm your Quinstreet!"
                                                    words = delta_text.split()
                                                    if len(words) > 1:
                                                        # Look for duplicate consecutive words/phrases
                                                        deduplicated_words = []
                                                        i = 0
                                                        while i < len(words):
                                                            word = words[i]
                                                            deduplicated_words.append(
                                                                word)

                                                            # Check for immediate duplicate of word or phrase (2-4 words)
                                                            # This handles cases like "WelcomeWelcome!" or "I'm yourI'm your"
                                                            found_duplicate = False
                                                            for phrase_len in range(1, min(5, len(words) - i)):
                                                                current_phrase = ' '.join(
                                                                    words[i:i+phrase_len])
                                                                # Check if next phrase matches current phrase
                                                                if i + phrase_len * 2 <= len(words):
                                                                    next_phrase = ' '.join(
                                                                        words[i+phrase_len:i+phrase_len*2])
                                                                    if current_phrase == next_phrase and len(current_phrase) > 3:
                                                                        # Found duplicate phrase - skip it
                                                                        i += phrase_len  # Skip the duplicate
                                                                        found_duplicate = True
                                                                        break

                                                            if not found_duplicate:
                                                                i += 1

                                                        deduplicated_delta = ' '.join(
                                                            deduplicated_words)
                                                    else:
                                                        deduplicated_delta = delta_text

                                                    # Skip if this delta is identical to previous (SDK sends duplicates)
                                                    if deduplicated_delta != previous_delta:
                                                        accumulated_text += deduplicated_delta
                                                        previous_delta = deduplicated_delta
                                                        text_received_from_deltas = True

                                                        # Hybrid Approach: Send small deltas immediately for real-time streaming
                                                        delta_length = len(deduplicated_delta)

                                                        if delta_length < IMMEDIATE_SEND_THRESHOLD:
                                                            # Small delta - send immediately for real-time streaming
                                                            # Also emit as agent_thinking for frontend ThinkingIndicator
                                                            yield _emit_agent_thinking(
                                                                "supervisor",
                                                                deduplicated_delta,
                                                                stage="supervisor",
                                                                request_id=request_id,
                                                                session_id=session_id
                                                            )
                                                            yield {
                                                                "event_type": "supervisor_text_delta",
                                                                "source": "supervisor_agent",
                                                                "timestamp": int(time.time() * 1000),
                                                                "data": {
                                                                    "delta": deduplicated_delta,
                                                                    "content_block_index": 0,
                                                                    "accumulated_length": len(accumulated_text),
                                                                    "batched": False,
                                                                    "batch_size": delta_length
                                                                },
                                                                "metadata": {
                                                                    "request_id": request_id,
                                                                    "session_id": session_id or request_id
                                                                }
                                                            }
                                                            last_batch_time = time.time()
                                                        else:
                                                            # Larger delta - add to buffer for batching
                                                            text_batch_buffer += deduplicated_delta

                                                        logger.debug(
                                                            "[STREAM] Text delta received - id=%s, delta_length=%d, total_length=%d",
                                                            request_id, delta_length, len(accumulated_text)
                                                        )

                                                # Check if we should flush the batch
                                                current_time = time.time()
                                                should_flush = False

                                                # Flush if buffer exceeds character threshold
                                                if len(text_batch_buffer) >= BATCH_CHAR_THRESHOLD:
                                                    should_flush = True

                                                # Flush if time threshold exceeded
                                                elif last_batch_time is not None:
                                                    time_since_last_batch = (current_time - last_batch_time) * 1000
                                                    if time_since_last_batch >= BATCH_TIME_THRESHOLD_MS and text_batch_buffer:
                                                        should_flush = True

                                                # Initialize last_batch_time on first delta
                                                if last_batch_time is None:
                                                    last_batch_time = current_time

                                                # Flush batch if threshold reached - send ALL text (no JSON filtering)
                                                if should_flush and text_batch_buffer:
                                                    # Emit as agent_thinking for frontend ThinkingIndicator
                                                    yield _emit_agent_thinking(
                                                        "supervisor",
                                                        text_batch_buffer,
                                                        stage="supervisor",
                                                        request_id=request_id,
                                                        session_id=session_id
                                                    )
                                                    yield {
                                                        "event_type": "supervisor_text_delta",
                                                        "source": "supervisor_agent",
                                                        "timestamp": int(current_time * 1000),
                                                        "data": {
                                                            "delta": text_batch_buffer,
                                                            "content_block_index": 0,
                                                            "accumulated_length": len(accumulated_text),
                                                            "batched": True,
                                                            "batch_size": len(text_batch_buffer)
                                                        },
                                                        "metadata": {
                                                            "request_id": request_id,
                                                            "session_id": session_id or request_id
                                                        }
                                                    }
                                                    text_batch_buffer = ""
                                                    last_batch_time = current_time

                                            # Don't yield the individual converted event - we're batching instead

                                            # Handle ModelStreamChunkEvent - log for observability
                                            elif isinstance(event, ModelStreamChunkEvent):
                                                logger.debug(
                                                    "[STREAM] Raw chunk received - id=%s",
                                                    request_id
                                                )
                                                # Don't yield ModelStreamChunkEvent (filtered in converter)

                                            # Handle ToolUseStreamEvent - track tool invocations
                                            elif isinstance(event, ToolUseStreamEvent):
                                                current_tool_use = event.current_tool_use
                                                tool_name = current_tool_use.get("name", "") if isinstance(
                                                    current_tool_use, dict) else getattr(current_tool_use, 'name', '')
                                                tool_use_id = current_tool_use.get("toolUseId", "") if isinstance(
                                                    current_tool_use, dict) else getattr(current_tool_use, 'toolUseId', '')

                                                tool_request_sequence += 1
                                                logger.info(
                                                    "[STREAM] Tool use detected - id=%s, tool_name=%s, sequence=%d",
                                                    request_id, tool_name, tool_request_sequence
                                                )

                                                # Update converted event with request sequence
                                                if converted_event and isinstance(converted_event, dict):
                                                    if "data" in converted_event:
                                                        converted_event["data"]["request_sequence"] = tool_request_sequence

                                                # Don't yield supervisor tool request events - reduces response size
                                                # Tool execution progress is tracked via pipeline_progress events

                                                # Removed tool_execution_start event - not needed by frontend
                                                # Tool execution progress is already tracked via pipeline_progress events

                                            # Handle dict events that might contain final message or text deltas
                                            elif isinstance(event, dict):
                                                # Check if converted event is a text delta that needs batching
                                                if converted_event and converted_event.get("event_type") == "supervisor_text_delta":
                                                    delta_text = converted_event.get(
                                                        "data", {}).get("delta", "")
                                                    if delta_text:
                                                        # Only accumulate if we haven't already accumulated this delta from TextStreamEvent
                                                        # TextStreamEvent and converted event might represent the same delta
                                                        if not text_received_from_deltas:
                                                            accumulated_text += delta_text
                                                            text_batch_buffer += delta_text
                                                            text_received_from_deltas = True

                                                    # Check if we should flush the batch (same logic as TextStreamEvent)
                                                    current_time = time.time()
                                                    should_flush = False

                                                    if len(text_batch_buffer) >= BATCH_CHAR_THRESHOLD:
                                                        should_flush = True
                                                    elif last_batch_time is not None:
                                                        time_since_last_batch = (
                                                            current_time - last_batch_time) * 1000
                                                        if time_since_last_batch >= BATCH_TIME_THRESHOLD_MS and text_batch_buffer:
                                                            should_flush = True

                                                    if last_batch_time is None:
                                                        last_batch_time = current_time

                                                    if should_flush:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(current_time * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                        last_batch_time = current_time

                                                    # Don't yield the individual converted event - we're batching
                                                else:
                                                    # Check if this is a message event (for text extraction)
                                                    # Only extract if we haven't received text from deltas (avoid double accumulation)
                                                    if "message" in event and not text_received_from_deltas:
                                                        message_data = event["message"]
                                                        if isinstance(message_data, dict) and "content" in message_data:
                                                            # Extract text from message content
                                                            for content_block in message_data.get("content", []):
                                                                if isinstance(content_block, dict) and "text" in content_block:
                                                                    text_content = content_block["text"]
                                                                    if text_content:
                                                                        accumulated_text += text_content
                                                                        text_received_from_deltas = True

                                                    # Extract JSON from supervisor_message if present
                                                    # Check both converted_event and raw event for supervisor_message
                                                    should_extract = False
                                                    message_data = None

                                                    # DEBUG: Log all event types we're receiving
                                                    if converted_event:
                                                        logger.debug(
                                                            "[EVENT_DEBUG] Received converted event",
                                                            extra={
                                                                "component": "supervisor",
                                                                "request_id": request_id,
                                                                "event_type": converted_event.get("event_type"),
                                                                "has_data": "data" in converted_event,
                                                                "event": "event_received"
                                                            }
                                                        )

                                                    if converted_event and converted_event.get("event_type") == "supervisor_message":
                                                        logger.info(
                                                            "[EVENT_DEBUG] Found supervisor_message event!",
                                                            extra={
                                                                "component": "supervisor",
                                                                "request_id": request_id,
                                                                "event": "supervisor_message_found"
                                                            }
                                                        )
                                                        should_extract = True
                                                        message_data = converted_event.get("data", {})
                                                    elif isinstance(event, dict) and "message" in event:
                                                        # Also check raw event for message (before conversion)
                                                        should_extract = True
                                                        raw_message = event.get("message", {})
                                                        if isinstance(raw_message, dict):
                                                            message_data = raw_message
                                                    
                                                    if should_extract and message_data:
                                                        if isinstance(message_data, dict) and "content" in message_data:
                                                            content_blocks = message_data.get("content", [])
                                                            if content_blocks and len(content_blocks) > 0:
                                                                # With extended thinking, first block may be reasoningContent, not text
                                                                # Iterate through all blocks to concatenate ALL text content
                                                                text_content = ""
                                                                for content_block in content_blocks:
                                                                    if isinstance(content_block, dict) and "text" in content_block:
                                                                        text_content += content_block.get("text", "")
                                                                if text_content:
                                                                    # Store raw supervisor_message content for 1:1 passthrough to final_response
                                                                    supervisor_message_raw_content = text_content
                                                                    logger.info(
                                                                        "Captured raw supervisor_message content",
                                                                        extra={
                                                                            "component": "supervisor",
                                                                            "request_id": request_id,
                                                                            "text_length": len(text_content),
                                                                            "event": "supervisor_message_raw_captured"
                                                                        }
                                                                    )
                                                                    logger.info(
                                                                        "Attempting to extract JSON from supervisor_message",
                                                                        extra={
                                                                            "component": "supervisor",
                                                                            "request_id": request_id,
                                                                            "text_length": len(text_content),
                                                                            "text_preview": text_content[:200],
                                                                            "event": "supervisor_message_extraction_attempt"
                                                                        }
                                                                    )
                                                                    # Try to parse as JSON first
                                                                    try:
                                                                        # Remove markdown code blocks if present
                                                                        json_text = text_content.strip()
                                                                        if json_text.startswith('```json'):
                                                                            json_text = json_text.replace('```json', '').replace('```', '').strip()
                                                                        elif json_text.startswith('```'):
                                                                            json_text = json_text.replace('```', '').strip()
                                                                        
                                                                        # Try direct JSON parse
                                                                        supervisor_message_parsed_data = json.loads(json_text)
                                                                        logger.info(
                                                                            "Successfully extracted JSON from supervisor_message (direct parse)",
                                                                            extra={
                                                                                "component": "supervisor",
                                                                                "request_id": request_id,
                                                                                "has_query": "query" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                "has_data": "data" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                "has_visualization": "visualization" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                "data_rows": len(supervisor_message_parsed_data.get("data", [])) if isinstance(supervisor_message_parsed_data, dict) else 0,
                                                                                "event": "supervisor_message_extracted"
                                                                            }
                                                                        )
                                                                    except json.JSONDecodeError as e:
                                                                        # Fallback: Use bracket-matching extraction (handles nested JSON)
                                                                        logger.debug(
                                                                            "Direct JSON parse failed, trying bracket-matching extraction",
                                                                            extra={
                                                                                "component": "supervisor",
                                                                                "request_id": request_id,
                                                                                "error": str(e),
                                                                                "event": "supervisor_message_extraction_fallback"
                                                                            }
                                                                        )
                                                                        supervisor_message_parsed_data = _extract_json_from_text(text_content)
                                                                        if supervisor_message_parsed_data:
                                                                            logger.info(
                                                                                "Successfully extracted JSON from supervisor_message (bracket-matching)",
                                                                                extra={
                                                                                    "component": "supervisor",
                                                                                    "request_id": request_id,
                                                                                    "has_query": "query" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                    "has_data": "data" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                    "has_visualization": "visualization" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                                                    "data_rows": len(supervisor_message_parsed_data.get("data", [])) if isinstance(supervisor_message_parsed_data, dict) else 0,
                                                                                    "event": "supervisor_message_extracted"
                                                                                }
                                                                            )
                                                                        else:
                                                                            logger.warning(
                                                                                "Failed to extract JSON from supervisor_message (both methods failed)",
                                                                                extra={
                                                                                    "component": "supervisor",
                                                                                    "request_id": request_id,
                                                                                    "text_length": len(text_content),
                                                                                    "text_preview": text_content[:200],
                                                                                    "event": "supervisor_message_extraction_failed"
                                                                                }
                                                                            )
                                                    
                                                    # Yield essential events to client
                                                    # - pipeline_progress: for stage updates
                                                    # - supervisor_message: contains the final complete response from LLM (1:1 passthrough)
                                                    if converted_event:
                                                        event_type = converted_event.get("event_type")
                                                        # Yield pipeline_progress and supervisor_message events
                                                        # supervisor_message contains the complete final response - pass it through directly
                                                        if event_type in ["pipeline_progress", "supervisor_message"]:
                                                            yield converted_event
                                                            if event_type == "supervisor_message":
                                                                logger.info(
                                                                    "[EVENT] Yielding supervisor_message event to client",
                                                                    extra={
                                                                        "component": "supervisor",
                                                                        "request_id": request_id,
                                                                        "event": "supervisor_message_yielded"
                                                                    }
                                                                )

                                            # Handle ModelStopReason - final event with complete message
                                            elif isinstance(event, ModelStopReason):
                                                final_message = event.message
                                                usage_metrics = event.usage
                                                stream_metrics = event.metrics
                                                stop_reason = event.stop_reason

                                                logger.info(
                                                    "[PERF] Supervisor Agent streaming complete - id=%s, stop_reason=%s, chunks=%d",
                                                    request_id, stop_reason, chunk_count
                                                )

                                                # Don't yield ModelStopReason events - data is captured for final_response
                                                # This reduces response size by not sending intermediate stop events

                                                # NULL CHECK: Ensure final_message exists
                                                if not final_message:
                                                    logger.error(
                                                        f"ModelStopReason received but final_message is None: id={request_id}, stop_reason={stop_reason}")
                                                    # Handle error case based on stop_reason
                                                    if stop_reason == "end_turn":
                                                        break
                                                    elif stop_reason == "tool_use":
                                                        continue
                                                    else:
                                                        break

                                                # Clear tool_calls for this iteration (prevent accumulation)
                                                tool_calls = []

                                                # Extract complete content from final message
                                                content = None
                                                if isinstance(final_message, dict):
                                                    content = final_message.get(
                                                        "content", [])
                                                elif hasattr(final_message, 'content'):
                                                    content = getattr(
                                                        final_message, 'content', [])

                                                # Process content blocks from final_message
                                                # - Text: Only extract if not already received from deltas (prevents double accumulation)
                                                # - toolUse/toolResult: ALWAYS extract (needed for pipeline_progress events)
                                                if content:
                                                    for content_block in content:
                                                        if isinstance(content_block, dict):
                                                            if "text" in content_block:
                                                                # Only extract text if not already received from deltas
                                                                if not text_received_from_deltas:
                                                                    text_content = content_block["text"]
                                                                    if text_content:
                                                                        accumulated_text += text_content
                                                                        text_received_from_deltas = True
                                                            elif "toolUse" in content_block:
                                                                # ALWAYS extract toolUse for pipeline_progress events
                                                                tool_calls.append(
                                                                    content_block["toolUse"])
                                                            elif "toolResult" in content_block:
                                                                # Parse tool result to extract structured data
                                                                tool_result = content_block["toolResult"]
                                                                try:
                                                                    # Tool result may be a string (JSON) or dict
                                                                    if isinstance(tool_result, str):
                                                                        tool_result_data = json.loads(
                                                                            tool_result)
                                                                    else:
                                                                        tool_result_data = tool_result

                                                                    # Extract query, data, visualization from tool results
                                                                    if "query" in tool_result_data:
                                                                        extracted_query = tool_result_data.get(
                                                                            "query")
                                                                    if "data" in tool_result_data:
                                                                        extracted_data = tool_result_data.get(
                                                                            "data", [])
                                                                    if "visualization" in tool_result_data:
                                                                        extracted_viz = tool_result_data.get(
                                                                            "visualization", {})

                                                                    # Determine which tool this result belongs to based on content
                                                                    tool_name = None
                                                                    if extracted_query and not extracted_data:
                                                                        tool_name = "query_exec_agent_tool"
                                                                    elif extracted_data and not extracted_viz:
                                                                        tool_name = "query_exec_agent_tool"
                                                                    elif extracted_viz:
                                                                        tool_name = "visualization_agent_tool"
                                                                    elif "grounding" in tool_result_data or "tables" in tool_result_data:
                                                                        tool_name = "metadata_agent_tool"

                                                                    # Emit tool execution result event
                                                                    if tool_name:
                                                                        yield {
                                                                            "event_type": "tool_execution_result",
                                                                            "source": "tool",
                                                                            "tool_name": tool_name,
                                                                            "timestamp": int(time.time() * 1000),
                                                                            "data": {
                                                                                "execution_id": f"exec_{request_id}_{tool_name}",
                                                                                "status": "success",
                                                                                "result": {
                                                                                    "query": extracted_query,  # Keep query (small, useful for early display)
                                                                                    # Don't send data array - only metadata
                                                                                    "data_row_count": len(extracted_data) if extracted_data else 0,  # Only count
                                                                                    "data_columns": list(extracted_data[0].keys()) if extracted_data and len(extracted_data) > 0 else [],  # Column names only
                                                                                    # Don't send full visualization - only flag
                                                                                    "visualization_present": bool(extracted_viz),  # Only flag
                                                                                    "status": "success"
                                                                                },
                                                                                "performance": {
                                                                                    "execution_time_ms": 0  # Will be populated from tool metrics if available
                                                                                }
                                                                            },
                                                                            "metadata": {
                                                                                "request_id": request_id,
                                                                                "session_id": session_id or request_id
                                                                            }
                                                                        }

                                                                    # Emit completion events for tools based on tool result content
                                                                    if extracted_query:
                                                                        yield _emit_pipeline_progress("sql", "completed", request_id=request_id, session_id=session_id, query=extracted_query, message="SQL query generated")
                                                                    if extracted_data:
                                                                        yield _emit_pipeline_progress("execution", "completed", request_id=request_id, session_id=session_id, rows=len(extracted_data), data=extracted_data, message=f"Query executed, returned {len(extracted_data)} rows")
                                                                    if extracted_viz:
                                                                        yield _emit_pipeline_progress("results", "completed", request_id=request_id, session_id=session_id, message="Visualization generated")

                                                                    logger.debug(
                                                                        "[STREAM] Tool result parsed - id=%s, has_query=%s, has_data=%s, has_viz=%s",
                                                                        request_id, extracted_query is not None, len(
                                                                            extracted_data) > 0, len(extracted_viz) > 0
                                                                    )
                                                                except Exception as parse_error:
                                                                    logger.warning(
                                                                        f"Failed to parse tool result: id={request_id}, error={parse_error}")

                                                # Handle all stop reasons
                                                if stop_reason == "tool_use" and tool_calls:
                                                    logger.info(
                                                        "[STREAM] Tools requested by Supervisor - id=%s, tool_count=%d",
                                                        request_id, len(
                                                            tool_calls)
                                                    )

                                                    # Emit pipeline progress for each tool call
                                                    for tool_call in tool_calls:
                                                        tool_name = tool_call.get(
                                                            "name", "")

                                                        # Emit pipeline progress based on tool name
                                                        # Note: Template thinking removed - organic thinking comes from model's text stream
                                                        if tool_name == "metadata_agent_tool":
                                                            yield _emit_pipeline_progress("metadata", "in_progress", request_id=request_id, session_id=session_id, message="Discovering relevant tables and columns")
                                                            logger.info(
                                                                "[STREAM] Metadata agent tool requested - id=%s",
                                                                request_id
                                                            )
                                                        elif tool_name == "query_exec_agent_tool":
                                                            yield _emit_pipeline_progress("sql", "in_progress", request_id=request_id, session_id=session_id, message="Generating SQL query")
                                                            logger.info(
                                                                "[STREAM] QueryExec agent tool requested - id=%s",
                                                                request_id
                                                            )
                                                        elif tool_name == "visualization_agent_tool":
                                                            yield _emit_pipeline_progress("results", "in_progress", request_id=request_id, session_id=session_id, message="Generating visualization")
                                                            logger.info(
                                                                "[STREAM] Visualization agent tool requested - id=%s",
                                                                request_id
                                                            )

                                                    # Clear tool_calls after processing (for next iteration)
                                                    tool_calls = []
                                                    # Continue streaming - Strands SDK will execute tools and continue
                                                    continue

                                                elif stop_reason == "end_turn":
                                                    # Normal completion - flush any remaining text batch
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    break
                                                elif stop_reason == "max_tokens":
                                                    # Token limit reached - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.warning(
                                                        f"Max tokens reached: id={request_id}")
                                                    break
                                                elif stop_reason == "content_filtered":
                                                    # Content was filtered - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.warning(
                                                        f"Content filtered: id={request_id}")
                                                    break
                                                elif stop_reason == "guardrail_intervened":
                                                    # Guardrail intervened - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.warning(
                                                        f"Guardrail intervened: id={request_id}")
                                                    break
                                                elif stop_reason == "interrupt":
                                                    # Interrupted - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.info(
                                                        f"Stream interrupted: id={request_id}")
                                                    break
                                                elif stop_reason == "stop_sequence":
                                                    # Stop sequence encountered - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.info(
                                                        f"Stop sequence encountered: id={request_id}")
                                                    break
                                                else:
                                                    # Unknown stop reason - flush batch and break
                                                    if text_batch_buffer:
                                                        yield {
                                                            "event_type": "supervisor_text_delta",
                                                            "source": "supervisor_agent",
                                                            "timestamp": int(time.time() * 1000),
                                                            "data": {
                                                                "delta": text_batch_buffer,
                                                                "content_block_index": 0,
                                                                "accumulated_length": len(accumulated_text),
                                                                "batched": True,
                                                                "batch_size": len(text_batch_buffer)
                                                            },
                                                            "metadata": {
                                                                "request_id": request_id,
                                                                "session_id": session_id or request_id
                                                            }
                                                        }
                                                        text_batch_buffer = ""
                                                    logger.warning(
                                                        f"Unknown stop reason: {stop_reason}, id={request_id}")
                                                    break

                                            # Fallback: Handle any other event types
                                            else:
                                                # Don't yield unknown event types - reduces response size
                                                # Only pipeline_progress and final_response should be sent to client
                                                pass

                                        except (GeneratorExit, asyncio.CancelledError, BrokenPipeError) as conn_error:
                                            # Client disconnected - stop processing
                                            logger.debug(
                                                f"Client disconnected: id={request_id}, "
                                                f"error={type(conn_error).__name__}, chunks_processed={chunk_count}"
                                            )
                                            break

                                        except Exception as event_error:
                                            logger.error(
                                                f"Error processing streaming event: id={request_id}, error={event_error}",
                                                exc_info=True
                                            )
                                            # Continue processing other events
                                            continue

                                except (GeneratorExit, asyncio.CancelledError, BrokenPipeError) as stream_conn_error:
                                    # Stream-level disconnection
                                    logger.debug(
                                        f"Stream disconnected: id={request_id}, "
                                        f"error={type(stream_conn_error).__name__}, chunks_processed={chunk_count}"
                                    )

                                # Flush any remaining text batch buffer before checking final_message
                                if text_batch_buffer:
                                    batch_size = len(text_batch_buffer)
                                    yield {
                                        "event_type": "supervisor_text_delta",
                                        "source": "supervisor_agent",
                                        "timestamp": int(time.time() * 1000),
                                        "data": {
                                            "delta": text_batch_buffer,
                                            "content_block_index": 0,
                                            "accumulated_length": len(accumulated_text),
                                            "batched": True,
                                            "batch_size": batch_size
                                        },
                                        "metadata": {
                                            "request_id": request_id,
                                            "session_id": session_id or request_id
                                        }
                                    }
                                    text_batch_buffer = ""
                                    logger.debug(
                                        "[STREAM] Flushed final text batch - id=%s, batch_size=%d",
                                        request_id, batch_size
                                    )

                                # DEBUG: Log stream completion state
                                logger.info(
                                    "[STREAM_DEBUG] Stream ended - checking captured data",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "chunk_count": chunk_count,
                                        "stream_completed_successfully": stream_completed_successfully,
                                        "has_final_message": final_message is not None,
                                        "final_message_length": len(final_message) if final_message else 0,
                                        "has_supervisor_message_raw": bool(supervisor_message_raw_content),
                                        "supervisor_message_raw_length": len(supervisor_message_raw_content) if supervisor_message_raw_content else 0,
                                        "has_accumulated_text": bool(accumulated_text),
                                        "accumulated_text_length": len(accumulated_text) if accumulated_text else 0,
                                        "has_supervisor_parsed_data": bool(supervisor_message_parsed_data),
                                        "text_received_from_deltas": text_received_from_deltas,
                                        "event": "stream_completion_debug"
                                    }
                                )

                                # Handle stream completion - check if we got a final_message OR successful completion
                                # If we have accumulated_text with content OR stream_completed_successfully, treat as success
                                if final_message is None and not stream_completed_successfully:
                                    # Check if we have accumulated text - if yes, treat as successful completion
                                    if accumulated_text and accumulated_text.strip():
                                        logger.info(
                                            f"Stream completed with text but no final_message: id={request_id}, chunks={chunk_count}, text_length={len(accumulated_text)}")
                                        # Treat as successful completion - we have the response text
                                        stream_completed_successfully = True
                                    else:
                                        # No text and no completion signal - this is a real error
                                        logger.warning(
                                            f"Stream ended without completion or text: id={request_id}, chunks={chunk_count}")
                                        response_text = "Stream ended unexpectedly - no response generated"

                                        # Return error response
                                        result = {
                                            "event_type": "final_response",
                                            "source": "orchestrator",
                                            "timestamp": int(time.time() * 1000),
                                            "data": {
                                                "query": None,
                                                "data": [],
                                                "error": "Stream ended without completion",
                                                "message": response_text
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "total_duration_ms": int((time.time() - request_start) * 1000),
                                                "status": "error"
                                            }
                                        }
                                        yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error="Stream ended unexpectedly")
                                        # Industry standard: Update span with error status
                                        if supervisor_llm_span:
                                            _update_span_with_error(
                                                supervisor_llm_span,
                                                error="Stream ended unexpectedly",
                                                error_message="Stream ended unexpectedly - no response generated",
                                                duration_seconds=supervisor_duration if 'supervisor_duration' in locals() else 0,
                                                chunks_received=chunk_count
                                            )
                                        # Industry standard: Update trace output with error status
                                        _update_trace_output(obs, result, request_id, is_error=True)
                                        yield result
                                        return

                                supervisor_duration = time.time() - supervisor_start

                                # Update span with timing information
                                if supervisor_llm_span:
                                    time_to_first_byte_ms = int(
                                        (first_byte_time - supervisor_start) * 1000) if first_byte_time else None
                                    span_output = {
                                        "streaming": True,
                                        "chunks_received": chunk_count,
                                        "response_length": len(accumulated_text),
                                        "duration_seconds": supervisor_duration
                                    }
                                    if time_to_first_byte_ms is not None:
                                        span_output["time_to_first_byte_ms"] = time_to_first_byte_ms
                                    if usage_metrics:
                                        span_output["input_tokens"] = usage_metrics.get(
                                            "inputTokens", 0)
                                        span_output["output_tokens"] = usage_metrics.get(
                                            "outputTokens", 0)
                                    supervisor_llm_span.update(
                                        output=span_output)

                                logger.info(
                                    "[PERF] Supervisor Agent LLM streaming complete - id=%s, duration=%.3fs, chunks=%d, ttfbb=%.3fs, response_length=%d",
                                    request_id, supervisor_duration, chunk_count,
                                    (first_byte_time -
                                     supervisor_start) if first_byte_time else 0.0,
                                    len(accumulated_text)
                                )

                                # Save conversation messages for session continuity
                                # This persists the messages so the next request with same session_id
                                # will have access to the conversation history
                                if hasattr(supervisor_agent, 'messages') and supervisor_agent.messages:
                                    _save_session_messages(used_session_id, supervisor_agent.messages)

                                # Parse Supervisor Agent response from multiple sources
                                # Try: 1) accumulated_text from streaming, 2) final_message.content, 3) tool results
                                try:
                                    # Primary source: accumulated_text from streaming
                                    # Deduplicate text before using it (remove duplicate substrings)
                                    response_text = accumulated_text.strip()

                                    # Deduplicate text: Remove duplicate sentences/phrases
                                    if response_text:
                                        # Split by newlines and sentences, remove duplicates
                                        lines = response_text.split('\n')
                                        seen_lines = set()
                                        deduplicated_lines = []
                                        for line in lines:
                                            line_stripped = line.strip()
                                            line_lower = line_stripped.lower()
                                            # Only add if we haven't seen this line before (case-insensitive)
                                            if line_stripped and line_lower not in seen_lines:
                                                seen_lines.add(line_lower)
                                                deduplicated_lines.append(
                                                    line_stripped)

                                        # If deduplication removed content, use original (might have intentional repetition)
                                        # Otherwise use deduplicated version
                                        if len(deduplicated_lines) > 0:
                                            deduplicated_text = '\n'.join(
                                                deduplicated_lines)
                                            # Only use deduplicated if it's significantly shorter (indicates duplicates)
                                            if len(deduplicated_text) < len(response_text) * 0.7:
                                                response_text = deduplicated_text

                                    # Fallback 1: If empty, try extracting from final_message (only if we didn't get deltas)
                                    if not response_text and final_message and not text_received_from_deltas:
                                        if hasattr(final_message, 'content'):
                                            for content_block in final_message.content:
                                                if "text" in content_block:
                                                    text_content = content_block["text"]
                                                    if text_content:
                                                        response_text += text_content
                                        response_text = response_text.strip()

                                    # Fallback 2: If still empty, use tool results or conversational response
                                    if not response_text:
                                        if extracted_query or extracted_data or extracted_viz:
                                            # We have tool results but no text - construct response from tool results
                                            response_text = "Supervisor Agent completed with tool results"
                                        else:
                                            # No text and no tool results - use default message
                                            response_text = "Supervisor Agent completed successfully"

                                    # Try to parse as JSON first (if Supervisor returns structured JSON)
                                    supervisor_result = None
                                    
                                    # If we haven't extracted from supervisor_message yet, try extracting from accumulated_text
                                    if not supervisor_message_parsed_data and response_text:
                                        logger.info(
                                            "supervisor_message_parsed_data not set, attempting extraction from accumulated_text",
                                            extra={
                                                "component": "supervisor",
                                                "request_id": request_id,
                                                "text_length": len(response_text),
                                                "text_preview": response_text[:300],
                                                "event": "extraction_from_accumulated_text"
                                            }
                                        )
                                        try:
                                            supervisor_message_parsed_data = json.loads(response_text)
                                            logger.info(
                                                "Successfully extracted JSON from accumulated_text (direct parse)",
                                                extra={
                                                    "component": "supervisor",
                                                    "request_id": request_id,
                                                    "has_query": "query" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                    "has_data": "data" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                    "data_rows": len(supervisor_message_parsed_data.get("data", [])) if isinstance(supervisor_message_parsed_data, dict) and isinstance(supervisor_message_parsed_data.get("data"), list) else 0,
                                                    "event": "supervisor_message_extracted_from_accumulated"
                                                }
                                            )
                                        except json.JSONDecodeError:
                                            # Try bracket-matching extraction
                                            supervisor_message_parsed_data = _extract_json_from_text(response_text)
                                            if supervisor_message_parsed_data:
                                                logger.info(
                                                    "Successfully extracted JSON from accumulated_text (bracket-matching)",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_query": "query" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                        "has_data": "data" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                        "data_rows": len(supervisor_message_parsed_data.get("data", [])) if isinstance(supervisor_message_parsed_data, dict) and isinstance(supervisor_message_parsed_data.get("data"), list) else 0,
                                                        "event": "supervisor_message_extracted_from_accumulated"
                                                    }
                                                )
                                            else:
                                                logger.warning(
                                                    "Failed to extract JSON from accumulated_text",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "text_length": len(response_text),
                                                        "event": "extraction_from_accumulated_failed"
                                                    }
                                                )
                                        except json.JSONDecodeError:
                                            # Try bracket-matching extraction
                                            supervisor_message_parsed_data = _extract_json_from_text(response_text)
                                            if supervisor_message_parsed_data:
                                                logger.info(
                                                    "Successfully extracted JSON from accumulated_text (bracket-matching)",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_query": "query" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                        "has_data": "data" in supervisor_message_parsed_data if isinstance(supervisor_message_parsed_data, dict) else False,
                                                        "event": "supervisor_message_extracted_from_accumulated"
                                                    }
                                                )
                                    
                                    try:
                                        supervisor_result = json.loads(
                                            response_text)
                                    except json.JSONDecodeError:
                                        # If not JSON, try to extract JSON from text using bracket-matching
                                        # This handles deeply nested visualization objects (all 14 chart types)
                                        extracted_json = _extract_json_from_text(response_text)
                                        if extracted_json:
                                            supervisor_result = extracted_json
                                            logger.debug("Extracted JSON from supervisor response using bracket-matching")
                                        else:
                                            supervisor_result = {
                                                "response": response_text}

                                    # Extract final response structure from Supervisor Agent result
                                    # Supervisor Agent should return: {query, data, visualization} or similar
                                    # Check for common response formats

                                    # PRIORITY: Check supervisor_message_parsed_data FIRST (from supervisor_message events)
                                    # This handles cases where accumulated_text is incomplete but supervisor_message has the full JSON
                                    if supervisor_message_parsed_data and isinstance(supervisor_message_parsed_data, dict):
                                        if "query" in supervisor_message_parsed_data or "data" in supervisor_message_parsed_data or "visualization" in supervisor_message_parsed_data or "type" in supervisor_message_parsed_data:
                                            logger.info(
                                                "Using supervisor_message_parsed_data as primary source (accumulated_text may be incomplete)",
                                                extra={
                                                    "component": "supervisor",
                                                    "request_id": request_id,
                                                    "accumulated_text_length": len(accumulated_text) if accumulated_text else 0,
                                                    "supervisor_message_keys": list(supervisor_message_parsed_data.keys()),
                                                    "event": "using_supervisor_message_data"
                                                }
                                            )
                                            supervisor_result = supervisor_message_parsed_data

                                    if isinstance(supervisor_result, dict):
                                        # Check if Supervisor returned structured response
                                        if "query" in supervisor_result or "data" in supervisor_result or "visualization" in supervisor_result or "type" in supervisor_result:
                                            # Supervisor returned structured response - use it directly
                                            total_duration = time.time() - request_start

                                            # Build agent metrics
                                            agent_metrics_dict = {}
                                            if "_agent_metrics" in supervisor_result:
                                                agent_metrics_collected = supervisor_result.get(
                                                    "_agent_metrics", {})
                                                agent_metrics_dict = agent_metrics_collected
                                                if agent_metrics_collected:
                                                    agent_metrics_dict["combined"] = _combine_agent_metrics(
                                                        agent_metrics_collected)

                                            # Add usage metrics from streaming
                                            if usage_metrics:
                                                if "supervisor" not in agent_metrics_dict:
                                                    agent_metrics_dict["supervisor"] = {
                                                    }
                                                agent_metrics_dict["supervisor"].update({
                                                    "input_tokens": usage_metrics.get("inputTokens", 0),
                                                    "output_tokens": usage_metrics.get("outputTokens", 0),
                                                    "total_tokens": usage_metrics.get("totalTokens", 0)
                                                })

                                            # Determine primary data source (priority order)
                                            data_source = None
                                            if supervisor_message_parsed_data and isinstance(supervisor_message_parsed_data, dict):
                                                data_source = supervisor_message_parsed_data
                                                logger.info(
                                                    "Using supervisor_message_parsed_data as primary source for final_response",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_query": "query" in supervisor_message_parsed_data,
                                                        "has_data": "data" in supervisor_message_parsed_data,
                                                        "has_visualization": "visualization" in supervisor_message_parsed_data,
                                                        "data_rows": len(supervisor_message_parsed_data.get("data", [])) if isinstance(supervisor_message_parsed_data.get("data"), list) else 0,
                                                        "event": "using_supervisor_message_data"
                                                    }
                                                )
                                            elif supervisor_result and isinstance(supervisor_result, dict):
                                                data_source = supervisor_result
                                                logger.info(
                                                    "Using supervisor_result as secondary source for final_response",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_query": "query" in supervisor_result,
                                                        "has_data": "data" in supervisor_result,
                                                        "event": "using_supervisor_result_data"
                                                    }
                                                )
                                            else:
                                                # Fallback: construct from tool results
                                                data_source = {
                                                    "query": extracted_query,
                                                    "data": extracted_data,
                                                    "visualization": extracted_viz
                                                }
                                                logger.warning(
                                                    "Using tool results as fallback source for final_response (supervisor_message not extracted)",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_extracted_query": bool(extracted_query),
                                                        "has_extracted_data": bool(extracted_data),
                                                        "has_extracted_viz": bool(extracted_viz),
                                                        "event": "using_tool_results_data"
                                                    }
                                                )
                                            
                                            # Extract and truncate data array
                                            data_array = data_source.get("data", []) if data_source else []
                                            data_total_rows = len(data_array) if isinstance(data_array, list) else 0
                                            data_truncated = False
                                            
                                            if not isinstance(data_array, list):
                                                data_array = []
                                                data_total_rows = 0
                                                data_truncated = False
                                                truncated_data = []
                                            elif len(data_array) == 0:
                                                data_total_rows = 0
                                                data_truncated = False
                                                truncated_data = []
                                            elif len(data_array) > MAX_RESPONSE_DATA_ROWS:
                                                truncated_data = data_array[:MAX_RESPONSE_DATA_ROWS]
                                                data_truncated = True
                                                logger.info(
                                                    "Truncating data array for response size optimization",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "original_rows": data_total_rows,
                                                        "truncated_rows": MAX_RESPONSE_DATA_ROWS,
                                                        "reduction_percent": round((1 - MAX_RESPONSE_DATA_ROWS / data_total_rows) * 100, 2) if data_total_rows > 0 else 0,
                                                        "event": "data_truncation"
                                                    }
                                                )
                                            else:
                                                truncated_data = data_array
                                            
                                            # Extract and optionally truncate visualization
                                            visualization = data_source.get("visualization", {}) if data_source else {}
                                            if isinstance(visualization, dict):
                                                # Check visualization size (rough estimate)
                                                try:
                                                    viz_json_str = json.dumps(visualization, default=str)
                                                    viz_size_kb = len(viz_json_str.encode('utf-8')) / 1024
                                                    
                                                    if viz_size_kb > MAX_VISUALIZATION_SIZE_KB:
                                                        # Truncate visualization data arrays if present
                                                        if "visualization" in visualization and isinstance(visualization["visualization"], dict):
                                                            chart_data = visualization["visualization"].get("chart_data", {})
                                                            if "data" in chart_data and isinstance(chart_data["data"], list):
                                                                original_points = len(chart_data["data"])
                                                                if original_points > 1000:  # Limit chart data points
                                                                    chart_data["data"] = chart_data["data"][:1000]
                                                                    logger.info(
                                                                        "Truncating visualization chart data",
                                                                        extra={
                                                                            "component": "supervisor",
                                                                            "request_id": request_id,
                                                                            "original_points": original_points,
                                                                            "truncated_points": 1000,
                                                                            "event": "visualization_truncation"
                                                                        }
                                                                    )
                                                except Exception as viz_err:
                                                    logger.warning(
                                                        "Failed to check visualization size",
                                                        extra={
                                                            "component": "supervisor",
                                                            "request_id": request_id,
                                                            "error": str(viz_err),
                                                            "event": "visualization_size_check_failed"
                                                        }
                                                    )
                                            
                                            # Handle missing supervisor_message case
                                            if not supervisor_message_parsed_data:
                                                logger.warning(
                                                    "supervisor_message not received, using fallback sources",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "has_supervisor_result": supervisor_result is not None,
                                                        "has_tool_results": bool(extracted_query or extracted_data or extracted_viz),
                                                        "event": "supervisor_message_missing"
                                                    }
                                                )

                                            # Primary source: Use supervisor_message_raw_content (1:1 passthrough)
                                            # This ensures we capture the full LLM response regardless of JSON parsing success
                                            final_query = data_source.get("query") if data_source else None
                                            final_data = truncated_data
                                            final_message = ""
                                            final_visualization = visualization

                                            # If we have raw supervisor_message content, use it as primary source
                                            if supervisor_message_raw_content:
                                                logger.info(
                                                    "Using supervisor_message_raw_content as primary source",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "raw_content_length": len(supervisor_message_raw_content),
                                                        "event": "using_raw_supervisor_message"
                                                    }
                                                )
                                                # Try to parse the raw content as JSON for structured data
                                                raw_json = _extract_json_from_text(supervisor_message_raw_content)
                                                if raw_json and isinstance(raw_json, dict):
                                                    # Extract structured data from raw content
                                                    if not final_query:
                                                        final_query = raw_json.get("query")
                                                    if not final_data or len(final_data) == 0:
                                                        raw_data = raw_json.get("data", [])
                                                        if isinstance(raw_data, list) and len(raw_data) > 0:
                                                            final_data = raw_data[:MAX_RESPONSE_DATA_ROWS]
                                                            data_total_rows = len(raw_data)
                                                            data_truncated = len(raw_data) > MAX_RESPONSE_DATA_ROWS
                                                    if not final_visualization or final_visualization == {}:
                                                        final_visualization = raw_json.get("visualization", {})
                                                    final_message = raw_json.get("message", "")
                                                    logger.info(
                                                        "Extracted structured data from supervisor_message_raw_content",
                                                        extra={
                                                            "component": "supervisor",
                                                            "request_id": request_id,
                                                            "has_query": bool(final_query),
                                                            "has_data": bool(final_data),
                                                            "data_rows": len(final_data) if final_data else 0,
                                                            "has_visualization": bool(final_visualization),
                                                            "event": "raw_content_json_extracted"
                                                        }
                                                    )
                                                else:
                                                    # JSON parsing failed - use raw content as message
                                                    final_message = supervisor_message_raw_content
                                                    logger.info(
                                                        "JSON parsing failed, using raw content as message",
                                                        extra={
                                                            "component": "supervisor",
                                                            "request_id": request_id,
                                                            "raw_content_length": len(supervisor_message_raw_content),
                                                            "event": "raw_content_as_message"
                                                        }
                                                    )
                                            # Fallback to data_source (parsed supervisor_message_parsed_data)
                                            elif data_source:
                                                final_message = data_source.get("message", "")
                                            # Last resort: use accumulated_text
                                            elif accumulated_text:
                                                fallback_json = _extract_json_from_text(accumulated_text)
                                                if fallback_json and isinstance(fallback_json, dict):
                                                    if not final_query:
                                                        final_query = fallback_json.get("query")
                                                    if not final_data or len(final_data) == 0:
                                                        fallback_data = fallback_json.get("data", [])
                                                        if isinstance(fallback_data, list) and len(fallback_data) > 0:
                                                            final_data = fallback_data[:MAX_RESPONSE_DATA_ROWS]
                                                            data_total_rows = len(fallback_data)
                                                            data_truncated = len(fallback_data) > MAX_RESPONSE_DATA_ROWS
                                                    if not final_visualization or final_visualization == {}:
                                                        final_visualization = fallback_json.get("visualization", {})
                                                    final_message = fallback_json.get("message", "")
                                                else:
                                                    final_message = accumulated_text

                                            # Truncate message if too long (max 10KB)
                                            MAX_MESSAGE_LENGTH = 10000
                                            if final_message and len(final_message) > MAX_MESSAGE_LENGTH:
                                                final_message = final_message[:MAX_MESSAGE_LENGTH] + "... [truncated]"

                                            # DEBUG: Log all sources and final values before creating response
                                            logger.info(
                                                "[FINAL_RESPONSE_DEBUG] Data sources available",
                                                extra={
                                                    "component": "supervisor",
                                                    "request_id": request_id,
                                                    "has_supervisor_message_raw": bool(supervisor_message_raw_content),
                                                    "supervisor_message_raw_length": len(supervisor_message_raw_content) if supervisor_message_raw_content else 0,
                                                    "supervisor_message_raw_preview": supervisor_message_raw_content[:500] if supervisor_message_raw_content else "NONE",
                                                    "has_data_source": bool(data_source),
                                                    "data_source_keys": list(data_source.keys()) if data_source else [],
                                                    "has_accumulated_text": bool(accumulated_text),
                                                    "accumulated_text_length": len(accumulated_text) if accumulated_text else 0,
                                                    "accumulated_text_preview": accumulated_text[:500] if accumulated_text else "NONE",
                                                    "event": "final_response_debug_sources"
                                                }
                                            )
                                            logger.info(
                                                "[FINAL_RESPONSE_DEBUG] Final values being used",
                                                extra={
                                                    "component": "supervisor",
                                                    "request_id": request_id,
                                                    "final_query": final_query[:200] if final_query else "NULL",
                                                    "final_data_rows": len(final_data) if final_data else 0,
                                                    "final_data_preview": str(final_data[:2]) if final_data and len(final_data) > 0 else "EMPTY",
                                                    "final_visualization_keys": list(final_visualization.keys()) if isinstance(final_visualization, dict) else "NOT_DICT",
                                                    "final_message_length": len(final_message) if final_message else 0,
                                                    "final_message_preview": final_message[:300] if final_message else "EMPTY",
                                                    "event": "final_response_debug_values"
                                                }
                                            )

                                            # Create final response with industry-standard format
                                            result = {
                                                "event_type": "final_response",
                                                "source": "orchestrator",
                                                "timestamp": int(time.time() * 1000),
                                                "data": {
                                                    "query": final_query,
                                                    "data": final_data,  # Use truncated data
                                                    "data_total_rows": data_total_rows,  # Include original count
                                                    "data_truncated": data_truncated,  # Include truncation flag
                                                    "visualization": final_visualization,  # From raw content or fallback
                                                    "message": final_message,  # Include full message content
                                                    "insights": data_source.get("insights", {}) if data_source else {},
                                                    "agent_metrics": agent_metrics_dict
                                                },
                                                "metadata": {
                                                    "request_id": request_id,
                                                    "session_id": session_id or request_id,
                                                    "total_duration_ms": int(total_duration * 1000),
                                                    "status": "success"
                                                }
                                            }

                                            # Stage: Supervisor - Completed successfully
                                            yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent orchestration completed successfully")

                                            logger.info(
                                                "Non-FAQ path complete",
                                                extra={
                                                    "component": "supervisor",
                                                    "request_id": request_id,
                                                    "supervisor_time_seconds": supervisor_duration,
                                                    "total_time_seconds": total_duration,
                                                    "event": "non_faq_path_complete",
                                                    "performance": True
                                                }
                                            )

                                            # Industry standard: Update trace output (success)
                                            _update_trace_output(obs, result, request_id, is_error=False)
                                            
                                            # Calculate and log response size
                                            try:
                                                response_json = json.dumps(result, default=str)
                                                response_size_mb = len(response_json.encode('utf-8')) / (1024 * 1024)
                                                
                                                logger.info(
                                                    "Final response constructed",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "response_size_mb": round(response_size_mb, 2),
                                                        "data_rows": len(result.get("data", {}).get("data", [])),
                                                        "data_total_rows": result.get("data", {}).get("data_total_rows", 0),
                                                        "data_truncated": result.get("data", {}).get("data_truncated", False),
                                                        "has_visualization": bool(result.get("data", {}).get("visualization")),
                                                        "data_source": "supervisor_message" if supervisor_message_parsed_data else ("supervisor_result" if supervisor_result else "tool_results"),
                                                        "event": "final_response_constructed"
                                                    }
                                                )
                                            except Exception as size_err:
                                                logger.warning(
                                                    "Failed to calculate response size",
                                                    extra={
                                                        "component": "supervisor",
                                                        "request_id": request_id,
                                                        "error": str(size_err),
                                                        "event": "response_size_calculation_failed"
                                                    }
                                                )
                                            
                                            yield result
                                            return
                                        else:
                                            # Supervisor returned text response - try to extract JSON from text
                                            # Use bracket-matching to handle deeply nested visualization objects
                                            parsed_json = _extract_json_from_text(response_text)
                                            if parsed_json:
                                                total_duration = time.time() - request_start
                                                result = {
                                                    "event_type": "final_response",
                                                    "source": "orchestrator",
                                                    "timestamp": int(time.time() * 1000),
                                                    "data": {
                                                        "query": parsed_json.get("query") or extracted_query,
                                                        "data": parsed_json.get("data", []) or extracted_data,
                                                        "visualization": parsed_json.get("visualization", {}) or extracted_viz,
                                                        "message": parsed_json.get("message", "") or response_text  # Include message content
                                                    },
                                                    "metadata": {
                                                        "request_id": request_id,
                                                        "session_id": session_id or request_id,
                                                        "total_duration_ms": int(total_duration * 1000),
                                                        "status": "success"
                                                    }
                                                }
                                                logger.debug("Extracted visualization from supervisor text using bracket-matching")
                                                yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent orchestration completed")
                                                _update_trace_output(
                                                    obs, result, request_id)
                                                yield result
                                                return

                                    # If we can't parse structured response, check if we have tool results
                                    # Use tool results if available, otherwise return text response
                                    total_duration = time.time() - request_start

                                    if extracted_query or extracted_data or extracted_viz:
                                        # We have tool results - construct response from them
                                        result = {
                                            "event_type": "final_response",
                                            "source": "orchestrator",
                                            "timestamp": int(time.time() * 1000),
                                            "data": {
                                                "query": extracted_query,
                                                "data": extracted_data,
                                                "visualization": extracted_viz,
                                                "message": response_text or accumulated_text or ""  # Include message content
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "total_duration_ms": int(total_duration * 1000),
                                                "status": "success"
                                            }
                                        }
                                        yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent completed with tool results")
                                        # Industry standard: Update trace output (success)
                                        _update_trace_output(obs, result, request_id, is_error=False)
                                        yield result
                                        return

                                    # Final fallback: return Supervisor's text response
                                    # This handles cases where Supervisor returns conversational response (like greetings)
                                    # If we have a valid text response, treat as success (not partial/error)
                                    if response_text and len(response_text.strip()) > 0:
                                        logger.info(
                                            f"Supervisor Agent returned conversational text response: id={request_id}, response_length={len(response_text)}")
                                        result = {
                                            "event_type": "final_response",
                                            "source": "orchestrator",
                                            "timestamp": int(time.time() * 1000),
                                            "data": {
                                                "query": extracted_query,  # Include tool results if available
                                                "data": extracted_data,
                                                "visualization": extracted_viz,
                                                "message": response_text  # Full message for conversational responses
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "total_duration_ms": int(total_duration * 1000),
                                                "status": "success"  # Success for valid text responses
                                            }
                                        }
                                        yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent completed with conversational response")
                                        # Industry standard: Update trace output (success)
                                        _update_trace_output(obs, result, request_id, is_error=False)
                                        yield result
                                        return
                                    else:
                                        logger.warning(
                                            "Supervisor Agent returned empty or unrecognized response",
                                            extra={
                                                "component": "supervisor",
                                                "request_id": request_id,
                                                "response_length": len(response_text) if response_text else 0,
                                                "event": "supervisor_unrecognized_response"
                                            }
                                        )
                                        result = {
                                            "event_type": "final_response",
                                            "source": "orchestrator",
                                            "timestamp": int(time.time() * 1000),
                                            "data": {
                                                "query": extracted_query,
                                                "data": extracted_data,
                                                "visualization": extracted_viz,
                                                "message": response_text[:500] if response_text else "Supervisor Agent completed but response format not recognized",
                                                "raw_response": response_text[:1000] if response_text else None
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "total_duration_ms": int(total_duration * 1000),
                                                "status": "partial"
                                            }
                                        }
                                        yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent completed with text response")
                                        # Industry standard: Update trace output (partial success)
                                        _update_trace_output(obs, result, request_id, is_error=False)
                                        yield result
                                        return

                                except Exception as parse_error:
                                    error_msg = f"Failed to parse Supervisor Agent response: {str(parse_error)}"
                                    logger.error(
                                        "Failed to parse Supervisor Agent response",
                                        extra={
                                            "component": "supervisor",
                                            "request_id": request_id,
                                            "session_id": session_id,
                                            "error": str(parse_error),
                                            "error_type": type(parse_error).__name__,
                                            "event": "supervisor_parse_failed"
                                        },
                                        exc_info=True
                                    )
                                    total_duration = time.time() - request_start
                                    # Industry standard: Update span with error status
                                    if supervisor_llm_span:
                                        _update_span_with_error(
                                            supervisor_llm_span,
                                            error=parse_error,
                                            error_message=error_msg,
                                            duration_seconds=supervisor_duration if 'supervisor_duration' in locals() else 0
                                        )
                                    yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=error_msg)
                                    result = {
                                        "event_type": "final_response",
                                        "source": "orchestrator",
                                        "timestamp": int(time.time() * 1000),
                                        "data": {
                                            "query": None,
                                            "data": [],
                                            "error": error_msg
                                        },
                                        "metadata": {
                                            "request_id": request_id,
                                            "session_id": session_id or request_id,
                                            "total_duration_ms": int(total_duration * 1000),
                                            "status": "error"
                                        }
                                    }
                                    # Industry standard: Update trace output with error status
                                    _update_trace_output(obs, result, request_id, is_error=True)
                                    yield result
                                    return

                            except Exception as supervisor_error:
                                # Supervisor Agent invocation failed
                                supervisor_duration = time.time() - supervisor_start
                                total_duration = time.time() - request_start
                                error_msg = f"Supervisor Agent invocation failed: {str(supervisor_error)}"
                                logger.error(
                                    "Supervisor Agent invocation failed",
                                    extra={
                                        "component": "supervisor",
                                        "request_id": request_id,
                                        "session_id": session_id,
                                        "error": str(supervisor_error),
                                        "error_type": type(supervisor_error).__name__,
                                        "event": "supervisor_agent_failed",
                                        "duration_seconds": supervisor_duration
                                    },
                                    exc_info=True
                                )
                                # Industry standard: Update span with error status
                                if supervisor_llm_span:
                                    _update_span_with_error(
                                        supervisor_llm_span,
                                        error=supervisor_error,
                                        error_message=error_msg,
                                        duration_seconds=supervisor_duration
                                    )
                                yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=error_msg)
                                result = {
                                    "event_type": "final_response",
                                    "source": "orchestrator",
                                    "timestamp": int(time.time() * 1000),
                                    "data": {
                                        "query": None,
                                        "data": [],
                                        "error": error_msg
                                    },
                                    "metadata": {
                                        "request_id": request_id,
                                        "session_id": session_id or request_id,
                                        "total_duration_ms": int(total_duration * 1000),
                                        "status": "error"
                                    }
                                }
                                # Industry standard: Update trace output with error status
                                _update_trace_output(obs, result, request_id, is_error=True)
                                yield result
                                return

                except Exception as nonfaq_error:
                    # Catch any unexpected errors in the Non-FAQ path
                    total_duration = time.time() - request_start
                    error_msg = f"Unexpected error in Non-FAQ path: {str(nonfaq_error)}"
                    logger.error(
                        "Unexpected error in Non-FAQ path",
                        extra={
                            "component": "supervisor",
                            "request_id": request_id,
                            "session_id": session_id,
                            "error": str(nonfaq_error),
                            "error_type": type(nonfaq_error).__name__,
                            "event": "non_faq_path_error",
                            "duration_seconds": total_duration
                        },
                        exc_info=True
                    )
                    # Industry standard: Update span with error status if available
                    if obs:
                        try:
                            _update_span_with_error(
                                obs,
                                error=nonfaq_error,
                                error_message=error_msg,
                                duration_seconds=total_duration
                            )
                        except Exception:
                            pass  # Don't fail on span update error
                    yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=error_msg)
                    result = {
                        "event_type": "final_response",
                        "source": "orchestrator",
                        "timestamp": int(time.time() * 1000),
                        "data": {
                            "query": None,
                            "data": [],
                            "error": error_msg
                        },
                        "metadata": {
                            "request_id": request_id,
                            "session_id": session_id or request_id,
                            "total_duration_ms": int(total_duration * 1000),
                            "status": "error"
                        }
                    }
                    # Industry standard: Update trace output with error status
                    _update_trace_output(obs, result, request_id, is_error=True)
                    yield result

        # Note: Guardrails validation failure is already handled above with streaming events
        # This else block should not be reached if validation is done correctly above
        else:
            logger.error(
                "Request validation failed",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "reason": "missing_parameters",
                    "event": "validation_failed"
                }
            )
            result = {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Either question_id or question must be provided"
            }

            total_duration = time.time() - request_start
            logger.info(
                "Request completed",
                extra={
                    "component": "supervisor",
                    "request_id": request_id,
                    "path": "error",
                    "duration_seconds": total_duration,
                    "event": "request_complete"
                }
            )

            # Note: Error case occurs before Langfuse context manager is entered,
            # so we cannot update the trace here. Trace will be created when the context manager is entered for valid paths.

            yield result

    except (GeneratorExit, asyncio.CancelledError, BrokenPipeError) as conn_error:
        # Client disconnected
        logger.debug(
            "Client disconnected at handler level",
            extra={
                "component": "supervisor",
                "request_id": request_id,
                "error_type": type(conn_error).__name__,
                "event": "client_disconnected"
            }
        )
        return

    except Exception as e:
        total_duration = time.time() - request_start
        error_msg = f"Supervisor agent error: {str(e)}"
        logger.error(
            "Request failed",
            extra={
                "component": "supervisor",
                "request_id": request_id,
                "duration_seconds": total_duration,
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "request_failed"
            },
            exc_info=True
        )

        # Emit error event for top-level exception
        yield _emit_pipeline_progress("execution", "error", error=error_msg)

        result = {
            "event_type": "final_response",
            "source": "orchestrator",
            "timestamp": int(time.time() * 1000),
            "data": {
                "query": None,
                "data": [],
                "error": error_msg
            },
            "metadata": {
                "request_id": request_id,
                "session_id": session_id or request_id if 'session_id' in locals() else None,
                "total_duration_ms": int((time.time() - request_start) * 1000) if 'request_start' in locals() else 0,
                "status": "error"
            }
        }

        # Industry standard: Create trace even for errors outside context manager
        # This ensures all failed requests have trace visibility in Langfuse
        if langfuse_client and trace_id:
            try:
                error_trace_id = trace_id.lower() if trace_id else None
                if error_trace_id:
                    # Create error observation using start_as_current_observation for proper trace creation
                    error_cm = langfuse_client.start_as_current_observation(
                        as_type="span",
                        name="Supervisor Agent Error",
                        trace_context={"trace_id": error_trace_id},
                        session_id=session_id if 'session_id' in locals() else None,
                        user_id=user_id if 'user_id' in locals() else None,
                        level="ERROR",
                        status_message=error_msg[:500],
                        input={"request_id": request_id},
                        output=result,
                        metadata={
                            "error_type": type(e).__name__,
                            "duration_seconds": total_duration,
                            "agent": "supervisor"
                        }
                    )
                    error_obs = error_cm.__enter__()
                    error_cm.__exit__(None, None, None)  # End the observation
                    logger.info(
                        "Created error trace for failed request",
                        extra={
                            "component": "supervisor",
                            "request_id": request_id,
                            "trace_id": error_trace_id[:30],
                            "event": "error_trace_created"
                        }
                    )
            except Exception as trace_err:
                logger.warning(
                    "Failed to create error trace",
                    extra={
                        "component": "supervisor",
                        "request_id": request_id,
                        "error": str(trace_err),
                        "error_type": type(trace_err).__name__,
                        "event": "error_trace_creation_failed"
                    }
                )

        # Industry standard: Use timeout for flush to prevent blocking
        _flush_langfuse_with_timeout(timeout=2.0)

        yield result

    finally:
        # Close the stream to clean up resources
        # With per-request agents, lock contention is no longer an issue, but stream cleanup is still good practice
        # The finally block runs regardless of how the function exits (normal, exception, or early return)
        if stream is not None and hasattr(stream, 'aclose'):
            try:
                await stream.aclose()
                logger.debug(
                    "Stream closed successfully",
                    extra={
                        "component": "supervisor",
                        "request_id": request_id,
                        "event": "stream_closed"
                    }
                )
            except Exception as cleanup_error:
                logger.debug(
                    "Stream cleanup error (safe to ignore)",
                    extra={
                        "component": "supervisor",
                        "request_id": request_id,
                        "error": str(cleanup_error),
                        "event": "stream_cleanup_error"
                    }
                )


if __name__ == "__main__":
    # Run the BedrockAgentCoreApp server
    app.run()
