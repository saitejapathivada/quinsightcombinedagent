"""
Query Execution Agent Tool

Implements the Query Execution Agent as a callable tool function for the Supervisor Agent.
Uses the Strands Agents SDK "Agents as Tools" pattern to provide SQL query generation
and execution capabilities.

The tool converts natural language questions into SQL queries and securely executes them
on Amazon Redshift provisioned cluster with comprehensive authorization checks.
"""

import json
import logging
import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from strands import tool
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

try:
    from agents.queryexec.agent_graph import process_query
except ImportError:
    from .agent_graph import process_query

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _parse_agent_response(
    response: Dict[str, Any],
    user_question: str
) -> str:
    """
    Parse and format agent response into standardized JSON format.
    
    Handles various response formats and ensures output matches the expected
    query execution schema.
    
    Args:
        response: Response from process_query function
        user_question: Original user question
        
    Returns:
        JSON string with format: {query, result, data, status, ...}
    """
    try:
        # Extract components from response
        result = response.get("result", {})
        generated_sql = response.get("generated_sql", {})
        query_results = response.get("query_results", {})
        performance = response.get("performance", {})
        audit_trail = response.get("audit_trail", {})
        
        # Build standardized output format
        output = {
            "user_question": user_question,
            "query": generated_sql.get("query"),
            "tables_used": generated_sql.get("tables_used", []),
            "status": result.get("status", "UNKNOWN"),
            "authorized": result.get("authorized", False),
            "authorization_message": result.get("authorization_message", ""),
            "rows_returned": result.get("rows_returned", 0),
            "columns": query_results.get("columns", []),
            "data": query_results.get("data", []),
            "performance": performance,
            "audit_trail": audit_trail
        }
        
        return json.dumps(output, default=str, indent=2)
        
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        # Return error response
        error_response = {
            "user_question": user_question,
            "query": None,
            "status": "ERROR",
            "authorized": False,
            "error": f"Failed to process query response: {str(e)}",
            "rows_returned": 0,
            "columns": [],
            "data": []
        }
        return json.dumps(error_response, default=str, indent=2)


@tool
def query_exec_agent_tool(
    user_question: str,
    metadata_context: Optional[Dict[str, Any]] = None,
    execution_context: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate SQL from natural language and execute on Redshift with authorization.
    
    Converts natural language questions into SQL queries and securely executes them
    on Amazon Redshift provisioned cluster. Performs comprehensive authorization checks before
    execution.
    
    Args:
        user_question: Natural language question to convert to SQL
        metadata_context: Optional metadata context containing:
            - allowed_tables: List of authorized table names
            - allowed_columns: Dict mapping table names to allowed columns
            - semantic_hints: Optional semantic hints for SQL generation
        execution_context: Optional execution context containing:
            - max_rows: Maximum number of rows to return
            - timeout: Query timeout in seconds
            - request_id: Optional request identifier
            
    Returns:
        JSON string with format:
        {
            "user_question": str,
            "query": str,
            "tables_used": List[str],
            "status": str,
            "authorized": bool,
            "authorization_message": str,
            "rows_returned": int,
            "columns": List[str],
            "data": List[Dict],
            "performance": Dict,
            "audit_trail": Dict
        }
        
    Raises:
        ValueError: If required parameters are missing
    """
    try:
        logger.info("Query execution agent tool invoked: question_length=%d", 
                   len(user_question) if user_question else 0)
        
        # Validate inputs
        if not user_question:
            raise ValueError("Missing required parameter: user_question")
        if not isinstance(user_question, str):
            raise ValueError("user_question must be a string")
        
        # Build payload
        payload = {
            "user_question": user_question,
            "metadata_context": metadata_context or {},
            "execution_context": execution_context or {}
        }
        
        logger.info("Invoking process_query with payload: question='%s'", user_question[:50])
        
        # Call process_query (async function, need to run in event loop)
        try:
            # Try to get existing event loop
            loop = asyncio.get_event_loop()
        except RuntimeError:
            # No event loop exists, create a new one
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # Run async function
        response = loop.run_until_complete(process_query(payload))
        
        logger.info("Query processing complete: status=%s, rows=%d",
                   response.get("result", {}).get("status", "UNKNOWN"),
                   response.get("result", {}).get("rows_returned", 0))
        
        # Parse and format the response
        result = _parse_agent_response(response, user_question)
        
        logger.info("Query execution agent tool completed successfully")
        return result
        
    except ValueError as e:
        logger.error("Validation error in query execution agent tool: %s", str(e))
        error_response = {
            "user_question": user_question if user_question else "",
            "query": None,
            "status": "ERROR",
            "authorized": False,
            "error": f"Validation error: {str(e)}",
            "rows_returned": 0,
            "columns": [],
            "data": []
        }
        return json.dumps(error_response, default=str, indent=2)
    except Exception as e:
        logger.exception("Error in query execution agent tool: %s", str(e))
        error_response = {
            "user_question": user_question if user_question else "",
            "query": None,
            "status": "ERROR",
            "authorized": False,
            "error": f"Query execution failed: {str(e)}",
            "rows_returned": 0,
            "columns": [],
            "data": []
        }
        return json.dumps(error_response, default=str, indent=2)

