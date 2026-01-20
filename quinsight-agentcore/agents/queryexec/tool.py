"""
Query Execution Agent Tool - SQL Generation, Authorization, and Execution

This module implements the Query Execution Agent as a callable tool function for the
Supervisor Agent, following the Strands Agents SDK "Agents as Tools" pattern. The
QueryExec Agent provides end-to-end SQL query generation and execution capabilities
with comprehensive authorization and validation.

ARCHITECTURE OVERVIEW:
---------------------
The QueryExec Agent operates in a multi-phase workflow:
1. Grounding Payload Normalization: Converts Metadata Agent's grounding payload format to
   QueryExec internal format (tables, columns, filters, aggregations, formulas)
2. SQL Generation: Uses QueryExec Agent instance (Claude 3 Sonnet) with system prompt
   and few-shot examples to generate Redshift SQL from grounding payload
3. Authorization: LLM-based semantic validation with Python safety checks:
   a. Python Safety: Fast SELECT-only enforcement and dangerous keyword blocking
   b. LLM Semantic: Comprehensive table/column authorization, intent validation, business logic
4. Query Execution: Invokes query_exec_redshift_handler Lambda function to execute
   authorized SQL on Amazon Redshift provisioned cluster
5. Result Processing: Formats results with columns, data, visualization_data, metadata,
   performance metrics, and audit trail

GROUNDING PAYLOAD NORMALIZATION:
--------------------------------
The agent accepts grounding payloads from the Metadata Agent and
normalizes them to QueryExec internal format:
- Tables: List of table names
- Columns: List of column names with table prefixes
- Filters: WHERE clause conditions
- Aggregations: GROUP BY and aggregate functions
- Formulas: Calculated fields
- Ordering: ORDER BY clauses
- Limits: Result set constraints

AUTHORIZATION STRATEGY:
----------------------
The agent uses LLM-based semantic validation with Python safety checks:

1. Python Safety Checks (Fast, less than 1ms):
   - SELECT-only enforcement (including WITH...SELECT for CTEs)
   - Dangerous keyword blocking (DROP, DELETE, UPDATE, INSERT, etc.)
   - Fails fast on obvious security violations

2. LLM Semantic Validation (Comprehensive, 1-2 seconds):
   - Table authorization (understands CTEs vs actual database tables)
   - Column authorization (understands aliases, functions, and derived columns)
   - Intent validation (SQL correctly answers user question)
   - Business logic validation (formulas, aggregations are correct)
   - Security analysis (no data exposure risks)

Key Advantage: LLM semantic understanding eliminates brittle regex parsing and handles
complex SQL structures (CTEs, subqueries, nested functions) accurately

QUERY EXECUTION ARCHITECTURE:
-----------------------------
Queries are executed via a shared Lambda function (query_exec_redshift_handler) that:
- Validates SQL query structure (SELECT only)
- Connects to Redshift using redshift-connector library
- Executes query with proper error handling
- Returns structured results with columns, data, and metadata
- Implements row limit enforcement (max_rows parameter)

PERFORMANCE OPTIMIZATIONS:
--------------------------
- Singleton pattern for agent instance (reused across invocations)
- Cached prompts (generation and validation) loaded once per process
- Multiple path resolution for prompts/config (Docker + local development)
- Async execution handling for non-blocking operations
- Full data returned for both response and visualization

RESPONSE STRUCTURE:
------------------
The agent returns a comprehensive JSON response:
{
    "user_question": "...",
    "query": "SELECT ...",
    "status": "SUCCESS" | "UNAUTHORIZED" | "FAILED",
    "authorized": true | false,
    "rows_returned": 100,
    "columns": ["col1", "col2", ...],
    "data": [{...}, {...}, ...],
    "visualization_data": [{...}, ...],  # Full dataset
    "generated_sql": {...},
    "query_results": {...},
    "performance": {...},
    "audit_trail": {...}
}

INTEGRATION:
------------
The QueryExec Agent is called directly by the Supervisor Agent in the non-FAQ path.
It receives the grounding payload from the Metadata Agent and returns query results
that are then passed to the Visualization Agent.

Author: PTG Team
Last Updated: 2025-11-26
"""

