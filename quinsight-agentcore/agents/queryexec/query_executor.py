"""
Query Execution Core Module

This module orchestrates the complete query execution workflow from natural language
input to SQL execution on Amazon Redshift. It coordinates three main processing stages:
SQL generation, authorization, and execution.

Architecture Flow:
    1. SQL Generation: Uses QueryExec Agent instance to generate SQL from grounding payload
       - Agent instance created in tool.py with system prompts
       - Generates Redshift-compatible SQL with proper NULL handling and date logic
       
    2. Authorization: LLM-based semantic validation with Python safety checks
       - Python: Fast SELECT-only and dangerous keyword blocking
       - LLM: Comprehensive semantic validation via Claude
       - Validates tables (excluding CTEs), columns, intent, and business logic
       
    3. Execution: Executes authorized queries on Redshift via Lambda
       - Invokes query_exec_redshift_handler Lambda function
       - Returns structured results with columns, data, and metadata

Processing Workflow:
    1. Supervisor Agent calls query_exec_agent_tool with grounding payload
    2. Grounding payload normalized to metadata_context and execution_context
    3. SQL generated using Agent instance with enhanced message
    4. SQL validated using LLM semantic authorization
    5. If authorized, SQL executed on Redshift via Lambda
    6. Results formatted and returned to Supervisor

The module exports process_query() which is the main entry point called by tool.py
to handle the complete query execution workflow.

Author: PTG Team
Last Updated: 2025-12-04
"""

import time
import logging
import os
import json
from typing import Dict, Any

import boto3

from strands.models.bedrock import BedrockModel

from agents.queryexec.config import Config
from agents.queryexec.generate_sql import generate_sql
from agents.queryexec.authorize_sql import authorize_sql_hybrid
from contextlib import contextmanager

logger = logging.getLogger(__name__)


def _calculate_usage_and_cost(agent_metrics: Dict[str, Any], model_id: str) -> Dict[str, Any]:
    """
    Calculate usage_details and cost_details for Langfuse generation spans.
    
    Extracts token usage from Strands Agent metrics and calculates costs based on
    model pricing configuration. This enables Langfuse to track token usage and
    costs for LLM generations.
    
    Reference: https://langfuse.com/docs/observability/features/token-and-cost-tracking
    
    Args:
        agent_metrics: Metrics dictionary from Strands Agent with token information.
                       Expected structure: {"tokens": {"input": int, "output": int, "total": int}}
        model_id: Bedrock model ID for cost calculation (e.g., "us.meta.llama4-scout-17b-instruct-v1:0")
    
    Returns:
        Dictionary with 'usage_details' and 'cost_details' keys:
        {
            "usage_details": {"input": int, "output": int, "total": int},
            "cost_details": {"input": float, "output": float, "total": float} or None
        }
        Returns None for cost_details if calculation fails (Langfuse can infer if model is defined).
    """
    tokens = agent_metrics.get('tokens', {}) if agent_metrics else {}
    input_tokens = tokens.get('input', 0) or 0
    output_tokens = tokens.get('output', 0) or 0
    
    # Build usage_details as per Langfuse documentation
    usage_details = {
        "input": input_tokens,
        "output": output_tokens
    }
    # Add total if available, otherwise Langfuse will calculate it
    if tokens.get('total'):
        usage_details["total"] = tokens.get('total')
    
    # Calculate cost_details using model pricing
    cost_details = None
    try:
        from shared.model_config import get_bedrock_cost_per_token
        cost_config = get_bedrock_cost_per_token(model_id)
        input_cost = input_tokens * cost_config["input"]
        output_cost = output_tokens * cost_config["output"]
        
        cost_details = {
            "input": round(input_cost, 8),  # Round to 8 decimal places for precision
            "output": round(output_cost, 8)
        }
        # Add total cost
        total_cost = input_cost + output_cost
        cost_details["total"] = round(total_cost, 8)
    except Exception as e:
        logger.debug(f"Failed to calculate cost for model {model_id}: {e}. Langfuse may infer cost if model is defined.")
        # Continue without cost_details - Langfuse can infer it if model is defined in Langfuse
    
    return {
        "usage_details": usage_details,
        "cost_details": cost_details
    }


