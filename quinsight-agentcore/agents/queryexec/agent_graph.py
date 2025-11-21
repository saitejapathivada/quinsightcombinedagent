"""
Query Execution Agent Graph (Updated Architecture)

NEW WORKFLOW (Post Metadata Agent Integration):
    1. Receive pre-validated input from Metadata & Semantics Agent
    2. Generate SQL using Claude 3 Sonnet
    3. Return generated SQL in output
    4. Authorize SQL against metadata context  
    5. If authorized: Execute on Redshift
    6. If unauthorized: Return "You are not authorized" message
    7. Return structured output with results or error

Author: PTG Team
Updated: 2025-11-11 (Simplified Architecture)
"""

import time
import logging
from typing import Dict, Any

from strands import Agent
from strands.models.bedrock import BedrockModel
from strands import tool

from agents.queryexec.config import Config
from agents.queryexec.generate_sql import generate_sql
from agents.queryexec.authorize_sql import authorize_sql_hybrid, authorize_sql
from mcp.redshift.server import execute_sql

logger = logging.getLogger(__name__)

# Initialize Bedrock model (shared by agent and generate_sql)
sql_generation_model = BedrockModel(
    model_id=Config.BEDROCK_MODEL_ID
)


def create_queryexec_agent() -> Agent:
    """
    Create and configure the Query Execution Agent.
    
    NEW WORKFLOW:
        1. Input: Pre-validated JSON from Metadata Agent
        2. generate_sql_tool: Generate SQL using Claude
        3. authorize_sql_tool: Validate SQL against metadata context
        4. execute_sql_tool: Execute if authorized, return error if not
        5. Output: Structured JSON with SQL, authorization status, and results
    
    Returns:
        Configured Strands Agent instance
    """
    
    # ==================================================================
    # Tool 1: Generate SQL from Natural Language
    # ==================================================================
    @tool
    def generate_sql_tool(payload: dict) -> dict:
        """
        Generate SQL from natural language query using Claude 3 Sonnet.
        
        Input (from Metadata Agent):
            {
                "user_question": "...",
                "metadata_context": {...},
                "execution_context": {...}
            }
        
        Output:
            {
                "query": "SELECT ...",
                "tables_used": [...],
                "generation_time_ms": 1234.56
            }
        """
        start_time = time.time()
        progress = ["Starting SQL generation"]
        
        try:
            # Generate SQL (simplified - no heavy parsing needed)
            sql_result = generate_sql(payload, progress=progress)
            
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            
            return {
                "query": sql_result["query"],
                "tables_used": sql_result["tables_used"],
                "generation_time_ms": elapsed_ms,
                "progress": progress,
                "status": "SUCCESS"
            }
            
        except Exception as e:
            logger.error(f"SQL generation failed: {e}", exc_info=True)
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            
            return {
                "query": None,
                "tables_used": [],
                "generation_time_ms": elapsed_ms,
                "progress": progress,
                "status": "FAILED",
                "error": str(e)
            }
    
    # ==================================================================
    # Tool 2: Authorize SQL Against Metadata Context
    # ==================================================================
    @tool
    def authorize_sql_tool(sql_query: str, metadata_context: dict) -> dict:
        """
        Validate SQL query against authorization rules.
        
        Checks:
            - Only SELECT queries allowed
            - Only authorized tables can be accessed
            - Only authorized columns can be used
            - No dangerous SQL operations
        
        Input:
            sql_query: Generated SQL query
            metadata_context: Authorization context from input
        
        Output:
            {
                "authorized": true/false,
                "message": "...",
                "violations": [...]
            }
        """
        try:
            result = authorize_sql(sql_query, metadata_context)
            return result
            
        except Exception as e:
            logger.error(f"Authorization check failed: {e}", exc_info=True)
            return {
                "authorized": False,
                "message": f"Authorization check failed: {str(e)}",
                "violations": ["System error during authorization"]
            }
    
    # ==================================================================
    # Tool 3: Execute SQL on Redshift (If Authorized)
    # ==================================================================
    @tool
    def execute_sql_tool(input_data: dict) -> dict:
        """
        Execute SQL query on Redshift.
        
        This tool only runs if authorization passed.
        
        Input:
            {
                "sql_query": "SELECT ...",
                "execution_context": {...},
                "authorized": true/false,
                "auth_message": "..."
            }
        
        Output:
            {
                "status": "SUCCESS" or "UNAUTHORIZED" or "FAILED",
                "message": "...",
                "rows_returned": 10,
                "execution_time_ms": 1234.56,
                "columns": [...],
                "data": [...]
            }
        """
        start_time = time.time()
        
        try:
            # Check authorization status
            if not input_data.get("authorized", False):
                elapsed_ms = round((time.time() - start_time) * 1000, 2)
                return {
                    "status": "UNAUTHORIZED",
                    "message": input_data.get("auth_message", "You are not authorized to execute this query"),
                    "rows_returned": 0,
                    "execution_time_ms": elapsed_ms,
                    "columns": [],
                    "data": []
                }
            
            # Authorization passed - execute query
            sql_query = input_data.get("sql_query", "")
            payload = input_data.get("payload", {})
            progress = input_data.get("progress", []) or []
            
            # Execute on Redshift
            result = execute_sql(sql_query, payload, progress=progress)
            
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            
            # Format result
            return {
                "status": result.get("status", "SUCCESS"),
                "message": result.get("message", "Query executed successfully"),
                "rows_returned": result.get("row_count", 0),
                "execution_time_ms": elapsed_ms,
                "columns": result.get("columns", []),
                "data": result.get("rows", []),
                "query_id": result.get("query_id", "N/A")
            }
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}", exc_info=True)
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            
            return {
                "status": "FAILED",
                "message": f"Query execution failed: {str(e)}",
                "rows_returned": 0,
                "execution_time_ms": elapsed_ms,
                "columns": [],
                "data": []
            }
    
    # ==================================================================
    # Create Agent with Tools
    # ==================================================================
    agent = Agent(
        name="QueryExecAgent",
        description="SQL query generation and execution for Amazon Redshift with authorization",
        model=sql_generation_model,
        tools=[generate_sql_tool, authorize_sql_tool, execute_sql_tool]
    )
    
    return agent


