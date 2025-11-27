"""
Query Execution Agent Tool

This module implements the Query Execution Agent as a callable tool function for the
Supervisor Agent, following the Strands Agents SDK "Agents as Tools" pattern.

The tool provides end-to-end SQL query generation and execution capabilities:
    1. Loads prompt templates from files (matching viz agent pattern)
    2. Converts natural language questions to SQL using Claude 3 Sonnet
    3. Performs comprehensive authorization checks (hybrid: Python + LLM)
    4. Executes authorized queries on Amazon Redshift provisioned cluster
    5. Returns structured results with metadata and performance metrics

Key Features:
    - Prompt loading with multiple path fallbacks (Docker + local development)
    - Cached prompts for performance (singleton pattern)
    - Async execution handling
    - Comprehensive error handling and logging
    - Structured JSON output with audit trail

Architecture:
    - Prompts are loaded in tool.py (following viz agent pattern)
    - Core workflow is handled by query_executor.py
    - Uses shared.redshift module for database access

Author: PTG Team
Last Updated: 2025-11-20
"""

import json
import logging
import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from strands import Agent, tool
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

try:
    from agents.queryexec.query_executor import process_query
except ImportError:
    from .query_executor import process_query

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Singleton agent instance for performance optimization
_queryexec_agent_singleton = None

# Cached prompts (loaded once per process)
_generation_system_prompt = None
_generation_fewshots = None
_validation_system_prompt = None
_validation_fewshots = None


def _load_generation_prompts() -> tuple[str, str]:
    """
    Load SQL generation prompt templates from files.
    
    This function implements a singleton pattern with caching, loading prompts only once
    per process. It tries multiple file paths to support both Docker container and local
    development environments.
    
    Path Resolution Order:
        1. /app/prompts/queryexec/system.md (Docker container path)
        2. Relative path from tool.py location
        3. prompts/queryexec/system.md (current working directory)
        4. ./prompts/queryexec/system.md (relative to CWD)
    
    Returns:
        Tuple containing:
            - system_prompt: System prompt template string (or fallback if file not found)
            - fewshots: Few-shot examples string (empty string if file not found)
    
    Note:
        Prompts are cached after first load. Subsequent calls return cached values.
        This matches the pattern used in the viz agent for consistency.
    """
    global _generation_system_prompt, _generation_fewshots
    
    if _generation_system_prompt is not None and _generation_fewshots is not None:
        return _generation_system_prompt, _generation_fewshots
    
    # Try multiple paths: Docker container path, then relative paths for local development
    system_prompt_paths = [
        Path('/app/prompts/queryexec/system.md'),  # Docker container path
    ]
    
    # Add path relative to this file location
    try:
        tool_file = Path(__file__).resolve()
        relative_path = tool_file.parent.parent.parent / 'prompts' / 'queryexec' / 'system.md'
        system_prompt_paths.append(relative_path)
        logger.debug("Trying relative path from tool.py: %s", relative_path)
    except Exception as e:
        logger.debug("Could not resolve path from __file__: %s", str(e))
    
    # Add paths relative to current working directory
    system_prompt_paths.extend([
        Path('prompts/queryexec/system.md'),
        Path('./prompts/queryexec/system.md')
    ])
    
    # Try to load system prompt from file
    system_prompt = None
    loaded = False
    for prompt_path in system_prompt_paths:
        try:
            if prompt_path.exists() and prompt_path.is_file():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    system_prompt = f.read()
                logger.info("Loaded generation system prompt from file: %s", prompt_path)
                loaded = True
                break
        except Exception as e:
            logger.debug("Failed to load prompt from %s: %s", prompt_path, str(e))
            continue
    
    # If not loaded, use default prompt
    if not loaded or not system_prompt:
        logger.warning("Generation system prompt file not found in any location, using default prompt")
        system_prompt = (
            "Generate a safe SQL SELECT query for Amazon Redshift.\n"
            "Only use allowed tables and columns.\n"
            "Maximum rows: {max_rows}\n"
            "Allowed tables:\n{allowed_tables_list}\n"
            "Allowed columns:\n{allowed_columns_list}\n"
            "Semantic context:\n{semantic_context}\n"
        )
    
    # Load fewshots examples
    fewshots_prompt = None
    fewshots_paths = []
    
    # Try multiple paths for fewshots.md
    try:
        tool_file = Path(__file__).resolve()
        relative_fewshots_path = tool_file.parent.parent.parent / 'prompts' / 'queryexec' / 'fewshots.md'
        fewshots_paths.append(relative_fewshots_path)
    except Exception as e:
        logger.debug("Could not resolve fewshots path from __file__: %s", str(e))
    
    # Add Docker and relative paths
    fewshots_paths.extend([
        Path('/app/prompts/queryexec/fewshots.md'),  # Docker container path
        Path('prompts/queryexec/fewshots.md'),
        Path('./prompts/queryexec/fewshots.md')
    ])
    
    # Try to load fewshots from file
    for fewshots_path in fewshots_paths:
        try:
            if fewshots_path.exists() and fewshots_path.is_file():
                with open(fewshots_path, 'r', encoding='utf-8') as f:
                    fewshots_prompt = f.read()
                logger.info("Loaded generation fewshots from file: %s", fewshots_path)
                break
        except Exception as e:
            logger.debug("Failed to load fewshots from %s: %s", fewshots_path, str(e))
            continue
    
    if not fewshots_prompt:
        logger.warning("Generation fewshots file not found in any location - continuing without examples")
        fewshots_prompt = ""
    
    # Cache prompts
    _generation_system_prompt = system_prompt
    _generation_fewshots = fewshots_prompt
    
    return _generation_system_prompt, _generation_fewshots