@contextmanager
def _child_span(parent_span, name: str, *, span_type: str = "span", **span_kwargs):
    """
    Safely create a Langfuse child span so we can build a hierarchy even if
    Langfuse is disabled or throws errors.
    """
    if not parent_span:
        yield None
        return

    try:
        if hasattr(parent_span, "start_observation"):
            span = parent_span.start_observation(
                name=name,
                as_type=span_type,
                **span_kwargs,
            )
        else:
            span = parent_span.start_span(name=name, **span_kwargs)
    except Exception as err:
        logger.warning("Failed to start child span %s: %s", name, err)
        span = None

    try:
        yield span
    finally:
        if span:
            try:
                span.end()
            except Exception as err:
                logger.warning("Failed to end child span %s: %s", name, err)

# Initialize Bedrock model (used by authorize_sql for LLM validation)
# Note: SQL generation now uses Agent instance (true "Agent as Tool" pattern)
sql_generation_model = BedrockModel(
    model_id=Config.BEDROCK_MODEL_ID
)

# Initialize Lambda client for query execution
# QueryExec now uses Lambda instead of direct Redshift connection
_lambda_client = None

def get_lambda_client():
    """Get or create Lambda client (lazy initialization)."""
    global _lambda_client
    if _lambda_client is None:
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client

def execute_query_via_lambda(sql_query: str, max_rows: int = 5000) -> Dict[str, Any]:
    """
    Execute SQL query via Lambda function (shared service for Redshift queries).
    
    Args:
        sql_query: SQL query string to execute
        max_rows: Maximum number of rows to return (default: 5000)
    
    Returns:
        Dictionary with status, rows_returned, columns, data, and optional error
    
    Raises:
        RuntimeError: If Lambda invocation fails or returns error
    """
    lambda_arn = os.environ.get('QUERY_EXEC_LAMBDA_ARN')
    if not lambda_arn:
        raise RuntimeError("QUERY_EXEC_LAMBDA_ARN environment variable not set")
    
    logger.info(f"Invoking QueryExec Lambda: {lambda_arn}")
    
    lambda_client = get_lambda_client()
    
    try:
        response = lambda_client.invoke(
            FunctionName=lambda_arn,
            InvocationType='RequestResponse',  # Synchronous invocation
            Payload=json.dumps({
                "sql_query": sql_query,
                "max_rows": max_rows
            })
        )
        
        # Parse Lambda response
        response_payload = json.loads(response['Payload'].read())
        
        if response_payload.get('status') == 'FAILED':
            error_msg = response_payload.get('error', 'Unknown error from Lambda')
            raise RuntimeError(f"Lambda execution failed: {error_msg}")
        
        return response_payload
        
    except Exception as e:
        logger.error(f"Lambda invocation failed: {str(e)}", exc_info=True)
        raise RuntimeError(f"Failed to invoke QueryExec Lambda: {str(e)}") from e


# ==================================================================
# Main Processing Function
# ==================================================================