import json
import logging
import asyncio
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

try:
    from strands import Agent, tool
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

# Configure logging first, before any logger usage
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import Langfuse for observability
try:
    from observability.langfuse_config import get_langfuse_client
    langfuse_client = get_langfuse_client()
except ImportError:
    logger.warning("Failed to import Langfuse, tracing will be disabled")
    langfuse_client = None

try:
    from agents.queryexec.query_executor import process_query
except ImportError:
    from .query_executor import process_query


# =============================================================================
# Langfuse Helper Functions for Industry-Standard Error Tracking
# =============================================================================

def _update_span_with_error(span: Any, error: Exception, error_message: Optional[str] = None, **kwargs) -> None:
    """
    Industry standard: Update span with error status for easy filtering in Langfuse UI.
    
    Sets level="ERROR" and status_message for proper error tracking.
    This enables filtering failed spans in Langfuse dashboard.
    
    Args:
        span: Langfuse span object (can be None)
        error: Exception object or error string
        error_message: Optional human-readable error message
        **kwargs: Additional fields to include in output/metadata
    """
    if not span:
        return
    
    try:
        error_str = str(error) if error else error_message or "Unknown error"
        error_type = type(error).__name__ if isinstance(error, Exception) else "Error"
        
        # Industry standard: Use level="ERROR" and status_message
        update_kwargs = {
            "level": "ERROR",
            "status_message": error_str[:500],  # Langfuse limit
            "output": {
                "error": error_str,
                "error_type": error_type,
                **kwargs
            }
        }
        
        # Update span with error status
        if hasattr(span, 'update'):
            span.update(**update_kwargs)
        elif hasattr(span, 'update_trace'):
            span.update_trace(**update_kwargs)
            
    except Exception as update_err:
        logger.warning(
            "Failed to update span with error",
            extra={
                "component": "queryexec",
                "error": str(update_err),
                "event": "span_error_update_failed"
            },
            exc_info=True
        )


def _flush_langfuse_with_timeout(timeout: float = 2.0) -> bool:
    """
    Industry standard: Flush Langfuse with timeout to prevent blocking.
    
    In serverless/container environments, flush operations can block indefinitely.
    This function adds a timeout to prevent request timeouts.
    
    Args:
        timeout: Maximum time to wait for flush (default 2 seconds)
        
    Returns:
        True if flush succeeded, False if timeout or error
    """
    if not langfuse_client:
        return False
    
    try:
        # Use threading to implement timeout
        flush_complete = threading.Event()
        flush_error = [None]
        
        def _flush():
            try:
                langfuse_client.flush()
                flush_complete.set()
            except Exception as e:
                flush_error[0] = e
                flush_complete.set()
        
        flush_thread = threading.Thread(target=_flush, daemon=True)
        flush_thread.start()
        flush_thread.join(timeout=timeout)
        
        if flush_error[0]:
            raise flush_error[0]
        
        if not flush_complete.is_set():
            logger.warning(
                "Langfuse flush timed out",
                extra={
                    "component": "queryexec",
                    "timeout_seconds": timeout,
                    "event": "langfuse_flush_timeout"
                }
            )
            return False
        
        return True
        
    except Exception as flush_err:
        logger.warning(
            "Failed to flush Langfuse",
            extra={
                "component": "queryexec",
                "error": str(flush_err),
                "event": "langfuse_flush_failed"
            }
        )
        return False


