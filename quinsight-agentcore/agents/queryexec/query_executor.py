"""
Query Execution Core Module

This module orchestrates the complete query execution workflow from natural language
input to SQL execution on Amazon Redshift. It coordinates three main processing stages:
SQL generation, authorization, and execution.

Workflow:
    1. SQL Generation: Uses QueryExec Agent instance ("Agent as Tool" pattern)
       to convert natural language questions into SQL queries
    2. Authorization: Validates generated SQL using hybrid approach (Python rules +
       LLM semantic validation) to ensure security and correctness
    3. Execution: Executes authorized queries on Redshift provisioned cluster and
       formats results with comprehensive metadata

Architecture:
    - SQL generation uses QueryExec Agent instance created in tool.py
    - Agent is invoked synchronously with enhanced message containing metadata context
    - Authorization uses hybrid validation (Python security rules + LLM semantic check)
    - LLM validation uses BedrockModel directly (not Agent instance)
    - Execution uses shared.redshift module for database access
    - Results include columns, schema, performance metrics, and audit trail

The module exports process_query() which is the main entry point called by tool.py
to handle the complete query execution workflow.

Author: PTG Team
Last Updated: 2025-11-20
"""

import time
import logging
from typing import Dict, Any

from strands.models.bedrock import BedrockModel

from agents.queryexec.config import Config
from agents.queryexec.generate_sql import generate_sql
from agents.queryexec.authorize_sql import authorize_sql_hybrid, authorize_sql

try:
    from shared.redshift import execute_query
except ImportError:
    raise ImportError(
        "shared.redshift module not found. Ensure shared/redshift.py exists."
    )

logger = logging.getLogger(__name__)

# Initialize Bedrock model (used by authorize_sql for LLM validation)
# Note: SQL generation now uses Agent instance (true "Agent as Tool" pattern)
sql_generation_model = BedrockModel(
    model_id=Config.BEDROCK_MODEL_ID
)


# ==================================================================
# Main Processing Function
# ==================================================================

async def process_query(payload: Dict[str, Any]) -> Dict[str, Any]:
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
        logger.info("Step 1: Generating SQL using QueryExec Agent instance")
        sql_result = await generate_sql(payload, prompts=prompts)
        
        sql_query = sql_result["query"]
        tables_used = sql_result["tables_used"]
        sql_gen_time = time.time() - start_time
        
        # Step 2: Authorize SQL (Hybrid: Python + Claude)
        logger.info("Step 2: Authorizing SQL (Hybrid: Python + Claude)")
        auth_start = time.time()
        metadata_ctx = payload.get("metadata_context", {})
        execution_ctx = payload.get("execution_context", {})
        user_question = payload.get("user_question", "")
        
        auth_result = await authorize_sql_hybrid(
            sql_query=sql_query,
            user_question=user_question,
            metadata_context=metadata_ctx,
            execution_context=execution_ctx,
            prompts=prompts
        )
        auth_time = time.time() - auth_start
        
        authorized = auth_result["authorized"]
        auth_message = auth_result["authorization_message"]
        
        # Step 3: Execute SQL (if authorized)
        logger.info(f"Step 3: Execute SQL (authorized={authorized})")
        exec_start = time.time()
        
        if authorized:
            # Execute query on Redshift using shared module
            try:
                logger.info("Executing SQL query via shared.redshift module")
                rows = execute_query(sql_query)
                exec_time = time.time() - exec_start
                
                # Extract column names from first row (if any)
                columns = list(rows[0].keys()) if rows else []
                row_count = len(rows)
                
                # Build schema information
                schema = []
                if rows:
                    first_row = rows[0]
                    for col_name in columns:
                        col_value = first_row.get(col_name)
                        col_type = type(col_value).__name__ if col_value is not None else "null"
                        schema.append({
                            "name": col_name,
                            "type": col_type
                        })
                
                status = "SUCCESS"
                logger.info("Query executed successfully, returned %d rows", row_count)
                
            except ValueError as e:
                # Redshift connection configuration error (e.g., missing env vars)
                exec_time = time.time() - exec_start
                error_msg = str(e)
                logger.error("Redshift connection configuration error: %s", error_msg)
                status = "FAILED"
                rows = []
                columns = []
                row_count = 0
                schema = []
                
            except RuntimeError as e:
                # Query execution error from Redshift (e.g., SQL syntax error, timeout)
                exec_time = time.time() - exec_start
                error_msg = str(e)
                logger.error("Redshift query execution error: %s", error_msg, exc_info=True)
                status = "FAILED"
                rows = []
                columns = []
                row_count = 0
                schema = []
                
            except Exception as e:
                # Unexpected error during query execution
                exec_time = time.time() - exec_start
                error_msg = f"Unexpected error executing Redshift query: {str(e)}"
                logger.error(error_msg, exc_info=True)
                status = "FAILED"
                rows = []
                columns = []
                row_count = 0
                schema = []
            
        else:
            # Query not authorized - skip execution and return empty results
            exec_time = 0
            status = "UNAUTHORIZED"
            rows = []
            columns = []
            row_count = 0
            schema = []
        
        total_time = time.time() - start_time
        
        # Build structured output response matching expected format
        # This format is consumed by tool.py and formatted for Supervisor Agent
        output = {
            "result": {
                "status": status,
                "user_question": payload.get("user_question", ""),
                "rows_returned": row_count,
                "total_time_seconds": round(total_time, 2),
                "authorized": authorized,
                "authorization_message": auth_message if not authorized else "Query authorized"
            },
            "generated_sql": {
                "query": sql_query,
                "tables_used": tables_used
            },
            "query_results": {
                "columns": columns,
                "row_count": row_count,
                "data": rows
            } if authorized else {
                "columns": [],
                "row_count": 0,
                "data": [],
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
            }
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
                "data": []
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
