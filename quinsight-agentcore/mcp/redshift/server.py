"""
Redshift Query Execution Module

Executes SQL queries on Amazon Redshift provisioned cluster using direct connection
(redshift_connector). This matches the same connection pattern used by the FAQ Lambda.

Handles:
    - Direct database connection using AWS's official Redshift connector
    - Query execution and result fetching
    - Automatic conversion to Python dictionaries
    - Error handling and connection cleanup
"""

import os
import logging
from typing import Dict, Any, List, Optional

try:
    import redshift_connector
except ImportError:
    raise ImportError("redshift-connector is required. Install with: pip install redshift-connector")

logger = logging.getLogger(__name__)

# Environment variables for Redshift cluster connection
REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")


def execute_sql(
    sql_query: str,
    payload: Optional[Dict[str, Any]] = None,
    progress: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Execute SQL query on Redshift provisioned cluster using direct connection.
    
    This function uses the same connection pattern as the FAQ Lambda (_run_redshift_query)
    to ensure consistency across the codebase.
    
    Args:
        sql_query: SQL query string to execute
        payload: Optional payload containing execution context (for compatibility)
        progress: Optional list to track execution progress
        
    Returns:
        Dictionary containing:
        {
            "status": "success" | "error",
            "message": str,
            "row_count": int,
            "rows": List[Dict[str, Any]],
            "columns": List[str],
            "schema": List[Dict],
            "result_set": List[Dict[str, Any]],  # Alias for rows
        }
        
    Raises:
        ValueError: If Redshift connection details are missing
        RuntimeError: If query execution fails
    """
    progress = progress or []
    
    # Validate connection parameters
    if not all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
        error_msg = "Redshift connection details are missing from environment variables"
        logger.error(error_msg)
        return {
            "status": "error",
            "message": error_msg,
            "row_count": 0,
            "rows": [],
            "columns": [],
            "schema": [],
            "result_set": []
        }
    
    conn = None
    try:
        progress.append(f"Connecting to Redshift: {REDSHIFT_HOST}:{REDSHIFT_PORT}/{REDSHIFT_DATABASE}")
        logger.info("Connecting to Redshift: %s:%s/%s", REDSHIFT_HOST, REDSHIFT_PORT, REDSHIFT_DATABASE)
        
        # Connect to Redshift provisioned cluster (same as FAQ Lambda)
        conn = redshift_connector.connect(
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT,
            database=REDSHIFT_DATABASE,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD,
        )
        
        # Create cursor
        cursor = conn.cursor()
        
        # Set search_path to include quinsight schema for easier querying (same as FAQ Lambda)
        logger.info("Setting search_path to quinsight, public")
        cursor.execute("SET search_path TO quinsight, public;")
        
        progress.append("Executing SQL query")
        logger.info("Executing SQL query")
        cursor.execute(sql_query)
        
        # Fetch all results
        rows_data = cursor.fetchall()
        
        # Get column names from cursor description
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Get column types for schema information
        column_types = [desc[1] for desc in cursor.description] if cursor.description else []
        
        # Convert rows to dictionaries and serialize datetime objects to strings
        result_rows = []
        for row in rows_data:
            row_dict = {}
            for col_name, col_value in zip(column_names, row):
                # Convert datetime/date objects to ISO format strings for JSON serialization
                if hasattr(col_value, 'isoformat'):
                    row_dict[col_name] = col_value.isoformat()
                elif col_value is None:
                    row_dict[col_name] = None
                else:
                    row_dict[col_name] = col_value
            result_rows.append(row_dict)
        
        # Build schema information
        schema = []
        for col_name, col_type in zip(column_names, column_types):
            schema.append({
                "name": col_name,
                "type": str(col_type) if col_type else "unknown"
            })
        
        row_count = len(result_rows)
        progress.append(f"Query executed successfully, returned {row_count} rows")
        logger.info("Query executed successfully, returned %d rows", row_count)
        
        # Return result in the format expected by queryexec agent
        # Status is lowercase "success" but agent_graph normalizes it to uppercase
        return {
            "status": "success",  # Will be normalized to "SUCCESS" in agent_graph
            "message": "Query executed successfully",
            "row_count": row_count,
            "rows": result_rows,
            "columns": column_names,
            "schema": schema,
            "result_set": result_rows,  # Alias for compatibility
            "query_id": None  # Not applicable for direct connection
        }
        
    except redshift_connector.Error as e:
        error_msg = f"Redshift database error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        progress.append(f"Error: {error_msg}")
        return {
            "status": "error",
            "message": error_msg,
            "row_count": 0,
            "rows": [],
            "columns": [],
            "schema": [],
            "result_set": []
        }
    except Exception as e:
        error_msg = f"Unexpected error executing Redshift query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        progress.append(f"Error: {error_msg}")
        return {
            "status": "error",
            "message": error_msg,
            "row_count": 0,
            "rows": [],
            "columns": [],
            "schema": [],
            "result_set": []
        }
    finally:
        if conn:
            conn.close()
            logger.info("Redshift connection closed")