def _load_validation_prompts() -> tuple[str, str]:
    """
    Load SQL validation prompt templates from files.
    
    This function implements a singleton pattern with caching, loading prompts only once
    per process. It tries multiple file paths to support both Docker container and local
    development environments.
    
    Path Resolution Order:
        1. /app/prompts/queryexec/validation_system.md (Docker container path)
        2. Relative path from tool.py location
        3. prompts/queryexec/validation_system.md (current working directory)
        4. ./prompts/queryexec/validation_system.md (relative to CWD)
    
    Returns:
        Tuple containing:
            - system_prompt: Validation system prompt template string (or fallback if file not found)
            - fewshots: Validation few-shot examples string (empty string if file not found)
    
    Note:
        Prompts are cached after first load. Subsequent calls return cached values.
        This matches the pattern used in the viz agent for consistency.
    """
    global _validation_system_prompt, _validation_fewshots
    
    if _validation_system_prompt is not None and _validation_fewshots is not None:
        return _validation_system_prompt, _validation_fewshots
    
    # Try multiple paths: Docker container path, then relative paths for local development
    system_prompt_paths = [
        Path('/app/prompts/queryexec/validation_system.md'),  # Docker container path
    ]
    
    # Add path relative to this file location
    try:
        tool_file = Path(__file__).resolve()
        relative_path = tool_file.parent.parent.parent / 'prompts' / 'queryexec' / 'validation_system.md'
        system_prompt_paths.append(relative_path)
        logger.debug("Trying relative path from tool.py: %s", relative_path)
    except Exception as e:
        logger.debug("Could not resolve path from __file__: %s", str(e))
    
    # Add paths relative to current working directory
    system_prompt_paths.extend([
        Path('prompts/queryexec/validation_system.md'),
        Path('./prompts/queryexec/validation_system.md')
    ])
    
    # Try to load system prompt from file
    system_prompt = None
    loaded = False
    for prompt_path in system_prompt_paths:
        try:
            if prompt_path.exists() and prompt_path.is_file():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    system_prompt = f.read()
                logger.info("Loaded validation system prompt from file: %s", prompt_path)
                loaded = True
                break
        except Exception as e:
            logger.debug("Failed to load prompt from %s: %s", prompt_path, str(e))
            continue
    
    # If not loaded, use default prompt
    if not loaded or not system_prompt:
        logger.warning("Validation system prompt file not found in any location, using default prompt")
        system_prompt = (
            "Validate the SQL query against the user's question and authorized tables.\n"
            "Respond with JSON: {{\"authorized\": true/false, \"authorization_message\": \"...\"}}\n"
            "User question: {user_question}\n"
            "SQL query: {sql_query}\n"
            "Allowed tables:\n{allowed_tables_list}\n"
            "Allowed columns:\n{allowed_columns_list}\n"
            "Semantic context:\n{semantic_context}\n"
            "Max rows: {max_rows}\n"
        )
    
    # Load fewshots examples
    fewshots_prompt = None
    fewshots_paths = []
    
    # Try multiple paths for validation_fewshots.md
    try:
        tool_file = Path(__file__).resolve()
        relative_fewshots_path = tool_file.parent.parent.parent / 'prompts' / 'queryexec' / 'validation_fewshots.md'
        fewshots_paths.append(relative_fewshots_path)
    except Exception as e:
        logger.debug("Could not resolve validation fewshots path from __file__: %s", str(e))
    
    # Add Docker and relative paths
    fewshots_paths.extend([
        Path('/app/prompts/queryexec/validation_fewshots.md'),  # Docker container path
        Path('prompts/queryexec/validation_fewshots.md'),
        Path('./prompts/queryexec/validation_fewshots.md')
    ])
    
    # Try to load fewshots from file
    for fewshots_path in fewshots_paths:
        try:
            if fewshots_path.exists() and fewshots_path.is_file():
                with open(fewshots_path, 'r', encoding='utf-8') as f:
                    fewshots_prompt = f.read()
                logger.info("Loaded validation fewshots from file: %s", fewshots_path)
                break
        except Exception as e:
            logger.debug("Failed to load fewshots from %s: %s", fewshots_path, str(e))
            continue
    
    if not fewshots_prompt:
        logger.warning("Validation fewshots file not found in any location - continuing without examples")
        fewshots_prompt = ""
    
    # Cache prompts
    _validation_system_prompt = system_prompt
    _validation_fewshots = fewshots_prompt
    
    return _validation_system_prompt, _validation_fewshots