# ==================================================================
# Main Processing Function (For Direct Invocation)
# ==================================================================

async def process_query(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process query end-to-end: generate → authorize → execute.
    
    This is the main entry point for the query execution agent.
    
    Input (from Metadata Agent):
        {
            "user_question": "Show me top vendors...",
            "metadata_context": {...},
            "execution_context": {...}
        }
    
    Output:
        {
            "result": {...},
            "generated_sql": {...},
            "query_results": {...},
            "performance": {...},
            "audit_trail": {...}
        }
    """
    start_time = time.time()
    
    try:
        # Step 1: Generate SQL
        logger.info("Step 1: Generating SQL")
        sql_result = await generate_sql(payload)
        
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
            execution_context=execution_ctx
        )
        auth_time = time.time() - auth_start
        
        authorized = auth_result["authorized"]
        auth_message = auth_result["authorization_message"]
        
        # Step 3: Execute SQL (if authorized)
        logger.info(f"Step 3: Execute SQL (authorized={authorized})")
        exec_start = time.time()
        
        if authorized:
            # Execute query on Redshift
            exec_result = execute_sql(sql_query, payload, progress=[])
            exec_time = time.time() - exec_start
            
            # Normalize status to uppercase (execute_sql returns "success", test expects "SUCCESS")
            raw_status = exec_result.get("status", "SUCCESS")
            status = raw_status.upper() if isinstance(raw_status, str) else "SUCCESS"
            
            # Extract rows and columns from result_set
            result_set = exec_result.get("result_set", [])
            rows = result_set if isinstance(result_set, list) else []
            schema = exec_result.get("schema", [])
            columns = [col.get("name", "") for col in schema] if schema else []
            row_count = len(rows)
            
        else:
            # Not authorized - don't execute
            exec_time = 0
            status = "UNAUTHORIZED"
            rows = []
            columns = []
            row_count = 0
        
        total_time = time.time() - start_time
        
        # Build structured output matching expected format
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
