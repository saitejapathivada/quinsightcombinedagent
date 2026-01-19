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
from typing import Dict, Any, Optional, List
from pathlib import Path
from contextlib import contextmanager
import json
import re
import boto3
import os
import logging
import time
import asyncio
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Import retry utilities for Lambda invocations
try:
    from shared.retry_utils import retry_with_backoff, get_circuit_breaker, CircuitBreakerError
    from agents.queryexec.config import Config
    RETRY_UTILS_AVAILABLE = True
except ImportError:
    RETRY_UTILS_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning(
        "Retry utilities not available, Lambda invocations will not have retry logic")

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
    logging.warning(f"Failed to import visualization_agent_tool: {e}")
    visualization_agent_tool = None

# Query Execution Agent Tool: Generates SQL from grounding payloads, performs LLM-based
# semantic authorization, and executes queries on Redshift via Lambda function.
try:
    from agents.queryexec import query_exec_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import query_exec_agent_tool: {e}")
    query_exec_agent_tool = None

# Metadata Agent Tool: Converts natural language questions to structured grounding payloads
# by analyzing the question and discovering relevant tables/columns from schema metadata.
# Loads instructions from DynamoDB and combines with system prompt for context-aware grounding.
try:
    from agents.metadata import metadata_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import metadata_agent_tool: {e}")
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

# Log startup for deployment verification
logger.info("Supervisor Agent initializing")

# Configure OTEL exporter for Langfuse and initialize client
logger.info("=== Initializing Langfuse Client ===")
configure_otel_for_langfuse()
langfuse_client = get_langfuse_client()

if langfuse_client:
    logger.info("✅ Langfuse client initialized - detailed tracing enabled")
else:
    logger.warning(
        "⚠️  Langfuse client not available - observability will be disabled")

# Initialize BedrockAgentCoreApp - required entry point for AgentCore Runtime
# This app handles HTTP request/response conversion and async streaming support
app = BedrockAgentCoreApp()
# Use the same CloudWatch-configured logger everywhere (including inside decorators/contextmanagers).
# No stdout/print fallbacks.
app.logger = logger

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


@contextmanager
def _child_span(parent_span, name: str, *, span_type: str = "span", **span_kwargs):
    """
    Safely create a Langfuse child span using the Langfuse SDK v3 span-based API.

    Uses parent.start_span() for proper nesting.
    """
    if not parent_span or not hasattr(parent_span, 'start_span'):
        yield None
        return

    child_span = None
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
            "Created child span: %s parent_id=%s",
            name,
            getattr(parent_span, "id", "unknown"),
        )
        yield child_span

    except Exception as err:
        app.logger.warning(
            "Failed to create child span %s: %s", name, err, exc_info=True)
        yield None
    finally:
        # End the child span
        if child_span and hasattr(child_span, 'end'):
            try:
                child_span.end()
            except Exception as end_err:
                app.logger.warning(
                    "Failed to end child span %s: %s", name, end_err, exc_info=True)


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
    if "error" in kwargs:
        event["data"]["error"] = kwargs["error"]
    if "result" in kwargs:
        event["data"]["result"] = kwargs["result"]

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
                    logger.debug("Extracted JSON using bracket-matching from position %d", start_pos)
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
            # Handle contentBlockDelta
            if "contentBlockDelta" in event_data:
                delta_data = event_data["contentBlockDelta"]
                delta_text = delta_data.get("delta", {}).get(
                    "text", "") if isinstance(delta_data.get("delta"), dict) else ""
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
            # Handle contentBlockStop
            if "contentBlockStop" in event_data:
                return {
                    "event_type": "supervisor_content_block_stop",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": {
                        "content_block_index": event_data["contentBlockStop"].get("contentBlockIndex", 0)
                    },
                    "metadata": metadata
                }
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
            # Handle metadata
            if "metadata" in event_data:
                metadata_data = event_data["metadata"]
                # Clean metadata_data to remove object references
                cleaned_metadata = _clean_dict_for_json(metadata_data)
                return {
                    "event_type": "supervisor_metadata",
                    "source": "supervisor_agent",
                    "timestamp": timestamp,
                    "data": cleaned_metadata if cleaned_metadata is not None else {},
                    "metadata": metadata
                }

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
        delta_text = delta.get("text", "") if isinstance(
            delta, dict) else str(delta)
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
            logger.error("FAQ Lambda circuit breaker is open: %s", str(e))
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
            logger.error(f"FAQ Lambda returned error: {body['error']}")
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
# Path resolution supports both Docker container (/app/prompts/...) and local development
_prompt_path = Path(__file__).parent.parent.parent / \
    'prompts' / 'supervisor' / 'system.md'
_system_prompt = ""
if _prompt_path.exists():
    logger.info(f"Loading system prompt from: {_prompt_path}")
    with open(_prompt_path, 'r') as f:
        _system_prompt = f.read()
else:
    logger.warning(
        f"System prompt file not found at: {_prompt_path}, using default prompt")
    _system_prompt = """You are the Supervisor Agent for Quinstreet data analytics platform.

Available Tools:
1. fetch_faq_data: Fetch FAQ data from DynamoDB and execute SQL query on Redshift
   - Use when: question_id is provided
   - Returns: {"sql_query": str, "results": List[Dict], "question_id": str}

2. visualization_agent_tool: Generate visualizations, charts, KPIs, and insights from query results
   - Use when: You have SQL query results that need visualization
   - Returns: JSON string with {"query": str, "result": List[Dict], "visualization": Dict}

3. query_exec_agent_tool: Generate SQL from natural language and execute on Redshift
   - Use when: User asks a natural language question about data (when question_id is NOT provided)
   - Args: user_question (required), metadata_context (optional), execution_context (optional)
   - Returns: JSON string with query execution results including SQL, data, and status

Workflow for FAQ Path:
1. When question_id is provided:
   - Call fetch_faq_data(question_id) to get SQL query and results
   - If results are returned successfully, call visualization_agent_tool(sql_query, results, {"question_id": question_id})
   - Return the visualization response

Workflow for Custom Data Questions:
1. When question is provided (without question_id):
   - Call query_exec_agent_tool(user_question=question, metadata_context={...}, execution_context={...})
   - The tool will generate SQL, authorize it, and execute if authorized
   - Optionally call visualization_agent_tool if visualization is needed
   - Return the structured response with query results
"""