def _create_queryexec_agent() -> Agent:
    """
    Create and initialize Strands Agent for SQL query generation.
    
    Implements singleton pattern for performance. Agent is configured with
    Claude 3 Sonnet and loads system prompt from file. This Agent is used
    specifically for SQL generation, following the "Agent as Tool" pattern.
    
    The Agent's system prompt contains the general SQL generation instructions
    and few-shot examples. Per-request metadata (tables, columns, semantic hints)
    is passed in the user message when invoking the Agent.
    
    Returns:
        Initialized Strands Agent instance (singleton)
        
    Raises:
        Exception: If agent initialization fails
    """
    global _queryexec_agent_singleton
    
    if _queryexec_agent_singleton is None:
        logger.info("Initializing Query Execution Agent (singleton)")
        try:
            # Load generation prompts (will be used as base system prompt)
            generation_system_prompt, generation_fewshots = _load_generation_prompts()
            
            # Build base system prompt (general instructions + few-shot examples)
            # Note: Per-request metadata (tables, columns, semantic hints) will be
            # included in the user message when invoking the Agent
            base_system_prompt = generation_system_prompt
            
            # Append fewshots if available
            if generation_fewshots:
                base_system_prompt = base_system_prompt + "\n\n=== EXAMPLES FOR REFERENCE ===\n\n" + generation_fewshots
                logger.info("Fewshots examples appended to agent system prompt")
            
            # Ensure system_prompt is set (defensive check)
            if not base_system_prompt:
                raise ValueError("system_prompt is not set - this should never happen")
            
            _queryexec_agent_singleton = Agent(
                # Using Claude 3 Sonnet (February 2024) - original stable model, standard Bedrock (no Marketplace needed)
                # Note: This is the original Claude 3 Sonnet, guaranteed to work without Marketplace subscription
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                name="quinsight_queryexec_agent",
                description="Query Execution Agent - Generates SQL queries from natural language",
                system_prompt=base_system_prompt
            )
            
            logger.info("Query Execution Agent initialized successfully (singleton)")
            
        except Exception as e:
            logger.error("Failed to initialize Query Execution Agent: %s", str(e))
            raise
    
    return _queryexec_agent_singleton