@contextmanager
def _child_span(parent_span, name: str, *, span_type: str = "span", **span_kwargs):
    """
    Safely create a Langfuse child span so we can build a hierarchy even if
    Langfuse is disabled or throws errors.
    
    Industry standard: Records child span failures in parent span metadata for visibility.
    """
    if not parent_span:
        yield None
        return

    child_span = None
    try:
        if hasattr(parent_span, "start_observation"):
            child_span = parent_span.start_observation(
                name=name,
                as_type=span_type,
                **span_kwargs,
            )
        else:
            child_span = parent_span.start_span(name=name, **span_kwargs)
    except Exception as err:
        logger.warning(
            "Failed to start child span",
            extra={
                "component": "queryexec",
                "span_name": name,
                "error": str(err),
                "event": "child_span_creation_failed"
            },
            exc_info=True
        )
        
        # Industry standard: Record child span failure in parent span metadata
        if parent_span and hasattr(parent_span, 'update'):
            try:
                parent_metadata = getattr(parent_span, 'metadata', {}) or {}
                if not isinstance(parent_metadata, dict):
                    parent_metadata = {}
                
                child_failures = parent_metadata.get('child_span_failures', [])
                child_failures.append({
                    "span_name": name,
                    "error": str(err),
                    "error_type": type(err).__name__
                })
                parent_metadata['child_span_failures'] = child_failures
                parent_span.update(metadata=parent_metadata)
            except Exception as meta_err:
                logger.debug(
                    "Failed to record child span failure in parent",
                    extra={
                        "component": "queryexec",
                        "error": str(meta_err),
                        "event": "parent_metadata_update_failed"
                    }
                )
        
        child_span = None

    try:
        yield child_span
    finally:
        if child_span:
            try:
                child_span.end()
            except Exception as err:
                logger.warning(
                    "Failed to end child span",
                    extra={
                        "component": "queryexec",
                        "span_name": name,
                        "error": str(err),
                        "event": "child_span_end_failed"
                    },
                    exc_info=True
                )


# Event loop handling: We use ThreadPoolExecutor for nested event loops instead of nest_asyncio
# This avoids conflicts with uvicorn's asyncio.run() usage

# Singleton agent instance for performance optimization
_queryexec_agent_singleton = None

# Cached prompts (loaded once per process)
_generation_system_prompt = None
_generation_fewshots = None
_validation_system_prompt = None
_validation_fewshots = None