# Collect tools list for Supervisor Agent
# Tools are registered with the Strands Agent so they can be invoked by the LLM
# Note: Metadata agent is called directly in handler (not via LLM tool selection) for deterministic routing
_tools = [fetch_faq_data]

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
    from shared.model_config import get_supervisor_model
    model_id = get_supervisor_model()
    logger.info(f"Loaded Supervisor model from config: {model_id}")
except Exception as e:
    logger.warning(f"Failed to load model config: {e}, using fallback")
    model_id = os.getenv("BEDROCK_MODEL_ID",
                         "anthropic.claude-3-5-sonnet-20241022-v2:0")

# Log model ID prominently for deployment verification and debugging
# This helps verify the correct model is being used in production
logger.info("=" * 80)
logger.info(f"SUPERVISOR AGENT STARTING - Bedrock Model: {model_id}")
logger.info("=" * 80)
if os.getenv("IMAGE_VERSION"):
    logger.info(f"Docker Image Version: {os.getenv('IMAGE_VERSION')}")
logger.info("=" * 80)

# Initialize BedrockModel with configured model ID
# BedrockModel is the Strands SDK wrapper for AWS Bedrock model invocation
model = BedrockModel(model_id=model_id)
logger.info(f"BedrockModel initialized successfully with model_id: {model_id}")

# Initialize SummarizingConversationManager for session context awareness
# This enables the Supervisor Agent to remember previous questions in a session
# and maintain context across multi-turn conversations
try:
    conversation_manager = SummarizingConversationManager(
        summary_ratio=0.3,                 # Summarize ~30% of older messages
        preserve_recent_messages=10       # Always keep last 10 messages verbatim
    )
    logger.info(
        "SummarizingConversationManager initialized successfully with summary_ratio=0.3, preserve_recent_messages=10")
except Exception as e:
    logger.warning(
        f"Failed to initialize SummarizingConversationManager: {e}. Falling back to default conversation manager.")
    conversation_manager = None  # Agent will use default SlidingWindowConversationManager

# Initialize Supervisor Agent with tools and system prompt
# The Agent instance handles LLM interactions and tool invocation
# Note: While tools are registered, the handler calls them directly for deterministic routing
logger.info(
    f"Initializing Supervisor Agent with tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in _tools]}")
supervisor_agent = Agent(
    model=model,
    name="supervisor_agent",
    system_prompt=_system_prompt,
    tools=_tools,
    callback_handler=None,  # No custom callback handler - using direct tool invocation
    conversation_manager=conversation_manager  # Enable session context awareness
)

logger.info("Supervisor Agent initialization complete")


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
            app.logger.warning("Langfuse client not available for: %s", name)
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
            "Starting Langfuse span: %s trace_id=%s session_id=%s user_id=%s",
            name,
            trace_id_lower,
            session_id,
            user_id,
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
        app.logger.info("Langfuse span started: %s span_id=%s trace_id=%s",
                        name, getattr(span, "id", "unknown"), trace_id_lower)

        # Import propagate_attributes for user tracking
        # Reference: https://langfuse.com/docs/observability/features/users
        try:
            from langfuse import propagate_attributes
        except ImportError:
            propagate_attributes = None
            app.logger.warning(
                "propagate_attributes not available, user_id will not be propagated to child observations")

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
                    "Updating Langfuse trace with session_id (trace_id=%s, session_id=%s)",
                    trace_id_lower[:30],
                    str(session_id)[:30],
                )

            if user_id:
                # Langfuse requires string, max 200 chars
                trace_updates["user_id"] = str(user_id)
                app.logger.debug(
                    "Updating Langfuse trace with user_id (trace_id=%s, user_id=%s)",
                    trace_id_lower[:30],
                    str(user_id)[:30],
                )

            if trace_input:
                trace_updates["input"] = trace_input
                app.logger.debug(
                    "Updating Langfuse trace with input (trace_id=%s)", trace_id_lower[:30])

            # Update trace with all attributes at once
            if trace_updates:
                span.update_trace(**trace_updates)
                app.logger.debug(
                    "Successfully updated Langfuse trace with: %s", list(trace_updates.keys()))
            else:
                app.logger.debug("No trace updates to apply")

        except Exception as update_err:
            app.logger.warning(
                "Failed to update Langfuse trace: %s", update_err, exc_info=True)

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
        app.logger.info("Langfuse span yielded: %s", name)

    except Exception as e:
        app.logger.error("Failed to create Langfuse span: %s",
                         e, exc_info=True)
        yield None
    finally:
        # Exit the context manager (which handles ending the span) and flush
        # The context manager's __exit__ will properly close the span
        if observation_cm:
            try:
                observation_cm.__exit__(None, None, None)
                app.logger.info("Langfuse span ended: %s", name)
                langfuse_client.flush()
                app.logger.info("Langfuse flushed: %s", name)
            except Exception as e:
                app.logger.error(
                    "Failed to exit/flush Langfuse span: %s", e, exc_info=True)