def _convert_metadata_agent_grounding(metadata_grounding: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert Harsha's metadata agent grounding payload format to QueryExec expected format.
    
    Harsha's format:
    {
        "tables": ["table1", "table2"],
        "columns": ["col1", "col2"],
        "joins": [...],
        "filters": [...],
        "group_by": [...],
        "aggregations": [...],
        "formulas": [...],
        "order_by": [...],
        "limit": 10,
        "having": [...],
        "question": "..."
    }
    
    QueryExec expected format:
    {
        "allowed_tables": [{"table_name": "...", "columns": [...], "schema": "quinsight"}],
        "semantic_context": {
            "date_range": "...",
            "filters": [...],
            "joins": [...],
            "group_by": [...],
            "aggregations": [...],
            "formulas": [...],
            "order_by": [...],
            "having": [...]
        },
        "constraints": {
            "max_rows": 10,
            "timeout": 30
        }
    }
    
    Args:
        metadata_grounding: Grounding payload from Harsha's metadata agent
        
    Returns:
        Converted grounding payload in QueryExec expected format
    """
    try:
        # Extract tables and columns
        tables = metadata_grounding.get("tables", [])
        columns = metadata_grounding.get("columns", [])
        
        # Build allowed_tables structure
        # Group columns by table (for now, assume all columns belong to first table or distribute)
        allowed_tables = []
        if tables:
            # If we have multiple tables, we need to map columns to tables
            # For now, create one table object with all columns
            # In a more sophisticated implementation, we'd map columns to their respective tables
            table_name = tables[0] if tables else "unknown"
            allowed_tables.append({
                "table_name": table_name,
                "columns": columns,
                "schema": "quinsight"  # Default schema
            })
            
            # If multiple tables, add them with empty columns (columns will be inferred)
            for table in tables[1:]:
                allowed_tables.append({
                    "table_name": table,
                    "columns": [],  # Will be inferred from context
                    "schema": "quinsight"
                })
        
        # Build semantic_context
        semantic_context = {
            "filters": metadata_grounding.get("filters", []),
            "joins": metadata_grounding.get("joins", []),
            "group_by": metadata_grounding.get("group_by", []),
            "aggregations": metadata_grounding.get("aggregations", []),
            "formulas": metadata_grounding.get("formulas", []),
            "order_by": metadata_grounding.get("order_by", []),
            "having": metadata_grounding.get("having", [])
        }
        
        # Extract date range from filters if present
        date_filters = [f for f in semantic_context["filters"] if "date" in f.get("column", "").lower() or "trx_date" in f.get("column", "").lower()]
        if date_filters:
            # Try to extract date range from filters
            semantic_context["date_range"] = date_filters[0].get("value", {})
        
        # Build constraints
        constraints = {
            "max_rows": metadata_grounding.get("limit"),
            "timeout": 30  # Default timeout
        }
        
        # Remove None values
        constraints = {k: v for k, v in constraints.items() if v is not None}
        
        converted = {
            "allowed_tables": allowed_tables,
            "semantic_context": semantic_context,
            "constraints": constraints
        }
        
        logger.info("Converted metadata agent grounding: tables=%d, columns=%d, filters=%d",
                   len(allowed_tables), len(columns), len(semantic_context.get("filters", [])))
        
        return converted
        
    except Exception as e:
        logger.error(f"Error converting metadata agent grounding: {str(e)}", exc_info=True)
        # Return minimal structure on error
        return {
            "allowed_tables": [],
            "semantic_context": {},
            "constraints": {}
        }


def _normalize_grounding_payload(
    grounding: Optional[Dict[str, Any]] = None,
    metadata_context: Optional[Dict[str, Any]] = None,
    execution_context: Optional[Dict[str, Any]] = None
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Normalize grounding payload to metadata_context and execution_context format.
    
    This function handles multiple grounding payload formats:
    1. Harsha's metadata agent format: {tables, columns, joins, filters, group_by, aggregations, formulas, order_by, limit, having, question}
    2. Standard grounding format: {allowed_tables, semantic_context, constraints}
    3. Legacy format: direct metadata_context/execution_context
    
    Args:
        grounding: Optional grounding payload from metadata agent. Can be:
            - Harsha's format: {tables, columns, joins, filters, ...}
            - Standard format: {allowed_tables, semantic_context, constraints}
        metadata_context: Optional legacy metadata context (for backward compatibility)
        execution_context: Optional legacy execution context (for backward compatibility)
    
    Returns:
        Tuple of (normalized_metadata_context, normalized_execution_context)
    """
    # If grounding payload is provided, normalize it
    if grounding:
        # Check if it's Harsha's metadata agent format (has "tables" key)
        if "tables" in grounding and "columns" in grounding:
            # Convert Harsha's format to standard format
            logger.info("Detected Harsha's metadata agent grounding format, converting...")
            converted_grounding = _convert_metadata_agent_grounding(grounding)
            grounding = converted_grounding
        
        # Now handle standard format
        normalized_metadata = {
            "allowed_tables": grounding.get("allowed_tables", []),
            "semantic_context": grounding.get("semantic_context", {})
        }
        
        # Extract constraints as execution_context
        constraints = grounding.get("constraints", {})
        normalized_execution = {
            "max_rows": constraints.get("max_rows"),
            "timeout": constraints.get("timeout"),
            "request_id": constraints.get("request_id")
        }
        
        # Remove None values
        normalized_execution = {k: v for k, v in normalized_execution.items() if v is not None}
        
        logger.info("Normalized grounding payload: tables=%d, constraints=%d",
                   len(normalized_metadata.get("allowed_tables", [])),
                   len(normalized_execution))
        
        return normalized_metadata, normalized_execution
    
    # Otherwise, use provided metadata_context and execution_context (backward compatibility)
    return metadata_context or {}, execution_context or {}


def _parse_agent_response(
    response: Dict[str, Any],
    user_question: str
) -> str:
    """
    Parse and format query execution response into standardized JSON format.
    
    This function transforms the internal response format from query_executor.py
    into the standardized JSON format expected by the Supervisor Agent and clients.
    
    Args:
        response: Response dictionary from process_query() function containing:
            - result: Dict with status, authorized, authorization_message, rows_returned
            - generated_sql: Dict with query and tables_used
            - query_results: Dict with columns, row_count, and data
            - performance: Dict with timing metrics (sql_generation_ms, etc.)
            - audit_trail: Dict with tables_accessed, columns_accessed, etc.
        
        user_question: Original natural language question from the user
    
    Returns:
        JSON string with standardized format:
        {
            "user_question": str,
            "query": str,
            "tables_used": List[str],
            "status": str (SUCCESS/UNAUTHORIZED/FAILED/ERROR),
            "authorized": bool,
            "authorization_message": str,
            "rows_returned": int,
            "columns": List[str],
            "data": List[Dict],
            "performance": Dict,
            "audit_trail": Dict
        }
    
    Note:
        If parsing fails, returns an error response in the same format with
        status="ERROR" and an error message.
    """
    try:
        # Extract components from response
        result = response.get("result", {})
        generated_sql = response.get("generated_sql", {})
        query_results = response.get("query_results", {})
        performance = response.get("performance", {})
        audit_trail = response.get("audit_trail", {})
        
        # Build standardized output format
        # Include visualization_data (truncated to 50 rows) to avoid token limits when passing to visualization_agent_tool
        full_data = query_results.get("data", [])
        visualization_data = query_results.get("visualization_data", full_data[:50] if len(full_data) > 50 else full_data)
        
        output = {
            "user_question": user_question,
            "query": generated_sql.get("query"),
            "tables_used": generated_sql.get("tables_used", []),
            "status": result.get("status", "UNKNOWN"),
            "authorized": result.get("authorized", False),
            "authorization_message": result.get("authorization_message", ""),
            "rows_returned": result.get("rows_returned", 0),
            "columns": query_results.get("columns", []),
            "data": full_data,  # Full dataset for final response
            "visualization_data": visualization_data,  # Truncated dataset (max 50 rows) for visualization_agent_tool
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
    grounding: Optional[Dict[str, Any]] = None,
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
        grounding: Optional grounding payload from metadata agent (can be Dict or JSON string).
            The tool will handle parsing/normalization internally. Structure:
            {
                "allowed_tables": [
                    {"table_name": "vendors", "columns": ["id", "name", "revenue"], "schema": "quinsight"}
                ],
                "semantic_context": {
                    "date_range": "...",
                    "filters": {...}
                },
                "constraints": {
                    "max_rows": 100,
                    "timeout": 30,
                    "request_id": "..."
                }
            }
        metadata_context: Optional metadata context (legacy format, for backward compatibility):
            - allowed_tables: List of authorized table names
            - allowed_columns: Dict mapping table names to allowed columns
            - semantic_context: Optional semantic hints for SQL generation
        execution_context: Optional execution context (legacy format, for backward compatibility):
            - max_rows: Maximum number of rows to return
            - timeout: Query timeout in seconds
            - request_id: Optional request identifier
        
    Note:
        If 'grounding' is provided, it takes precedence over metadata_context/execution_context.
        The tool handles all parsing/normalization of the grounding payload internally.
        Grounding can be passed as a Dict or JSON string - both will be parsed correctly.
            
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
        
        # Handle grounding payload - parse if it's a JSON string, otherwise use as-is
        parsed_grounding = grounding
        if grounding is not None:
            if isinstance(grounding, str):
                # Supervisor agent passed grounding as JSON string - parse it
                try:
                    parsed_grounding = json.loads(grounding)
                    logger.info("Parsed grounding payload from JSON string")
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse grounding as JSON: {e}, using as-is")
                    parsed_grounding = grounding
            elif isinstance(grounding, dict):
                # Already a dict - use as-is
                parsed_grounding = grounding
            else:
                logger.warning(f"Unexpected grounding type: {type(grounding)}, using as-is")
                parsed_grounding = grounding
        
        # Normalize grounding payload to internal format (handles both grounding and legacy formats)
        # All parsing/normalization is handled here - supervisor just passes the payload through
        normalized_metadata, normalized_execution = _normalize_grounding_payload(
            grounding=parsed_grounding,
            metadata_context=metadata_context,
            execution_context=execution_context
        )
        
        # Load validation prompts (for authorization)
        validation_system_prompt, validation_fewshots = _load_validation_prompts()
        
        # Build payload with prompts (validation prompts passed to authorization)
        payload = {
            "user_question": user_question,
            "metadata_context": normalized_metadata,
            "execution_context": normalized_execution,
            "prompts": {
                "validation_system": validation_system_prompt,
                "validation_fewshots": validation_fewshots
            }
        }
        
        logger.info("Invoking process_query with payload: question='%s'", user_question[:50])
        
        # Call process_query (async function, need to run in event loop)
        # Note: SQL generation now uses Agent instance (true "Agent as Tool" pattern)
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