async def process_query(payload: Dict[str, Any], parent_span: Any = None) -> Dict[str, Any]:
    """
    Process query end-to-end: generate → authorize → execute.
    
    Orchestrates the complete query execution pipeline:
    1. Generates SQL from natural language using QueryExec Agent instance
    2. Validates SQL using hybrid authorization (Python + LLM)
    3. Executes authorized queries on Redshift and formats results
    
    Args:
        payload: Dictionary containing:
            - user_question: Natural language question to convert to SQL
            - metadata_context: Dict with allowed_tables, semantic_context, etc.
            - execution_context: Dict with max_rows, timeout, request_id, etc.
            - prompts: Dict with validation prompts (loaded in tool.py)
    
    Returns:
        Dictionary containing structured response:
            - result: Dict with status, authorized, authorization_message, rows_returned
            - generated_sql: Dict with query string and tables_used list
            - query_results: Dict with columns, row_count, and data array
            - performance: Dict with timing metrics (sql_generation_ms, etc.)
            - audit_trail: Dict with tables_accessed, columns_accessed, request_id
    
    Raises:
        Returns error response structure (does not raise exceptions) with:
            - status: "FAILED" or "UNAUTHORIZED"
            - error: Error message if applicable
            - Empty query_results if query was not authorized or failed
    
    Example:
        >>> payload = {
        ...     "user_question": "Show me top 10 vendors by revenue",
        ...     "metadata_context": {
        ...         "allowed_tables": [{"table_name": "vendors", "columns": ["name", "revenue"]}]
        ...     },
        ...     "execution_context": {"max_rows": 10}
        ... }
        >>> result = await process_query(payload)
        >>> print(result["result"]["status"])
        "SUCCESS"
    """
    start_time = time.time()
    
    try:
        # Extract validation prompts from payload (loaded in tool.py for authorization)
        # Note: SQL generation prompts are handled by Agent instance internally
        prompts = payload.get("prompts", {})
        
        # Step 1: Generate SQL using QueryExec Agent instance (true "Agent as Tool" pattern)
        # The Agent instance is created in tool.py and handles LLM interaction internally
        user_question = payload.get("user_question", "")
        with _child_span(parent_span, "SQL Generation", span_type="generation") as sql_gen_span:
            if sql_gen_span:
                # Get model ID for token calculation
                try:
                    from shared.model_config import get_sql_generation_model
                    model_id = get_sql_generation_model()
                except Exception:
                    from agents.queryexec.config import Config
                    model_id = Config.BEDROCK_MODEL_ID
                
                sql_gen_span.update(
                    input={"user_question": user_question},  # User question for token calculation
                    metadata={"model": model_id}  # Model name for tokenizer
                )
            
            sql_gen_start = time.time()
            logger.info("[PERF] Step 1: Generating SQL using QueryExec Agent instance")
            sql_result = await generate_sql(payload, prompts=prompts)
            sql_gen_time = time.time() - sql_gen_start
            
            sql_query = sql_result["query"]
            tables_used = sql_result["tables_used"]
            agent_metrics = sql_result.get("agent_metrics", {})
            
            logger.info(
                "[PERF] SQL generation complete - sql_length=%d, tables_used=%d, time=%.3fs",
                len(sql_query), len(tables_used), sql_gen_time
            )
            
            if sql_gen_span:
                # Calculate usage and cost for Langfuse tracking
                # Reference: https://langfuse.com/docs/observability/features/token-and-cost-tracking
                try:
                    usage_cost = _calculate_usage_and_cost(agent_metrics, model_id)
                    
                    # Update span with usage and cost details
                    update_kwargs = {
                        "output": {"sql_query": sql_query},
                        "usage_details": usage_cost["usage_details"]
                    }
                    if usage_cost["cost_details"]:
                        update_kwargs["cost_details"] = usage_cost["cost_details"]
                    
                    sql_gen_span.update(**update_kwargs)
                    
                    # Also update metadata with Strands metrics for backward compatibility
                    span_metadata = {"duration_seconds": sql_gen_time}
                    if agent_metrics:
                        span_metadata.update({
                            "strands_total_duration": agent_metrics.get('total_duration', 0),
                            "strands_cycle_count": agent_metrics.get('cycle_count', 0),
                            "strands_tokens_total": agent_metrics.get('tokens', {}).get('total', 0),
                            "strands_tokens_input": agent_metrics.get('tokens', {}).get('input', 0),
                            "strands_tokens_output": agent_metrics.get('tokens', {}).get('output', 0),
                            "strands_latency_ms": agent_metrics.get('latency_ms', 0)
                        })
                    sql_gen_span.update(metadata=span_metadata)
                except Exception as update_err:
                    logger.warning(f"Failed to update Langfuse generation with usage/cost: {update_err}")
                    # Fallback to original update without usage/cost
                    span_metadata = {"duration_seconds": sql_gen_time}
                    if agent_metrics:
                        span_metadata.update({
                            "strands_total_duration": agent_metrics.get('total_duration', 0),
                            "strands_cycle_count": agent_metrics.get('cycle_count', 0),
                            "strands_tokens_total": agent_metrics.get('tokens', {}).get('total', 0),
                            "strands_tokens_input": agent_metrics.get('tokens', {}).get('input', 0),
                            "strands_tokens_output": agent_metrics.get('tokens', {}).get('output', 0),
                            "strands_latency_ms": agent_metrics.get('latency_ms', 0)
                        })
                    sql_gen_span.update(
                        output={"sql_query": sql_query},
                        metadata=span_metadata
                    )
        
        # Step 2: Authorize SQL (LLM semantic validation with Python safety checks)
        user_question = payload.get("user_question", "")
        with _child_span(parent_span, "SQL Authorization", span_type="generation") as auth_span:
            if auth_span:
                # Get model ID for token calculation
                try:
                    from shared.model_config import get_sql_authorization_model
                    model_id = get_sql_authorization_model()
                except Exception:
                    from agents.queryexec.config import Config
                    model_id = Config.BEDROCK_MODEL_ID
                
                auth_span.update(
                    input={"sql_query": sql_query, "user_question": user_question},  # Input for token calculation
                    metadata={"model": model_id}  # Model name for tokenizer
                )
            
            auth_start = time.time()
            logger.info("[PERF] Step 2: Authorizing SQL (Python safety + LLM semantic)")
            metadata_ctx = payload.get("metadata_context", {})
            execution_ctx = payload.get("execution_context", {})
            
            auth_result = await authorize_sql_hybrid(
                sql_query=sql_query,
                user_question=user_question,
                metadata_context=metadata_ctx,
                execution_context=execution_ctx,
                prompts=prompts
            )
            auth_time = time.time() - auth_start
            logger.info(
                "[PERF] SQL authorization complete - authorized=%s, time=%.3fs",
                auth_result["authorized"], auth_time
            )
            
            if auth_span:
                auth_span.update(
                    output={"authorization_message": auth_result.get("authorization_message", "")},  # Actual response for token calculation
                    metadata={"duration_seconds": auth_time}
                )
        
        authorized = auth_result["authorized"]
        auth_message = auth_result["authorization_message"]
        
        # Step 3: Execute SQL (if authorized)
        execution_error = None  # Store execution error message for response
        
        if authorized:
            # Execute query via Lambda (shared service for Redshift queries)
            with _child_span(parent_span, "Redshift Query Execution", span_type="tool",
                            input={"sql_query": sql_query, "max_rows": execution_ctx.get("max_rows", 5000)}) as redshift_span:
                try:
                    max_rows = execution_ctx.get("max_rows", 5000)
                    exec_start = time.time()
                    logger.info("[PERF] Step 3: Execute SQL (authorized=%s)", authorized)
                    logger.info("[PERF] Invoking QueryExec Lambda - max_rows=%d", max_rows)
                    
                    # Invoke Lambda to execute query
                    lambda_result = execute_query_via_lambda(sql_query, max_rows=max_rows)
                    
                    exec_time = time.time() - exec_start
                    logger.info(
                        "[PERF] Lambda invocation complete - exec_time=%.3fs",
                        exec_time
                    )
                    
                    # Extract results from Lambda response
                    status = lambda_result.get("status", "FAILED")
                    rows = lambda_result.get("data", [])
                    columns = lambda_result.get("columns", [])
                    row_count = lambda_result.get("rows_returned", 0)
                    
                    if status == "SUCCESS":
                        logger.info("Query executed successfully via Lambda, returned %d rows", row_count)
                        if redshift_span:
                            redshift_span.update(
                                output={
                                    "status": status,
                                    "rows_returned": row_count,
                                    "columns_count": len(columns),
                                    "duration_seconds": exec_time
                                }
                            )
                    else:
                        execution_error = lambda_result.get("error", "Unknown error from Lambda")
                        logger.error("Lambda execution failed: %s", execution_error)
                        status = "FAILED"
                        rows = []
                        columns = []
                        row_count = 0
                        if redshift_span:
                            redshift_span.update(
                                output={
                                    "status": status,
                                    "error": execution_error,
                                    "duration_seconds": exec_time
                                }
                            )
                
                except Exception as e:
                    # Lambda invocation or execution error
                    exec_time = time.time() - exec_start
                    execution_error = str(e) if isinstance(e, RuntimeError) else f"Unexpected error executing query via Lambda: {str(e)}"
                    logger.error("Query execution error via Lambda: %s", execution_error, exc_info=True)
                    status = "FAILED"
                    rows = []
                    columns = []
                    row_count = 0
                    if redshift_span:
                        redshift_span.update(
                            output={
                                "status": status,
                                "error": execution_error,
                                "duration_seconds": exec_time
                            }
                        )
            
        else:
            # Query not authorized - skip execution and return empty results
            exec_time = 0
            status = "UNAUTHORIZED"
            rows = []
            columns = []
            row_count = 0
        
        total_time = time.time() - start_time
        
        # Log comprehensive performance summary
        logger.info(
            "[PERF] QueryExec process_query complete - total_time=%.3fs, "
            "sql_gen_time=%.3fs, auth_time=%.3fs, exec_time=%.3fs, rows=%d, status=%s",
            total_time, sql_gen_time, auth_time, exec_time, row_count, status
        )
        
        # Build structured output response matching expected format
        # This format is consumed by tool.py and formatted for Supervisor Agent
        result_dict = {
            "status": status,
            "user_question": payload.get("user_question", ""),
            "rows_returned": row_count,
            "total_time_seconds": round(total_time, 2),
            "authorized": authorized,
            "authorization_message": auth_message if not authorized else "Query authorized"
        }
        
        # Add error field if execution failed (not authorization failure)
        if status == "FAILED":
            # Always include error message for FAILED status
            result_dict["error"] = execution_error if execution_error else "Query execution failed with unknown error"
        elif status == "UNAUTHORIZED":
            # For unauthorized queries, use authorization_message as error
            result_dict["error"] = auth_message
        
        output = {
            "result": result_dict,
            "generated_sql": {
                "query": sql_query,
                "tables_used": tables_used
            },
            "query_results": {
                "columns": columns,
                "row_count": row_count,
                "data": rows,
                "visualization_data": rows[:10] if len(rows) > 10 else rows  # Truncated for visualization to avoid token limits (10 rows max)
            } if authorized else {
                "columns": [],
                "row_count": 0,
                "data": [],
                "visualization_data": [],
                "message": auth_message
            },
            "performance": {
                "sql_generation_ms": round(sql_gen_time * 1000, 2),
                "authorization_ms": round(auth_time * 1000, 2),
                "query_execution_ms": round(exec_time * 1000, 2) if authorized else 0,
                "total_ms": round(total_time * 1000, 2)
            },
            "audit_trail": {
                "tables_accessed": tables_used if authorized else [],
                "columns_accessed": columns if authorized else [],
                "request_id": payload.get("request_id", "N/A"),
                "authorized": authorized
            },
            "agent_metrics": agent_metrics  # Include Strands agent metrics from SQL generation
        }
        
        return output
        
    except Exception as e:
        logger.error(f"Query processing failed: {e}", exc_info=True)
        total_time = time.time() - start_time
        
        return {
            "result": {
                "status": "FAILED",
                "user_question": payload.get("user_question", ""),
                "rows_returned": 0,
                "total_time_seconds": round(total_time, 2),
                "error": str(e)
            },
            "generated_sql": {
                "query": None,
                "tables_used": []
            },
            "query_results": {
                "columns": [],
                "row_count": 0,
                "data": [],
                "visualization_data": []
            },
            "performance": {
                "sql_generation_ms": 0,
                "query_execution_ms": 0,
                "total_ms": round(total_time * 1000, 2)
            },
            "audit_trail": {
                "tables_accessed": [],
                "columns_accessed": [],
                "request_id": payload.get("request_id", "N/A"),
                "error": str(e)
            }
        }
