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
        
        # Validate SQL query (basic check - should be SELECT only)
        sql_upper = sql_query.strip().upper()
        if not sql_upper.startswith("SELECT"):
            return {
                "status": "FAILED",
                "rows_returned": 0,
                "columns": [],
                "data": [],
                "error": "Only SELECT queries are allowed"
            }
        
        # No result truncation - return all data from Redshift
        # SQL query handles LIMIT clause if needed (for Top N queries only)
        
        logger.info(f"Executing SQL query (no row limit - returning all data)")
        logger.debug(f"SQL query: {sql_query}")  # Log complete SQL query
        
        # Execute query using shared Redshift module
        results = execute_query(sql_query)
        
        # Extract columns from first row if results exist
        columns = list(results[0].keys()) if results else []
        
        # Return all results - no truncation
        original_count = len(results)
        
        logger.info(f"Query executed successfully, returned {len(results)} rows")
        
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