def _update_trace_output(obs: Any, result: Dict[str, Any], request_id: str) -> None:
    """
    Update Langfuse trace with the final output payload.

    Uses the actual result dictionary that gets yielded to the client,
    ensuring the trace output matches exactly what was returned.

    Reference: https://langfuse.com/faq/all/empty-trace-input-and-output

    Args:
        obs: Langfuse observation/span object (can be None)
        result: Final result dictionary to set as trace output
        request_id: Request ID for logging
    """
    if not obs:
        return

    try:
        # Use the actual result payload as trace output
        obs.update_trace(output=result)
        logger.debug(f"✅ Langfuse trace updated with output: id={request_id}")
    except Exception as output_err:
        logger.warning(f"⚠️  Failed to update trace output: {output_err}")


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

    try:
        logger.info(f"Request received: id={request_id}")

        # Handle string payload (JSON string format)
        if isinstance(payload, str):
            logger.debug(f"Parsing string payload: id={request_id}")
            payload = json.loads(payload)

        # Handle AWS SDK format: {"input": {...}} or direct format: {...}
        # AWS SDK may wrap the actual payload in an "input" field
        if isinstance(payload, dict) and "input" in payload:
            logger.debug(
                f"Extracting payload from SDK wrapper: id={request_id}")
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
            logger.warning(
                "Trace header missing; auto-generated trace_id for Langfuse correlation: %s",
                trace_id,
            )
        else:
            logger.info(
                f"✅ [DEBUG] Found trace_id from header: {trace_id[:30]}...")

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
            logger.info(
                f"✅ [DEBUG] Found session_id from header: {session_id[:30]}... (length: {len(session_id)})")
        else:
            logger.warning(
                "⚠️  [DEBUG] Session header not found, session_id will be None (each invocation will be a new session)")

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
            logger.error("JWT validation failed: %s",
                         str(auth_err), exc_info=True)
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": f"Unauthorized: {str(auth_err)}",
            }
            return

        custom_userid = (
            headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-userid")
        )
        if not custom_userid:
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Bad Request: X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid header is required",
            }
            return

        # Validate header against oid (security check - frontend sends oid in header)
        if str(custom_userid) != token_oid:
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Unauthorized: Custom-Userid does not match JWT user",
            }
            return

        # Role is taken from the custom header (required).
        custom_role = (
            headers.get("X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role")
            or headers.get("x-amzn-bedrock-agentcore-runtime-custom-role")
        )
        if not custom_role:
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Bad Request: X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role header is required",
            }
            return
        active_role = str(custom_role)

        # Source of truth from JWT
        # Use email for internal user tracking (Langfuse, logging, etc.) - frontend still sends oid for validation
        user_id = token_email
        user_groups = token_groups

        has_access, reason = _validate_role_access(user_groups, active_role)
        if not has_access:
            yield {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": f"Access Denied: {reason}",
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
                f"Request validation failed: id={request_id}, reason=missing_parameters")
            logger.info(
                f"Request completed: id={request_id}, path=error, duration={total_duration:.2f}s")
            yield result
            return

        # All requests (including greetings) now go through Supervisor Agent
        # Removed greeting path - Supervisor Agent handles all Non-FAQ requests
        yield _emit_pipeline_progress("guardrails", "skipped", request_id=request_id, session_id=session_id, message="Guardrails validation skipped - not yet implemented")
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
                    # Update trace output with actual result
                    _update_trace_output(obs, result, request_id)
                    yield result
                else:
                    # Extract SQL query and results from FAQ Lambda response
                    sql_query = faq_result.get("sql_query", "")
                    results = faq_result.get("results", [])
                    row_count = len(results)
                    query_length = len(sql_query)
                    logger.info(
                        "[PERF] FAQ Lambda complete - id=%s, rows=%d, query_length=%d, faq_lambda_time=%.3fs",
                        request_id, row_count, query_length, faq_time
                    )

                    # Stage 4: SQL - SQL query retrieved successfully (fast - DynamoDB fetch completed quickly)
                    yield _emit_pipeline_progress("sql", "completed", query=sql_query, message="Pre-configured SQL query retrieved from FAQ")

                    # Stage 5: Execution - Execution happened during Lambda (slower - Redshift query execution)
                    yield _emit_pipeline_progress("execution", "in_progress", message="Executing query on Redshift")

                    # Execution already completed in Lambda, so we acknowledge completion
                    yield _emit_pipeline_progress("execution", "completed", rows=row_count, message=f"Query executed successfully, returned {row_count} rows")

                    # Step 2b: Generate visualization if we have data and visualization tool is available
                    # Visualization agent generates Recharts-compatible charts, KPIs, and insights
                    if results and visualization_agent_tool:
                        # Stage 6: Results - Start visualization generation
                        yield _emit_pipeline_progress("results", "in_progress", message="Generating visualization")
                        try:
                            viz_start = time.time()
                            logger.info(
                                "[PERF] FAQ path - Generating visualization - id=%s, rows=%d", request_id, row_count)

                            # Call visualization agent tool with SQL query and results
                            # The viz agent analyzes the data and generates Recharts-compatible visualizations
                            # Metadata includes question_id and source path for context
                            metadata = {"question_id": question_id,
                                        "source": "faq_path"}

                            with _child_span(faq_path_span, "Visualization Agent", span_type="tool") as viz_tool_span:
                                if viz_tool_span:
                                    viz_tool_span.update(
                                        input={
                                            "sql_query_length": len(sql_query),
                                            "result_count": len(results),
                                            "metadata": metadata
                                        }
                                    )

                                # Pass parent span to tool so it can create child spans for flowchart
                                viz_response_str = visualization_agent_tool(
                                    sql_query=sql_query,
                                    results=results,
                                    metadata=metadata,
                                    parent_span=viz_tool_span
                                )

                                viz_duration = time.time() - viz_start
                                logger.info(
                                    "[PERF] Visualization generated - id=%s, duration=%.3fs", request_id, viz_duration)

                                if viz_tool_span:
                                    viz_tool_span.update(
                                        output={
                                            "response_length": len(viz_response_str) if viz_response_str else 0,
                                            "has_visualization": "visualization" in (viz_response_str or ""),
                                            "duration_seconds": viz_duration
                                        }
                                    )

                            # Validate visualization agent response before parsing
                            # Response must be a JSON string for parsing
                            if not viz_response_str or not isinstance(viz_response_str, str):
                                logger.error(
                                    f"Visualization agent returned invalid response: type={type(viz_response_str)}, value={viz_response_str}")
                                raise ValueError(
                                    f"Visualization agent returned empty or invalid response: {type(viz_response_str)}")

                            # Parse visualization response JSON
                            # Also contains _agent_metrics field with Strands agent metrics
                            agent_metrics_collected = {}  # Collect metrics from all agents
                            try:
                                viz_response = json.loads(viz_response_str)

                                # Extract viz agent metrics if present
                                viz_metrics = _extract_agent_metrics_from_response(
                                    viz_response)
                                if viz_metrics:
                                    agent_metrics_collected["viz"] = viz_metrics
                                    # Remove from viz_response to keep it clean
                                    viz_response.pop("_agent_metrics", None)

                                # Validate that viz_response is a dict
                                if not isinstance(viz_response, dict):
                                    logger.error(
                                        f"Visualization response is not a dict: type={type(viz_response)}, value={viz_response}")
                                    raise ValueError(
                                        f"Expected dict, got {type(viz_response).__name__}")

                                # Extract visualization object from response
                                # The viz agent returns: {visualization: {...}} (minimal format)
                                # Handle None case: if visualization key is missing or None, default to empty dict
                                viz_obj = viz_response.get(
                                    "visualization", {}) or {}

                                # Enrich visualization metadata with row counts (even for error responses)
                                # Only add metadata if viz_obj is a dict (defensive check)
                                if isinstance(viz_obj, dict):
                                    viz_metadata = viz_obj.setdefault(
                                        "metadata", {})
                                    viz_metadata.setdefault(
                                        "total_rows", row_count)
                                    viz_metadata.setdefault(
                                        "visualization_rows", len(results))

                                # Stage 6: Results - Visualization generation completed
                                yield _emit_pipeline_progress("results", "completed", message="Visualization generated successfully")

                                # Build final response
                                # Client receives: {type, query, data, visualization}
                                result = {
                                    "event_type": "final_response",
                                    "query": viz_response.get("query", sql_query),
                                    "data": results,
                                    "visualization": viz_obj
                                }
                                # Include all collected agent metrics
                                if agent_metrics_collected:
                                    result["agent_metrics"] = agent_metrics_collected
                                    # Add combined/accumulated metrics
                                    result["agent_metrics_combined"] = _combine_agent_metrics(
                                        agent_metrics_collected)

                                # Update trace output with actual result
                                _update_trace_output(obs, result, request_id)
                                yield result
                            except (json.JSONDecodeError, ValueError, TypeError) as e:
                                logger.error(
                                    f"Failed to parse visualization response: id={request_id}, error={str(e)}, response_type={type(viz_response_str)}, response_content={str(viz_response_str) if viz_response_str else 'None'}")
                                # Results stage error - visualization parsing failed
                                yield _emit_pipeline_progress("results", "error", error=f"Failed to parse visualization response: {str(e)}")
                                # Fallback to basic response
                                result = {
                                    "event_type": "final_response",
                                    "query": sql_query,
                                    "data": results
                                }
                                # Update trace output with actual result
                                _update_trace_output(obs, result, request_id)
                                yield result
                        except Exception as e:
                            logger.error(
                                f"Visualization generation failed: id={request_id}, error={str(e)}", exc_info=True)
                            # Results stage error - visualization generation failed
                            yield _emit_pipeline_progress("results", "error", error=f"Visualization generation failed: {str(e)}")
                            # Fallback to basic response without visualization
                            result = {
                                "event_type": "final_response",
                                "query": sql_query,
                                "data": results
                            }
                            # Update trace output with actual result
                            _update_trace_output(obs, result, request_id)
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

                        result = {
                            "event_type": "final_response",
                            "query": sql_query,
                            "data": results
                        }
                        # Update trace output with actual result
                        _update_trace_output(obs, result, request_id)
                        yield result

                # Note: All result paths now yield immediately after building result
                # This final section should only be reached if no result was yielded yet
                # (which shouldn't happen in normal flow, but kept as safety net)
                if 'result' in locals() and result:
                    # Return as dict (BedrockAgentCoreApp will handle JSON encoding)
                    response_size = len(json.dumps(result))
                    total_duration = time.time() - request_start
                    logger.info(
                        "[PERF] FAQ path complete - id=%s, total_time=%.3fs, faq_lambda_time=%.3fs, "
                        "viz_time=%.3fs, response_size=%d bytes",
                        request_id, total_duration, faq_time,
                        viz_duration if 'viz_duration' in locals() else 0, response_size
                    )
                    # Ensure result has type field if not already present
                    if "type" not in result:
                        result["type"] = "final_response"
                    yield result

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

                        # Validate Supervisor Agent is available
                        if not supervisor_agent:
                            logger.error(
                                f"Supervisor Agent not available: id={request_id}")
                            yield _emit_pipeline_progress("supervisor", "error", error="Supervisor Agent not available")
                            result = {
                                "event_type": "final_response",
                                "query": None,
                                "data": [],
                                "error": "Supervisor Agent not available"
                            }
                            total_duration = time.time() - request_start
                            logger.info(
                                f"Request completed: id={request_id}, path=non-faq, duration={total_duration:.2f}s, status=error")
                            _update_trace_output(obs, result, request_id)
                            yield result
                            return

                        # Stage: Supervisor - Invoke Supervisor Agent LLM for orchestration
                        yield _emit_pipeline_progress("supervisor", "in_progress", message="Supervisor Agent orchestrating specialized agents")

                        supervisor_start = time.time()
                        logger.info(
                            "[PERF] Non-FAQ path - Invoking Supervisor Agent LLM - id=%s, question_length=%d", request_id, len(question))

                        # Build context message for Supervisor Agent with structured role information
                        # This ensures the LLM can reliably extract the role for metadata_agent_tool
                        if active_role:
                            context_message = f"""User Question: {question}

Context Information:
- User Role: {active_role}

IMPORTANT: When calling metadata_agent_tool, you MUST pass instructions_type="{active_role}" as a parameter.
Example: metadata_agent_tool(question="{question}", instructions_type="{active_role}")
"""
                        else:
                            context_message = question

                        # Wrap Supervisor Agent invocation with timing span
                        with _child_span(nonfaq_path_span, "Supervisor Agent LLM", span_type="llm",
                                         input={"question": question[:100], "role": active_role}) as supervisor_llm_span:
                            try:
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
                                stream_completed_successfully = False  # Track if stream completed with end_turn
                                # Track if we received text from deltas (to avoid double accumulation from final_message)
                                text_received_from_deltas = False
                                # Track clean text from supervisor_message event (preferred over accumulated_text)
                                supervisor_message_text = None

                                # Text batching buffer for reducing event count (Hybrid Approach)
                                text_batch_buffer = ""
                                last_batch_time = None
                                BATCH_CHAR_THRESHOLD = 20  # Send batch every 20 characters (reduced from 100 for faster streaming)
                                BATCH_TIME_THRESHOLD_MS = 50  # Send batch every 50ms (reduced from 200ms for faster streaming)
                                IMMEDIATE_SEND_THRESHOLD = 10  # Send small deltas immediately (< 10 chars) for real-time streaming
                                previous_delta = ""  # Track previous delta to detect consecutive duplicates from SDK

                                # Process streaming events
                                tool_request_sequence = 0
                                try:
                                    async for event in stream:
                                        try:
                                            chunk_count += 1

                                            # Convert event to JSON-serializable format with industry-standard structure
                                            converted_event = _convert_event_to_json(
                                                event, request_id, session_id, len(accumulated_text))

                                            # Track clean text from supervisor_message event (preferred source for final_response)
                                            # This captures the clean, non-duplicated text from the SDK's message event
                                            if converted_event and converted_event.get("event_type") == "supervisor_message":
                                                # Flush any remaining text batch BEFORE yielding supervisor_message
                                                # This ensures all deltas are sent before the final message
                                                if text_batch_buffer:
                                                    logger.debug(
                                                        "[STREAM] Flushing buffer before supervisor_message - id=%s, buffer_size=%d",
                                                        request_id, len(text_batch_buffer)
                                                    )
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
                                                    last_batch_time = time.time()
                                                
                                                message_data = converted_event.get("data", {})
                                                if isinstance(message_data, dict) and "content" in message_data:
                                                    content_blocks = message_data.get("content", [])
                                                    clean_text_parts = []
                                                    for block in content_blocks:
                                                        if isinstance(block, dict) and "text" in block:
                                                            clean_text_parts.append(block["text"])
                                                    if clean_text_parts:
                                                        supervisor_message_text = "\n".join(clean_text_parts)
                                                        logger.debug(
                                                            "[STREAM] Captured clean text from supervisor_message - id=%s, length=%d",
                                                            request_id, len(supervisor_message_text)
                                                        )
                                            # Also check if event itself is a message event (direct format)
                                            elif isinstance(event, dict) and "message" in event:
                                                message_data = event.get("message", {})
                                                if isinstance(message_data, dict) and "content" in message_data:
                                                    content_blocks = message_data.get("content", [])
                                                    clean_text_parts = []
                                                    for block in content_blocks:
                                                        if isinstance(block, dict) and "text" in block:
                                                            clean_text_parts.append(block["text"])
                                                    if clean_text_parts:
                                                        supervisor_message_text = "\n".join(clean_text_parts)
                                                        logger.debug(
                                                            "[STREAM] Captured clean text from message event - id=%s, length=%d",
                                                            request_id, len(supervisor_message_text)
                                                        )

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

                                                # Extract text from final message ONLY if we haven't received it from deltas
                                                # This prevents double accumulation (text from deltas + text from final_message)
                                                if final_message and not text_received_from_deltas:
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
                                                                accumulated_text += text_content

                                                # Yield converted AgentResult event
                                                if converted_event:
                                                    yield converted_event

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
                                                        text_received_from_deltas = True  # Mark that we received text from deltas
                                                        
                                                        # Hybrid Approach: Send small deltas immediately for real-time streaming
                                                        delta_length = len(deduplicated_delta)
                                                        
                                                        if delta_length < IMMEDIATE_SEND_THRESHOLD:
                                                            # Small delta - send immediately for real-time streaming
                                                            logger.debug(
                                                                "[STREAM] Sending small delta immediately - id=%s, delta_length=%d, delta_preview=%s",
                                                                request_id, delta_length, deduplicated_delta[:50]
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
                                                            # Reset batch timer since we just sent
                                                            last_batch_time = time.time()
                                                        else:
                                                            # Larger delta - add to buffer for batching
                                                            text_batch_buffer += deduplicated_delta
                                                            logger.debug(
                                                                "[STREAM] Text delta added to batch buffer - id=%s, delta_length=%d, batch_buffer=%d, total_length=%d",
                                                                request_id, delta_length, len(text_batch_buffer), len(accumulated_text)
                                                            )

                                                    logger.debug(
                                                        "[STREAM] Text delta processed - id=%s, delta_length=%d, total_length=%d, batch_buffer=%d",
                                                        request_id, len(delta_text) if delta_text else 0, len(
                                                            accumulated_text), len(text_batch_buffer)
                                                    )

                                                # Check if we should flush the batch (for larger deltas)
                                                if text_batch_buffer:
                                                    current_time = time.time()
                                                    should_flush = False

                                                    # Flush if buffer exceeds character threshold
                                                    if len(text_batch_buffer) >= BATCH_CHAR_THRESHOLD:
                                                        should_flush = True
                                                        logger.debug(
                                                            "[STREAM] Flushing text batch - character threshold reached: id=%s, batch_size=%d",
                                                            request_id, len(
                                                                text_batch_buffer)
                                                        )

                                                    # Flush if time threshold exceeded
                                                    elif last_batch_time is not None:
                                                        time_since_last_batch = (
                                                            current_time - last_batch_time) * 1000
                                                        if time_since_last_batch >= BATCH_TIME_THRESHOLD_MS:
                                                            should_flush = True
                                                            logger.debug(
                                                                "[STREAM] Flushing text batch - time threshold reached: id=%s, batch_size=%d, time_ms=%.1f",
                                                                request_id, len(
                                                                    text_batch_buffer), time_since_last_batch
                                                            )

                                                    # Initialize last_batch_time on first delta
                                                    if last_batch_time is None:
                                                        last_batch_time = current_time

                                                    # Flush batch if threshold reached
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

                                                # Yield converted supervisor tool request event
                                                if converted_event:
                                                    yield converted_event

                                                # Emit tool execution start event
                                                yield {
                                                    "event_type": "tool_execution_start",
                                                    "source": "tool",
                                                    "tool_name": tool_name,
                                                    "timestamp": int(time.time() * 1000),
                                                    "data": {
                                                        "tool_use_id": tool_use_id,
                                                        "execution_id": f"exec_{tool_use_id}",
                                                        "input": current_tool_use.get("input", {}) if isinstance(current_tool_use, dict) else getattr(current_tool_use, 'input', {})
                                                    },
                                                    "metadata": {
                                                        "request_id": request_id,
                                                        "session_id": session_id or request_id,
                                                        "parent_tool_use_id": tool_use_id
                                                    }
                                                }

                                            # Handle dict events that might contain final message or text deltas
                                            elif isinstance(event, dict):
                                                # Check if converted event is a text delta that needs batching
                                                if converted_event and converted_event.get("event_type") == "supervisor_text_delta":
                                                    delta_text = converted_event.get(
                                                        "data", {}).get("delta", "")
                                                    if delta_text:
                                                        # Only accumulate if we haven't already accumulated this delta from TextStreamEvent
                                                        # TextStreamEvent and converted event might represent the same delta
                                                        # Also check if this delta is identical to previous (SDK sends duplicates)
                                                        if not text_received_from_deltas and delta_text != previous_delta:
                                                            accumulated_text += delta_text
                                                            text_batch_buffer += delta_text
                                                            previous_delta = delta_text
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

                                                    # Flush buffer before supervisor_message_stop or supervisor_content_block_stop
                                                    if converted_event:
                                                        event_type = converted_event.get("event_type")
                                                        if event_type in ("supervisor_message_stop", "supervisor_content_block_stop"):
                                                            if text_batch_buffer:
                                                                logger.debug(
                                                                    "[STREAM] Flushing buffer before %s - id=%s, buffer_size=%d",
                                                                    event_type, request_id, len(text_batch_buffer)
                                                                )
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
                                                                last_batch_time = time.time()
                                                    
                                                    # Yield converted event (if not filtered and not a text delta)
                                                    if converted_event and converted_event.get("event_type") != "supervisor_text_delta":
                                                        yield converted_event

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

                                                # Yield converted event
                                                if converted_event:
                                                    yield converted_event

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

                                                # Only extract text from final_message if we haven't received it from deltas
                                                # This prevents double accumulation (text from deltas + text from ModelStopReason final_message)
                                                if content and not text_received_from_deltas:
                                                    for content_block in content:
                                                        if isinstance(content_block, dict):
                                                            if "text" in content_block:
                                                                text_content = content_block["text"]
                                                                if text_content:
                                                                    accumulated_text += text_content
                                                                    text_received_from_deltas = True
                                                            elif "toolUse" in content_block:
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
                                                                                    "query": extracted_query,
                                                                                    # Limit for event size
                                                                                    "data": extracted_data[:10] if extracted_data else [],
                                                                                    "data_row_count": len(extracted_data) if extracted_data else 0,
                                                                                    "visualization": extracted_viz if extracted_viz else None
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
                                                                        yield _emit_pipeline_progress("execution", "completed", request_id=request_id, session_id=session_id, rows=len(extracted_data), message=f"Query executed, returned {len(extracted_data)} rows")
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

                                                        # Emit progress based on tool name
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
                                                # Yield converted event if available (handles unknown types)
                                                if converted_event:
                                                    yield converted_event

                                        except (GeneratorExit, asyncio.CancelledError) as cancel_error:
                                            # Client disconnected - stop processing this request
                                            cancellation_duration = int(
                                                (time.time() - request_start) * 1000)
                                            logger.info(
                                                f"Request cancelled by user: id={request_id}, "
                                                f"error={type(cancel_error).__name__}, chunks_processed={chunk_count}, "
                                                f"duration={cancellation_duration}ms, session_id={session_id or request_id}"
                                            )

                                            # Flush any remaining text batch before stopping
                                            if text_batch_buffer:
                                                try:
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
                                                except:
                                                    # Client already disconnected, ignore
                                                    pass

                                            # Emit cancellation event (if client still connected)
                                            try:
                                                yield {
                                                    "event_type": "generation_cancelled",
                                                    "source": "orchestrator",
                                                    "timestamp": int(time.time() * 1000),
                                                    "data": {
                                                        "message": "Generation stopped by user",
                                                        "request_id": request_id
                                                    },
                                                    "metadata": {
                                                        "request_id": request_id,
                                                        "session_id": session_id or request_id,
                                                        "status": "cancelled",
                                                        "chunks_processed": chunk_count,
                                                        "duration_ms": cancellation_duration
                                                    }
                                                }
                                            except:
                                                # Client already disconnected, ignore
                                                pass

                                            # Break the loop - stops consuming more events
                                            # This is the KEY action that stops generation
                                            # Session remains alive - conversation history preserved
                                            break

                                        except BrokenPipeError as pipe_error:
                                            # Connection broken (alternative cancellation signal)
                                            cancellation_duration = int(
                                                (time.time() - request_start) * 1000)
                                            logger.info(
                                                f"Connection broken: id={request_id}, "
                                                f"chunks_processed={chunk_count}, duration={cancellation_duration}ms"
                                            )

                                            # Flush any remaining text batch
                                            if text_batch_buffer:
                                                try:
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
                                                except:
                                                    pass

                                            # Break the loop
                                            break

                                        except Exception as event_error:
                                            logger.error(
                                                f"Error processing streaming event: id={request_id}, error={event_error}",
                                                exc_info=True
                                            )
                                            # Continue processing other events
                                            continue

                                except (GeneratorExit, asyncio.CancelledError) as stream_cancel_error:
                                    # Stream-level cancellation (caught at async for level)
                                    cancellation_duration = int(
                                        (time.time() - request_start) * 1000)
                                    logger.info(
                                        f"Stream cancelled at loop level: id={request_id}, "
                                        f"error={type(stream_cancel_error).__name__}, "
                                        f"chunks_processed={chunk_count}, duration={cancellation_duration}ms"
                                    )

                                    # Flush any remaining text batch
                                    if text_batch_buffer:
                                        try:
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
                                        except:
                                            pass

                                    # Emit cancellation event
                                    try:
                                        yield {
                                            "event_type": "generation_cancelled",
                                            "source": "orchestrator",
                                            "timestamp": int(time.time() * 1000),
                                            "data": {
                                                "message": "Generation stopped by user",
                                                "request_id": request_id
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "status": "cancelled",
                                                "chunks_processed": chunk_count,
                                                "duration_ms": cancellation_duration
                                            }
                                        }
                                    except:
                                        pass

                                    # Session remains alive - conversation history preserved
                                    # Exit the streaming section gracefully
                                    # Next request with same session_id will continue conversation

                                except BrokenPipeError as stream_pipe_error:
                                    # Connection broken at stream level
                                    cancellation_duration = int(
                                        (time.time() - request_start) * 1000)
                                    logger.info(
                                        f"Connection broken at stream level: id={request_id}, "
                                        f"chunks_processed={chunk_count}, duration={cancellation_duration}ms"
                                    )

                                    # Flush any remaining text batch
                                    if text_batch_buffer:
                                        try:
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
                                        except:
                                            pass

                                    # Session remains alive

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
                                        _update_trace_output(
                                            obs, result, request_id)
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

                                # Parse Supervisor Agent response from multiple sources
                                # Priority: 1) supervisor_message_text (clean), 2) accumulated_text (with deduplication), 3) final_message.content, 4) tool results
                                try:
                                    # PRIMARY SOURCE: Use clean text from supervisor_message event if available (best quality)
                                    if supervisor_message_text:
                                        response_text = supervisor_message_text.strip()
                                        logger.debug(
                                            "[STREAM] Using clean text from supervisor_message - id=%s, length=%d",
                                            request_id, len(response_text)
                                        )
                                    else:
                                        # FALLBACK: Use accumulated_text from streaming (may have duplicates)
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
                                                # IMPROVED: Use deduplicated text if it's shorter (any reduction indicates duplicates)
                                                # Lowered threshold from 0.7 to 0.95 to catch more duplicates
                                                if len(deduplicated_text) < len(response_text) * 0.95:
                                                    response_text = deduplicated_text
                                                    logger.debug(
                                                        "[STREAM] Applied deduplication to accumulated_text - id=%s, original_len=%d, dedup_len=%d",
                                                        request_id, len(accumulated_text), len(response_text)
                                                    )

                                    # Fallback 1: If empty, try extracting from final_message (only if we didn't get deltas)
                                    if not response_text and final_message and not text_received_from_deltas:
                                        if hasattr(final_message, 'content'):
                                            clean_text_parts = []
                                            for content_block in final_message.content:
                                                if "text" in content_block:
                                                    text_content = content_block["text"]
                                                    if text_content:
                                                        clean_text_parts.append(text_content)
                                            if clean_text_parts:
                                                response_text = "\n".join(clean_text_parts).strip()
                                                # Also update supervisor_message_text if not already set
                                                if not supervisor_message_text:
                                                    supervisor_message_text = response_text
                                        elif isinstance(final_message, dict) and "content" in final_message:
                                            clean_text_parts = []
                                            for content_block in final_message.get("content", []):
                                                if isinstance(content_block, dict) and "text" in content_block:
                                                    clean_text_parts.append(content_block["text"])
                                            if clean_text_parts:
                                                response_text = "\n".join(clean_text_parts).strip()
                                                # Also update supervisor_message_text if not already set
                                                if not supervisor_message_text:
                                                    supervisor_message_text = response_text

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
                                    if isinstance(supervisor_result, dict):
                                        # Check if Supervisor returned structured response
                                        if "query" in supervisor_result or "data" in supervisor_result or "visualization" in supervisor_result:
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

                                            # Create final response with industry-standard format
                                            result = {
                                                "event_type": "final_response",
                                                "source": "orchestrator",
                                                "timestamp": int(time.time() * 1000),
                                                "data": {
                                                    "query": supervisor_result.get("query") or extracted_query,
                                                    "data": supervisor_result.get("data", []) or extracted_data,
                                                    "visualization": supervisor_result.get("visualization", {}) or extracted_viz,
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
                                                "[PERF] Non-FAQ path complete - id=%s, supervisor_time=%.3fs, total_time=%.3fs",
                                                request_id, supervisor_duration, total_duration
                                            )

                                            _update_trace_output(
                                                obs, result, request_id)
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
                                                        "visualization": parsed_json.get("visualization", {}) or extracted_viz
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
                                                "visualization": extracted_viz
                                            },
                                            "metadata": {
                                                "request_id": request_id,
                                                "session_id": session_id or request_id,
                                                "total_duration_ms": int(total_duration * 1000),
                                                "status": "success"
                                            }
                                        }
                                        yield _emit_pipeline_progress("supervisor", "completed", request_id=request_id, session_id=session_id, message="Supervisor Agent completed with tool results")
                                        _update_trace_output(
                                            obs, result, request_id)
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
                                    else:
                                        logger.warning(
                                            f"Supervisor Agent returned empty or unrecognized response: id={request_id}, response_length={len(response_text) if response_text else 0}")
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
                                    _update_trace_output(
                                        obs, result, request_id)
                                    yield result
                                    return

                                except Exception as parse_error:
                                    logger.error(
                                        f"Failed to parse Supervisor Agent response: id={request_id}, error={str(parse_error)}", exc_info=True)
                                    total_duration = time.time() - request_start
                                    yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=f"Failed to parse Supervisor response: {str(parse_error)}")
                                    result = {
                                        "event_type": "final_response",
                                        "source": "orchestrator",
                                        "timestamp": int(time.time() * 1000),
                                        "data": {
                                            "query": None,
                                            "data": [],
                                            "error": f"Failed to parse Supervisor Agent response: {str(parse_error)}"
                                        },
                                        "metadata": {
                                            "request_id": request_id,
                                            "session_id": session_id or request_id,
                                            "total_duration_ms": int(total_duration * 1000),
                                            "status": "error"
                                        }
                                    }
                                    _update_trace_output(
                                        obs, result, request_id)
                                    yield result
                                    return

                            except Exception as supervisor_error:
                                # Supervisor Agent invocation failed
                                supervisor_duration = time.time() - supervisor_start
                                total_duration = time.time() - request_start
                                logger.error(
                                    f"Supervisor Agent invocation failed: id={request_id}, error={str(supervisor_error)}", exc_info=True)
                                yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=f"Supervisor Agent failed: {str(supervisor_error)}")
                                result = {
                                    "event_type": "final_response",
                                    "source": "orchestrator",
                                    "timestamp": int(time.time() * 1000),
                                    "data": {
                                        "query": None,
                                        "data": [],
                                        "error": f"Supervisor Agent invocation failed: {str(supervisor_error)}"
                                    },
                                    "metadata": {
                                        "request_id": request_id,
                                        "session_id": session_id or request_id,
                                        "total_duration_ms": int(total_duration * 1000),
                                        "status": "error"
                                    }
                                }
                                _update_trace_output(obs, result, request_id)
                                yield result
                                return

                except Exception as nonfaq_error:
                    # Catch any unexpected errors in the Non-FAQ path
                    total_duration = time.time() - request_start
                    logger.error(
                        f"Unexpected error in Non-FAQ path: id={request_id}, error={str(nonfaq_error)}", exc_info=True)
                    yield _emit_pipeline_progress("supervisor", "error", request_id=request_id, session_id=session_id, error=f"Unexpected error: {str(nonfaq_error)}")
                    result = {
                        "event_type": "final_response",
                        "source": "orchestrator",
                        "timestamp": int(time.time() * 1000),
                        "data": {
                            "query": None,
                            "data": [],
                            "error": f"Unexpected error in Non-FAQ path: {str(nonfaq_error)}"
                        },
                        "metadata": {
                            "request_id": request_id,
                            "session_id": session_id or request_id,
                            "total_duration_ms": int(total_duration * 1000),
                            "status": "error"
                        }
                    }
                    _update_trace_output(obs, result, request_id)
                    yield result

        # Note: Guardrails validation failure is already handled above with streaming events
        # This else block should not be reached if validation is done correctly above
        else:
            logger.error(
                f"Request validation failed: id={request_id}, reason=missing_parameters")
            result = {
                "event_type": "final_response",
                "query": None,
                "data": [],
                "error": "Either question_id or question must be provided"
            }

            total_duration = time.time() - request_start
            logger.info(
                f"Request completed: id={request_id}, path=error, duration={total_duration:.2f}s")

            # Note: Error case occurs before Langfuse context manager is entered,
            # so we cannot update the trace here. Trace will be created when the context manager is entered for valid paths.

            yield result

    except (GeneratorExit, asyncio.CancelledError, BrokenPipeError) as cancel_error:
        # Request-level cancellation (client disconnected before or after stream processing)
        cancellation_duration = int(
            (time.time() - request_start) * 1000) if 'request_start' in locals() else 0
        logger.info(
            f"Request cancelled at handler level: id={request_id}, "
            f"error={type(cancel_error).__name__}, duration={cancellation_duration}ms"
        )

        # Session remains alive - do NOT call stop_runtime_session
        # Conversation history is preserved automatically
        # Next request with same session_id will continue conversation

        # Try to emit cancellation event (if possible)
        try:
            yield {
                "event_type": "generation_cancelled",
                "source": "orchestrator",
                "timestamp": int(time.time() * 1000),
                "data": {
                    "message": "Request cancelled by user",
                    "request_id": request_id
                },
                "metadata": {
                    "request_id": request_id,
                    "session_id": session_id if 'session_id' in locals() else request_id,
                    "status": "cancelled",
                    "duration_ms": cancellation_duration
                }
            }
        except:
            # Client already disconnected, ignore
            pass

        # Return gracefully - session remains alive
        return

    except Exception as e:
        total_duration = time.time() - request_start
        logger.error(
            f"Request failed: id={request_id}, duration={total_duration:.2f}s, error={str(e)}", exc_info=True)

        # Emit error event for top-level exception
        yield _emit_pipeline_progress("execution", "error", error=f"Supervisor agent error: {str(e)}")

        result = {
            "event_type": "final_response",
            "source": "orchestrator",
            "timestamp": int(time.time() * 1000),
            "data": {
                "query": None,
                "data": [],
                "error": f"Supervisor agent error: {str(e)}"
            },
            "metadata": {
                "request_id": request_id,
                "session_id": session_id or request_id if 'session_id' in locals() else None,
                "total_duration_ms": int((time.time() - request_start) * 1000) if 'request_start' in locals() else 0,
                "status": "error"
            }
        }

        # Note: Exception case occurs before Langfuse context manager is entered or outside it,
        # so we cannot update the trace here. Trace updates happen inside the context manager for successful paths.

        # Flush Langfuse traces before returning (critical for serverless/container environments)
        if langfuse_client:
            try:
                langfuse_client.flush()
                logger.info("Langfuse traces flushed successfully")
            except Exception as flush_err:
                logger.warning(f"Failed to flush Langfuse traces: {flush_err}")

        yield result


if __name__ == "__main__":
    # Run the BedrockAgentCoreApp server
    app.run()