def _run_async_in_thread(coro_func, *args, **kwargs):
    """
    Helper function to run an async function in a new event loop within a thread.
    This is used when we're already in a running event loop (e.g., Bedrock AgentCore Runtime).
    """
    # Create a new event loop in this thread
    new_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(new_loop)
    try:
        # Run the coroutine in the new loop
        return new_loop.run_until_complete(coro_func(*args, **kwargs))
    finally:
        new_loop.close()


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
        logger.debug(
            "Trying relative path from tool.py",
            extra={
                "component": "queryexec",
                "relative_path": str(relative_path),
                "event": "trying_relative_path"
            }
        )
    except Exception as e:
        logger.debug(
            "Could not resolve path from __file__",
            extra={
                "component": "queryexec",
                "error": str(e),
                "event": "path_resolution_failed"
            }
        )
    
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
                logger.info(
                    "Loaded generation system prompt from file",
                    extra={
                        "component": "queryexec",
                        "prompt_path": str(prompt_path),
                        "event": "prompt_loaded"
                    }
                )
                loaded = True
                break
        except Exception as e:
            logger.debug(
                "Failed to load prompt from file",
                extra={
                    "component": "queryexec",
                    "prompt_path": str(prompt_path),
                    "error": str(e),
                    "event": "prompt_load_failed"
                }
            )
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
        logger.debug(
            "Could not resolve fewshots path from __file__",
            extra={
                "component": "queryexec",
                "error": str(e),
                "event": "fewshots_path_resolution_failed"
            }
        )
    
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
                logger.info(
                    "Loaded generation fewshots from file",
                    extra={
                        "component": "queryexec",
                        "fewshots_path": str(fewshots_path),
                        "event": "fewshots_loaded"
                    }
                )
                break
        except Exception as e:
            logger.debug(
                "Failed to load fewshots from file",
                extra={
                    "component": "queryexec",
                    "fewshots_path": str(fewshots_path),
                    "error": str(e),
                    "event": "fewshots_load_failed"
                }
            )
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
        logger.debug(
            "Trying relative path from tool.py",
            extra={
                "component": "queryexec",
                "relative_path": str(relative_path),
                "event": "trying_relative_path"
            }
        )
    except Exception as e:
        logger.debug(
            "Could not resolve path from __file__",
            extra={
                "component": "queryexec",
                "error": str(e),
                "event": "path_resolution_failed"
            }
        )
    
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
                logger.info(
                    "Loaded validation system prompt from file",
                    extra={
                        "component": "queryexec",
                        "prompt_path": str(prompt_path),
                        "event": "validation_prompt_loaded"
                    }
                )
                loaded = True
                break
        except Exception as e:
            logger.debug(
                "Failed to load prompt from file",
                extra={
                    "component": "queryexec",
                    "prompt_path": str(prompt_path),
                    "error": str(e),
                    "event": "prompt_load_failed"
                }
            )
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
        logger.debug(
            "Could not resolve validation fewshots path from __file__",
            extra={
                "component": "queryexec",
                "error": str(e),
                "event": "validation_fewshots_path_resolution_failed"
            }
        )
    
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
                logger.info(
                    "Loaded validation fewshots from file",
                    extra={
                        "component": "queryexec",
                        "fewshots_path": str(fewshots_path),
                        "event": "validation_fewshots_loaded"
                    }
                )
                break
        except Exception as e:
            logger.debug(
                "Failed to load fewshots from file",
                extra={
                    "component": "queryexec",
                    "fewshots_path": str(fewshots_path),
                    "error": str(e),
                    "event": "fewshots_load_failed"
                }
            )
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
            
            # Get model ID from config file
            try:
                from shared.model_config import get_sql_generation_model
                model_id = get_sql_generation_model()
                logger.info(
                    "Using SQL generation model from config",
                    extra={
                        "component": "queryexec",
                        "model_id": model_id,
                        "event": "model_config_loaded"
                    }
                )
            except Exception as e:
                logger.warning(
                    "Failed to load model config, using fallback",
                    extra={
                        "component": "queryexec",
                        "error": str(e),
                        "event": "model_config_fallback"
                    }
                )
                model_id = "anthropic.claude-3-5-sonnet-20241022-v2:0"
            
            _queryexec_agent_singleton = Agent(
                # Model loaded from shared/models.py - Single source of truth
                # Using Claude 3.5 Sonnet v2 (October 2024) - Best model for SQL generation and semantic understanding
                # This model provides superior reasoning for complex SQL queries, CTEs, and business logic
                model=model_id,
                name="quinsight_queryexec_agent",
                description="Query Execution Agent - Generates SQL queries from natural language",
                system_prompt=base_system_prompt
            )
            
            logger.info("Query Execution Agent initialized successfully (singleton)")
            
        except Exception as e:
            logger.error(
                "Failed to initialize Query Execution Agent",
                extra={
                    "component": "queryexec",
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "event": "agent_initialization_failed"
                },
                exc_info=True
            )
            raise
    
    return _queryexec_agent_singleton


