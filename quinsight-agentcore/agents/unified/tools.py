"""
Execute SQL Tool for the Unified Agent

This module provides the `execute_sql` tool that the unified Strands Agent uses to
run SQL queries against Amazon Redshift via Lambda. It reuses:
- `authorize_sql_hybrid()` from agents/queryexec/authorize_sql.py for safety checks
- `execute_query_via_lambda()` from agents/queryexec/query_executor.py for Lambda execution
- Retry and circuit breaker patterns from shared/retry_utils.py
"""

import json
import logging
import os
import time
from typing import Any, Dict

import boto3

from strands import tool

from agents.queryexec.authorize_sql import authorize_sql_hybrid
from agents.queryexec.config import Config

# Import retry utilities for Lambda invocations
try:
    from shared.retry_utils import retry_with_backoff
    RETRY_UTILS_AVAILABLE = True
except ImportError:
    RETRY_UTILS_AVAILABLE = False
    def retry_with_backoff(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

logger = logging.getLogger(__name__)

# Lazy-initialized Lambda client
_lambda_client = None


def _get_lambda_client():
    """Get or create Lambda client (lazy initialization)."""
    global _lambda_client
    if _lambda_client is None:
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client


@retry_with_backoff(
    max_retries=Config.MAX_RETRIES if RETRY_UTILS_AVAILABLE else 3,
    initial_delay=Config.RETRY_DELAY_SECONDS if RETRY_UTILS_AVAILABLE else 1.0,
    max_delay=Config.RETRY_MAX_DELAY_SECONDS if RETRY_UTILS_AVAILABLE else 60.0,
    backoff_factor=Config.RETRY_BACKOFF_FACTOR if RETRY_UTILS_AVAILABLE else 2.0,
    exceptions=(Exception,)
)
def _execute_query_on_lambda(sql_query: str, max_rows: int = 5000) -> Dict[str, Any]:
    """
    Execute SQL query via Lambda function with retry logic.

    Args:
        sql_query: SQL query string to execute
        max_rows: Maximum number of rows to return

    Returns:
        Dictionary with status, rows_returned, columns, data

    Raises:
        RuntimeError: If Lambda invocation fails after all retries
    """
    lambda_arn = os.environ.get('QUERY_EXEC_LAMBDA_ARN')
    if not lambda_arn:
        raise RuntimeError("QUERY_EXEC_LAMBDA_ARN environment variable not set")

    logger.info("Invoking QueryExec Lambda: %s", lambda_arn)

    lambda_client = _get_lambda_client()

    response = lambda_client.invoke(
        FunctionName=lambda_arn,
        InvocationType='RequestResponse',
        Payload=json.dumps({
            "sql_query": sql_query,
            "max_rows": max_rows
        })
    )

    status_code = response.get('StatusCode', 200)
    if status_code != 200:
        try:
            error_payload_str = response['Payload'].read().decode('utf-8')
            error_payload = json.loads(error_payload_str)
            error_msg = error_payload.get('errorMessage', f'Lambda invocation failed with status {status_code}')
        except Exception:
            error_msg = f'Lambda invocation failed with status {status_code}'
        raise RuntimeError(error_msg)

    response_payload = json.loads(response['Payload'].read())

    if response_payload.get('status') == 'FAILED':
        error_msg = response_payload.get('error', 'Unknown error from Lambda')
        raise RuntimeError(f"Lambda execution failed: {error_msg}")

    return response_payload


@tool
def execute_sql(sql_query: str) -> str:
    """
    Execute a SQL query on Amazon Redshift after safety authorization.

    This tool:
    1. Runs Python safety checks (SELECT-only enforcement, dangerous keyword blocking)
    2. Executes the authorized query on Redshift via Lambda
    3. Returns structured results with columns, data, and metadata

    IMPORTANT:
    - Only SELECT queries are allowed (no INSERT, UPDATE, DELETE, DROP, etc.)
    - Use table names directly (e.g., quinstreet_financial_data_opt_v4) - the search_path is already set
    - Maximum 5000 rows are returned by default

    Args:
        sql_query: The SQL query to execute. Must be a SELECT query.

    Returns:
        JSON string with query results:
        {
            "status": "SUCCESS" | "FAILED" | "UNAUTHORIZED",
            "sql_query": "the executed query",
            "columns": ["col1", "col2"],
            "data": [{"col1": "val1", "col2": "val2"}, ...],
            "rows_returned": 100,
            "error": "error message if failed"
        }
    """
    start_time = time.time()

    try:
        # Step 1: Authorize SQL (Python safety checks)
        logger.info("[UNIFIED] Authorizing SQL query (length=%d)", len(sql_query))
        import asyncio

        # Run the async authorize function
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # We're inside an existing event loop - use thread pool
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=1) as executor:
                auth_result = executor.submit(
                    asyncio.run,
                    authorize_sql_hybrid(
                        sql_query=sql_query,
                        user_question="",
                        metadata_context={},
                        execution_context={},
                        prompts={}
                    )
                ).result()
        else:
            auth_result = asyncio.run(
                authorize_sql_hybrid(
                    sql_query=sql_query,
                    user_question="",
                    metadata_context={},
                    execution_context={},
                    prompts={}
                )
            )

        if not auth_result.get("authorized", False):
            auth_msg = auth_result.get("authorization_message", "Query not authorized")
            logger.warning("[UNIFIED] SQL authorization failed: %s", auth_msg)
            return json.dumps({
                "status": "UNAUTHORIZED",
                "sql_query": sql_query,
                "columns": [],
                "data": [],
                "rows_returned": 0,
                "error": auth_msg
            })

        logger.info("[UNIFIED] SQL authorized, executing on Redshift")

        # Step 2: Execute query via Lambda
        exec_start = time.time()
        lambda_result = _execute_query_on_lambda(sql_query, max_rows=5000)
        exec_time = time.time() - exec_start

        status = lambda_result.get("status", "FAILED")
        columns = lambda_result.get("columns", [])
        data = lambda_result.get("data", [])
        rows_returned = lambda_result.get("rows_returned", 0)

        total_time = time.time() - start_time
        logger.info(
            "[UNIFIED] Query execution complete - status=%s, rows=%d, exec_time=%.3fs, total_time=%.3fs",
            status, rows_returned, exec_time, total_time
        )

        result = {
            "status": status,
            "sql_query": sql_query,
            "columns": columns,
            "data": data,
            "rows_returned": rows_returned
        }

        if status == "FAILED":
            result["error"] = lambda_result.get("error", "Query execution failed")

        return json.dumps(result)

    except Exception as e:
        total_time = time.time() - start_time
        logger.error("[UNIFIED] execute_sql failed: %s (%.3fs)", str(e), total_time, exc_info=True)
        return json.dumps({
            "status": "FAILED",
            "sql_query": sql_query,
            "columns": [],
            "data": [],
            "rows_returned": 0,
            "error": str(e)
        })
