"""
Shared Redshift Query Execution Module

Provides a clean, reusable interface for executing SQL queries on Amazon Redshift
provisioned clusters. This module is used by multiple agents and services to ensure
consistent database access patterns.

Industry Standard Pattern:
- Core function returns simple data structure (List[Dict])
- No business logic or agent-specific formatting
- Clear separation of concerns
- Easy to test and maintain

Usage:
    from shared.redshift import execute_query
    
    results = execute_query("SELECT * FROM table LIMIT 10")
    # Returns: List[Dict[str, Any]] where each dict represents a row

Authors: PTG Team
"""

import os
import logging
from typing import List, Dict, Any

try:
    import redshift_connector
except ImportError:
    raise ImportError(
        "redshift-connector is required. Install with: pip install redshift-connector"
    )

logger = logging.getLogger(__name__)

# Environment variables for Redshift cluster connection
REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")


def execute_query(sql_query: str) -> List[Dict[str, Any]]:
    """
    Execute SQL query on Redshift provisioned cluster using direct connection.
    
    This is the core database access function following industry standard patterns:
    - Simple input/output contract
    - Returns raw query results as List[Dict]
    - No business logic or agent-specific formatting
    - Proper error handling and resource cleanup
    
    The function:
    - Connects to Redshift using redshift_connector
    - Sets search_path to quinsight, public
    - Executes the SQL query
    - Converts results to list of dictionaries
    - Handles datetime serialization for JSON compatibility
    
    Args:
        sql_query: SQL query string to execute (SELECT queries only)
        
    Returns:
        List of dictionaries representing result rows. Each dictionary maps
        column names to values. Empty list if no results.
        
        Example:
            [
                {"column1": "value1", "column2": 123},
                {"column1": "value2", "column2": 456}
            ]
        
    Raises:
        ValueError: If Redshift connection details are missing from environment
        redshift_connector.Error: If database connection or query execution fails
        RuntimeError: If query execution fails with a general error
        
    Example:
        >>> from shared.redshift import execute_query
        >>> results = execute_query("SELECT vendor_name, revenue FROM vendors LIMIT 5")
        >>> print(results)
        [{"vendor_name": "Vendor A", "revenue": 10000}, ...]
    """
    # Validate connection parameters
    if not all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
        error_msg = (
            "Redshift connection details are missing from environment variables. "
            "Required: REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    conn = None
    try:
        logger.info(
            "Connecting to Redshift: %s:%s/%s",
            REDSHIFT_HOST,
            REDSHIFT_PORT,
            REDSHIFT_DATABASE
        )
        
        # Connect to Redshift provisioned cluster
        conn = redshift_connector.connect(
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT,
            database=REDSHIFT_DATABASE,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD,
        )
        
        # Create cursor
        cursor = conn.cursor()
        
        # Set search_path to include quinsight schema for easier querying
        logger.debug("Setting search_path to quinsight, public")
        cursor.execute("SET search_path TO quinsight, public;")
        
        # Execute SQL query
        logger.info("Executing SQL query")
        cursor.execute(sql_query)
        
        # Fetch all results
        rows = cursor.fetchall()
        
        # Get column names from cursor description
        column_names = (
            [desc[0] for desc in cursor.description]
            if cursor.description
            else []
        )
        
        # Convert rows to dictionaries and serialize datetime objects to strings
        result = []
        for row in rows:
            row_dict = {}
            for col_name, col_value in zip(column_names, row):
                # Convert datetime/date objects to ISO format strings for JSON serialization
                if hasattr(col_value, "isoformat"):
                    row_dict[col_name] = col_value.isoformat()
                elif col_value is None:
                    row_dict[col_name] = None
                else:
                    row_dict[col_name] = col_value
            result.append(row_dict)
        
        logger.info("Query executed successfully, returned %d rows", len(result))
        return result
        
    except redshift_connector.Error as e:
        error_msg = f"Redshift database error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(f"Redshift query failed: {str(e)}") from e
    except Exception as e:
        error_msg = f"Unexpected error executing Redshift query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e
    finally:
        if conn:
            conn.close()
            logger.debug("Redshift connection closed")