def _convert_metadata_agent_grounding(metadata_grounding: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert metadata agent grounding payload format to QueryExec expected format.
    
    Correct format:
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
        metadata_grounding: Grounding payload from metadata agent
        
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
        # Note: Using lowercase "trx_date" for case-insensitive matching (column name is lowercased with .lower())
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
        
        logger.info(
            "Converted metadata agent grounding",
            extra={
                "component": "queryexec",
                "tables_count": len(allowed_tables),
                "columns_count": len(columns),
                "filters_count": len(semantic_context.get("filters", [])),
                "event": "grounding_converted"
            }
        )
        
        return converted
        
    except Exception as e:
        logger.error(
            "Error converting metadata agent grounding",
            extra={
                "component": "queryexec",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "grounding_conversion_failed"
            },
            exc_info=True
        )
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
    1. Metadata agent format: {tables, columns, joins, filters, group_by, aggregations, formulas, order_by, limit, having, question}
    2. Standard grounding format: {allowed_tables, semantic_context, constraints}
    3. Legacy format: direct metadata_context/execution_context
    
    Args:
        grounding: Optional grounding payload from metadata agent. Can be:
            - Metadata agent format: {tables, columns, joins, filters, ...}
            - Standard format: {allowed_tables, semantic_context, constraints}
        metadata_context: Optional legacy metadata context (for backward compatibility)
        execution_context: Optional legacy execution context (for backward compatibility)
    
    Returns:
        Tuple of (normalized_metadata_context, normalized_execution_context)
    """
    # If grounding payload is provided, normalize it
    if grounding:
        # Check if it's metadata agent format (has "tables" key)
        if "tables" in grounding and "columns" in grounding:
            # Convert format to standard format
            logger.info("Detected metadata agent grounding format, converting...")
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
        
        logger.info(
            "Normalized grounding payload",
            extra={
                "component": "queryexec",
                "tables_count": len(normalized_metadata.get("allowed_tables", [])),
                "constraints_count": len(normalized_execution),
                "event": "grounding_normalized"
            }
        )
        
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
        # Return all data - no truncation
        full_data = query_results.get("data", [])
        visualization_data = full_data  # Pass all data to visualization agent
        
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
            "visualization_data": visualization_data,  # Full dataset for visualization agent
            "performance": performance,
            "audit_trail": audit_trail
        }
        
        # Include error field if present (for FAILED or UNAUTHORIZED status)
        if "error" in result:
            output["error"] = result.get("error")
        
        # Add agent metrics from response if available (from generate_sql)
        agent_metrics = response.get("agent_metrics", {})
        if agent_metrics:
            output["_agent_metrics"] = {
                "agent_name": "queryexec",
                "duration": agent_metrics.get('total_duration', 0),
                "cycles": agent_metrics.get('cycle_count', 0),
                "tokens": agent_metrics.get('tokens', {}),
                "latency_ms": agent_metrics.get('latency_ms', 0)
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
    execution_context: Optional[Dict[str, Any]] = None,
    parent_span: Optional[Any] = None
) -> str:
    """
    Generate SQL from natural language and execute on Redshift with authorization and detailed Langfuse tracing.
    
    Converts natural language questions into SQL queries and securely executes them
    on Amazon Redshift provisioned cluster. Performs comprehensive authorization checks before
    execution.
    
    Args:
        user_question: Natural language question to convert to SQL
        grounding: Optional grounding payload from metadata agent (can be Dict or JSON string).
            The tool will handle parsing/normalization internally. Structure:
        trace_id: Langfuse trace ID for distributed tracing (optional)
        parent_obs_id: Parent observation ID for span hierarchy (optional)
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
    
    # Use parent span from supervisor to create child spans for detailed flowchart
    obs = parent_span  # Parent span created by supervisor
    
    try:
        # Step 1: Validate inputs
        logger.info(
            "Query execution agent tool invoked",
            extra={
                "component": "queryexec",
                "question_length": len(user_question) if user_question else 0,
                "event": "queryexec_agent_invoked"
            }
        )
        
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
                    logger.warning(
                        "Failed to parse grounding as JSON, using as-is",
                        extra={
                            "component": "queryexec",
                            "error": str(e),
                            "event": "grounding_parse_failed"
                        }
                    )
                    parsed_grounding = grounding
            elif isinstance(grounding, dict):
                # Already a dict - use as-is
                parsed_grounding = grounding
            else:
                logger.warning(
                    "Unexpected grounding type, using as-is",
                    extra={
                        "component": "queryexec",
                        "grounding_type": str(type(grounding)),
                        "event": "unexpected_grounding_type"
                    }
                )
                parsed_grounding = grounding
        
        # Step 2: queryexec_normalize_payload - normalize grounding payload
        with _child_span(obs, "queryexec_normalize_payload", span_type="event") as normalize_span:
            if normalize_span:
                normalize_span.update(
                    input={
                        "has_grounding": bool(parsed_grounding),
                        "grounding_type": type(parsed_grounding).__name__
                    }
                )
            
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
            
            if normalize_span:
                normalize_span.update(
                    output={
                        "normalized_tables": len(normalized_metadata.get("allowed_tables", [])),
                        "has_validation_prompts": bool(validation_system_prompt)
                    }
                )
        
        logger.info(
            "Invoking process_query with payload",
            extra={
                "component": "queryexec",
                "question_preview": user_question[:50] if user_question else None,
                "question_length": len(user_question) if user_question else 0,
                "event": "process_query_invoked"
            }
        )
        
        # Step 3: queryexec_agent_executing - execute query
        with _child_span(
            obs, 
            "queryexec_agent_executing", 
            span_type="chain",
            input={
                "user_question": user_question,
                "grounding": parsed_grounding,
                "metadata_context": metadata_context,
                "execution_context": execution_context
            }
        ) as executing_span:
            # Call process_query (async function, need to run in event loop)
            # Note: SQL generation now uses Agent instance (true "Agent as Tool" pattern)
            # Pass executing_span so process_query can create child spans for detailed tracing
            # Handle nested event loops by using a thread pool if loop is already running
            try:
                # Try to get existing event loop
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # Event loop is already running (e.g., in Bedrock AgentCore Runtime)
                    # Use ThreadPoolExecutor to run the async function in a separate thread
                    logger.debug("Event loop is running, using ThreadPoolExecutor for async execution")
                    with ThreadPoolExecutor() as executor:
                        future = executor.submit(_run_async_in_thread, process_query, payload, executing_span)
                        response = future.result()
                else:
                    # Event loop exists but is not running, safe to use run_until_complete
                    response = loop.run_until_complete(process_query(payload, executing_span))
            except RuntimeError:
                # No event loop exists, create a new one
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    response = loop.run_until_complete(process_query(payload, executing_span))
                finally:
                    loop.close()
            
            logger.info(
                "Query processing complete",
                extra={
                    "component": "queryexec",
                    "status": response.get("result", {}).get("status", "UNKNOWN"),
                    "rows_returned": response.get("result", {}).get("rows_returned", 0),
                    "event": "query_processing_complete"
                }
            )
            
            # Step 4: queryexec_parse_response - parse and format response (within executing span)
            with _child_span(executing_span, "queryexec_parse_response", span_type="event") as parse_span:
                if parse_span:
                    parse_span.update(input={"response_status": response.get("result", {}).get("status", "UNKNOWN")})
                
                # Parse and format the response
                result = _parse_agent_response(response, user_question)
                
                if parse_span:
                    try:
                        result_dict = json.loads(result)
                        parse_span.update(
                            output={
                                "status": result_dict.get("status"),
                                "rows_returned": result_dict.get("rows_returned", 0)
                            }
                        )
                    except:
                        parse_span.update(output={"result_length": len(result)})
                
                # Update executing span with full output payload
                if executing_span:
                    try:
                        # Parse result to include in output
                        output_payload = json.loads(result) if isinstance(result, str) else result
                        executing_span.update(output=output_payload)
                    except (json.JSONDecodeError, TypeError):
                        # If result is not JSON, include it as-is
                        executing_span.update(output={"result": result})
        
        # No need to flush - supervisor handles flushing
        
        logger.info("Query execution agent tool completed successfully")
        return result
        
    except ValueError as e:
        logger.error(
            "Validation error in query execution agent tool",
            extra={
                "component": "queryexec",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "validation_error"
            },
            exc_info=True
        )
        
        # Error will be recorded by supervisor's span
        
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
        
        # Error will be recorded by supervisor's span
        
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

