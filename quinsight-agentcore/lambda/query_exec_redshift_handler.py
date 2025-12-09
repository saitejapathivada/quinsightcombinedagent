"""
Query Execution Lambda Handler - Executes SQL queries on Redshift.

This Lambda function provides a shared service for executing SQL queries on Redshift.
It is used by both:
1. FAQ path (future - will replace direct Redshift connection in FAQ Lambda)
2. Non-FAQ path (QueryExec agent calls this Lambda)

Architecture:
    QueryExec Agent → Lambda (tool) → Redshift (execute query via redshift_connector)
                                    → Return results

Expected input (from QueryExec Agent):
    {
        "sql_query": "SELECT ...",
        "max_rows": null  # Optional, null means no limit (returns all data)
    }

Returns:
    {
        "status": "SUCCESS" | "FAILED",
        "rows_returned": int,
        "columns": List[str],
        "data": List[Dict],
        "error": str  # Only present if status is "FAILED"
    }
"""

import os
import json
import logging
import time
from typing import Dict, Any, List

# Import shared Redshift module for consistent database access
try:
    from shared.redshift import execute_query
except ImportError:
    # Fallback for Lambda deployment environment
    import sys
    from pathlib import Path
    # Add quinsight-agentcore to path if needed
    if 'quinsight-agentcore' not in str(Path(__file__).parent):
        sys.path.insert(0, str(Path(__file__).parent.parent))
    from shared.redshift import execute_query

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for executing SQL queries on Redshift.
    
    Args:
        event: Dictionary containing:
            - sql_query (required): SQL query string to execute
            - max_rows (optional): Maximum number of rows to return (default: None - no limit)
        
        context: Lambda context object (unused)
    
    Returns:
        Dictionary containing:
            - status: "SUCCESS" or "FAILED"
            - rows_returned: Number of rows returned
            - columns: List of column names
            - data: List of dictionaries representing rows
            - error: Error message (only if status is "FAILED")
    """
    # Track overall execution time
    lambda_start = time.time()
    
    try:
        # Extract SQL query from event
        sql_query = event.get("sql_query")
        if not sql_query:
            return {
                "status": "FAILED",
                "rows_returned": 0,
                "columns": [],
                "data": [],
                "error": "Missing required parameter: sql_query"
            }
        
        # Get max_rows (optional, default None means no limit)
        max_rows = event.get("max_rows", None)
        
        # No validation needed - authorization already done by authorize_sql.py
        # This Lambda only executes pre-authorized queries
        
        logger.info("[PERF] QueryExec Lambda invoked - sql_length=%d, max_rows=%s", len(sql_query), max_rows)
        logger.debug("SQL query: %s", sql_query)
        
        # Execute query using shared Redshift module
        # Note: execute_query() already logs detailed performance metrics internally
        redshift_start = time.time()
        results = execute_query(sql_query)
        redshift_time = time.time() - redshift_start
        
        # Extract columns from first row if results exist
        processing_start = time.time()
        columns = list(results[0].keys()) if results else []
        processing_time = time.time() - processing_start
        
        total_time = time.time() - lambda_start
        
        logger.info(
            "[PERF] QueryExec Lambda complete - rows=%d, columns=%d, redshift_time=%.3fs, "
            "processing_time=%.3fs, total_time=%.3fs",
            len(results), len(columns), redshift_time, processing_time, total_time
        )
        
        return {
            "status": "SUCCESS",
            "rows_returned": len(results),
            "columns": columns,
            "data": results,
        }
        
    except ValueError as e:
        # Redshift connection configuration error
        error_msg = f"Redshift connection configuration error: {str(e)}"
        logger.error(error_msg)
        return {
            "status": "FAILED",
            "rows_returned": 0,
            "columns": [],
            "data": [],
            "error": error_msg
        }
        
    except RuntimeError as e:
        # Query execution error from Redshift
        error_msg = f"Redshift query execution error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "status": "FAILED",
            "rows_returned": 0,
            "columns": [],
            "data": [],
            "error": error_msg
        }
        
    except Exception as e:
        # Unexpected error
        error_msg = f"Unexpected error executing Redshift query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "status": "FAILED",
            "rows_returned": 0,
            "columns": [],
            "data": [],
            "error": error_msg
        }

