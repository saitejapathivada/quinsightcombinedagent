"""
SQL Generation Module

This module converts natural language questions into SQL queries using the QueryExec
Agent instance (true "Agent as Tool" pattern). The Agent uses Claude 3 Sonnet via AWS
Bedrock and incorporates metadata context (allowed tables, columns, semantic hints)
to generate accurate SQL queries.

Workflow:
    1. Extract user question and metadata context from payload
    2. Build enhanced message with allowed tables, columns, and semantic hints
    3. Invoke QueryExec Agent instance (Agent handles LLM interaction internally)
    4. Extract SQL from Agent response (handles various response formats)
    5. Clean SQL output (remove markdown code blocks, extract tables)
    6. Return generated SQL with metadata for authorization

Key Features:
    - Uses QueryExec Agent instance created in tool.py (true "Agent as Tool" pattern)
    - Agent system prompt loaded from files (matching viz agent pattern)
    - Enhanced message includes per-request metadata context
    - Incorporates semantic context for improved SQL accuracy
    - Provides fallback query generation on errors
    - Extracts table names for audit trail

Architecture:
    - Agent instance is created in tool.py with singleton pattern
    - Agent system prompt contains base instructions + few-shot examples
    - Per-request metadata is passed in enhanced user message
    - Agent invocation is synchronous (matching viz agent pattern)
    - Response extraction handles various Agent response formats

The module exports generate_sql() which is called by query_executor.py as part of
the main query execution workflow.

Author: PTG Team
Last Updated: 2025-11-20
"""

import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from agents.queryexec.config import Config

# Import shared metrics utility
try:
    from shared.metrics import extract_agent_metrics
except ImportError:
    # Fallback if shared module not available
    extract_agent_metrics = None

logger = logging.getLogger(__name__)


# ============================================================================
# LLM Invocation (Using Agent Pattern - True "Agent as Tool")
# ============================================================================

def _get_queryexec_agent():
    """
    Get QueryExec Agent instance from tool module.
    
    Retrieves the singleton Agent instance created in tool.py using _create_queryexec_agent().
    The Agent instance is cached using singleton pattern for performance.
    
    Returns:
        Strands Agent instance for SQL generation (true "Agent as Tool" pattern)
        
    Raises:
        ImportError: If tool module cannot be imported
    """
    try:
        from agents.queryexec.tool import _create_queryexec_agent
        return _create_queryexec_agent()
    except ImportError:
        try:
            from .tool import _create_queryexec_agent
            return _create_queryexec_agent()
        except ImportError:
            logger.warning("Could not import Agent from tool module")
            return None


def _extract_agent_metrics(response: Any) -> Dict[str, Any]:
    """
    Extract metrics from AgentResult using shared utility.
    
    Falls back to empty dict if shared utility is not available.
    """
    if extract_agent_metrics:
        return extract_agent_metrics(response)
    else:
        logger.warning("Shared metrics utility not available, returning empty metrics")
        return {}


def _extract_text_from_blocks(content_list) -> str:
    """Helper to extract text from content blocks (list of dicts or objects)."""
    content = ""
    for block in content_list:
        if isinstance(block, dict):
            content += block.get("text", "")
        elif hasattr(block, "text"):
            content += block.text
    return content


def _extract_agent_response_text(response: Any) -> str:
    """
    Extract text content from Agent response (matching viz agent pattern).
    
    Handles various response formats from Strands Agent, following the same
    pattern as the viz agent for consistency. The Agent response format may vary
    depending on Strands SDK version and response structure.
    
    Response formats handled:
        - String: Direct text response
        - Dict: Response with 'content', 'text', or 'message' keys
        - Object: Response object with attributes (content, text, message)
        - Nested content blocks: Content arrays with text blocks
    
    Args:
        response: Response from Strands Agent (can be AgentResult, str, dict, object, etc.)
    
    Returns:
        Extracted text content as string (SQL query) with markdown code blocks removed
    
    Note:
        Removes markdown code blocks (```sql ... ```) if present in response.
        This function matches the extraction pattern used in viz agent for consistency.
    """
    content = None
    
    if isinstance(response, str):
        content = response
    elif isinstance(response, dict):
        if "content" in response:
            content_list = response["content"]
            content = _extract_text_from_blocks(content_list) if isinstance(content_list, list) else content_list
        elif "text" in response:
            content = response["text"]
        elif "message" in response:
            message = response["message"]
            if isinstance(message, dict):
                if "content" in message:
                    content = _extract_text_from_blocks(message["content"])
                elif "text" in message:
                    content = message["text"]
            elif hasattr(message, "content"):
                content = _extract_text_from_blocks(message.content)
            elif hasattr(message, "text"):
                content = message.text
    elif hasattr(response, "content"):
        content_list = response.content
        content = _extract_text_from_blocks(content_list) if isinstance(content_list, list) else str(content_list)
    elif hasattr(response, "text"):
        content = response.text
    elif hasattr(response, "message"):
        message = response.message
        if isinstance(message, str):
            content = message
        elif isinstance(message, dict) and "content" in message:
            content = _extract_text_from_blocks(message["content"])
        elif hasattr(message, "content"):
            content = _extract_text_from_blocks(message.content)
    
    # Fallback: convert to string
    if not content:
        content = str(response)
    
    # Clean up the text
    if isinstance(content, str):
        content = content.strip()
        # Remove markdown code blocks if present
        content = re.sub(r'```sql\s*', '', content)
        content = re.sub(r'```\s*$', '', content)
        content = content.strip()
    
    return content if isinstance(content, str) else str(content).strip()


def _invoke_agent_for_sql(enhanced_message: str) -> Tuple[str, Dict[str, Any]]:
    """
    Invoke QueryExec Agent for SQL generation (true "Agent as Tool" pattern).
    
    This function uses the Strands Agent instance instead of BedrockModel directly,
    following the same pattern as the viz agent. The Agent invocation is synchronous.
    
    Args:
        enhanced_message: Enhanced message with metadata context and instructions
    
    Returns:
        Tuple of (sql_query, metrics_dict):
        - sql_query: Generated SQL query as string
        - metrics_dict: Extracted metrics from AgentResult
    """
    agent = _get_queryexec_agent()
    if not agent:
        raise ValueError("QueryExec Agent not initialized")
    
    try:
        logger.info("Invoking QueryExec Agent for SQL generation")
        
        # Invoke the Agent with enhanced message (Agent handles LLM interaction internally)
        # Note: Agent invocation is synchronous (matching viz agent pattern)
        response = agent(enhanced_message)
        
        # Extract metrics from AgentResult
        agent_metrics = _extract_agent_metrics(response)
        
        # Log metrics for observability
        if agent_metrics:
            logger.info(
                "[METRICS] QueryExec Agent - duration=%.3fs, cycles=%d, tokens=%d (in=%d, out=%d), latency=%.1fms",
                agent_metrics.get('total_duration', 0),
                agent_metrics.get('cycle_count', 0),
                agent_metrics.get('tokens', {}).get('total', 0),
                agent_metrics.get('tokens', {}).get('input', 0),
                agent_metrics.get('tokens', {}).get('output', 0),
                agent_metrics.get('latency_ms', 0)
            )
        
        # Extract text content from Agent response
        response_text = _extract_agent_response_text(response)
        
        if not response_text:
            raise ValueError("Agent returned empty response")
        
        logger.info(f"Agent generated {len(response_text)} characters of SQL")
        return response_text.strip(), agent_metrics
        
    except Exception as e:
        logger.error(f"Error invoking QueryExec Agent: {e}", exc_info=True)
        raise


# ============================================================================
# SQL Post-Processing
# ============================================================================

def _clean_sql_output(raw_sql: str) -> str:
    """
    Clean up SQL output from Agent response.
    
    Removes formatting artifacts that may be present in Agent-generated SQL:
    - Markdown code blocks (```sql ... ```)
    - Trailing semicolons
    - Literal \\n escape sequences (replaced with spaces)
    - Actual newlines (replaced with spaces to keep SQL single-line)
    - Extra whitespace (normalized to single spaces)
    
    Note: SQL is kept as single-line format. Frontend will handle formatting/beautification.
    
    Args:
        raw_sql: Raw SQL string from Agent response (may include formatting)
    
    Returns:
        Cleaned SQL string ready for execution (single-line format)
    
    Example:
        >>> raw = "```sql\\nSELECT * FROM table;\\n```"
        >>> cleaned = _clean_sql_output(raw)
        >>> print(cleaned)
        "SELECT * FROM table"
    """
    sql_text = raw_sql.strip()
    
    # Remove literal \n escape sequences (replace with spaces)
    # This handles cases where SQL contains literal backslash-n instead of actual newlines
    # This can happen if SQL is serialized/deserialized incorrectly or comes from certain sources
    # We replace literal backslash-n (two characters: \ and n) with spaces to keep SQL single-line
    # Frontend will handle SQL formatting/beautification if needed
    if '\\n' in sql_text:
        # Replace literal \n (backslash followed by n) with spaces
        sql_text = sql_text.replace('\\n', ' ')
        logger.debug("Removed literal \\n escape sequences from SQL (replaced with spaces)")
    
    # Remove markdown code blocks (handle before converting newlines to spaces)
    if sql_text.startswith("```"):
        lines = sql_text.split("\n")
        if len(lines) > 2:
            sql_text = "\n".join(lines[1:-1]).strip()
    
    # Convert actual newlines to spaces to keep SQL single-line
    # Frontend will handle SQL formatting/beautification if needed
    if '\n' in sql_text:
        sql_text = sql_text.replace('\n', ' ')
        logger.debug("Converted actual newlines to spaces in SQL (keeping single-line format)")
    
    # Clean up extra whitespace (multiple spaces to single space)
    # This handles cases where newlines were replaced with spaces, creating multiple spaces
    sql_text = re.sub(r'\s+', ' ', sql_text)
    
    # Remove trailing semicolon
    sql_text = sql_text.rstrip(";").strip()
    
    return sql_text


def _extract_tables_from_sql(sql_text: str) -> List[str]:
    """
    Extract table names from FROM and JOIN clauses in SQL query.
    
    Uses regex pattern matching to identify table references in SQL statements.
    Extracts table names from FROM and JOIN clauses for audit trail purposes.
    
    Args:
        sql_text: SQL query string to parse
    
    Returns:
        List of unique table names found in the SQL query
    
    Example:
        >>> sql = "SELECT * FROM vendors v JOIN orders o ON v.id = o.vendor_id"
        >>> tables = _extract_tables_from_sql(sql)
        >>> print(tables)
        ['vendors', 'orders']
    
    Note:
        Pattern matching is case-insensitive. Handles schema-qualified table names
        (schema.table) but extracts only the table name part.
    """
    pattern = r'\b(?:from|join)\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\b'
    tables = re.findall(pattern, sql_text, re.IGNORECASE)
    return list(set(tables))


# ============================================================================
# Main SQL Generation Function
# ============================================================================

async def generate_sql(
    payload: Dict[str, Any], 
    progress: Optional[List[str]] = None, 
    prompts: Optional[Dict[str, str]] = None,
    previous_error: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate SQL query from natural language using Claude 3 Sonnet.
    
    This function orchestrates the SQL generation process using the true "Agent as Tool"
    pattern:
    1. Extracts user question and metadata context from payload
    2. Builds enhanced message containing allowed tables, columns, and semantic hints
    3. Invokes QueryExec Agent instance (Strands Agent) which handles LLM interaction
    4. Extracts SQL query from Agent response (handles various response formats)
    5. Cleans SQL output (removes markdown code blocks, extracts tables)
    6. Extracts table names from SQL for audit trail
    
    Self-Healing SQL Generation:
    - If previous_error is provided, includes error feedback in the prompt
    - Allows the agent to learn from execution failures and regenerate correct SQL
    - Supports iterative refinement for complex queries
    
    Args:
        payload: Input payload containing:
            - user_question: Natural language question to convert to SQL
            - metadata_context: Dictionary with:
                - allowed_tables: List of authorized table names/objects
                - semantic_context: Optional semantic hints (e.g., date ranges)
            - execution_context: Dictionary with:
                - max_rows: Maximum number of rows to return
                - timeout_seconds: Query timeout in seconds
        
        progress: Optional list to track execution progress (appended to during execution)
        
        prompts: Optional dictionary containing loaded prompts:
            - generation_system: System prompt template (loaded in tool.py)
            - generation_fewshots: Few-shot examples (loaded in tool.py)
        
        previous_error: Optional dictionary containing error feedback from previous attempt:
            - failed_sql: The SQL query that failed
            - error_message: The error message from Redshift
            - attempt_number: Which attempt this is (for logging)
    
    Returns:
        Dictionary containing:
            - query: Generated SQL query string
            - tables_used: List of table names referenced in the SQL
            - progress: Execution progress log (list of status messages)
    
    Raises:
        ValueError: If user_question is missing or Claude returns empty response
        RuntimeError: If Claude invocation fails and no fallback is available
    
    Example:
        >>> payload = {
        ...     "user_question": "Show me top 10 vendors by revenue",
        ...     "metadata_context": {
        ...         "allowed_tables": [{"table_name": "vendors", "columns": ["name", "revenue"]}]
        ...     },
        ...     "execution_context": {"max_rows": 10}
        ... }
        >>> result = await generate_sql(payload)
        >>> print(result["query"])
        "SELECT name, revenue FROM vendors ORDER BY revenue DESC LIMIT 10"
    """
    progress = progress or []
    
    # ========================================================================
    # STEP 1: EXTRACT INPUT (payload is pre-validated by metadata agent)
    # ========================================================================
    
    progress.append("Extracting query parameters from payload")
    
    try:
        # Extract required fields (input is already validated by metadata agent)
        user_question = payload.get("user_question", "")
        if not user_question:
            raise ValueError("user_question is required in payload")
        
        metadata_ctx = payload.get("metadata_context", {})
        exec_ctx = payload.get("execution_context", {})
        
        logger.info(json.dumps({
            "step": "input_extracted",
            "user_question_length": len(user_question),
            "tables_count": len(metadata_ctx.get("allowed_tables", []))
        }))
        
    except Exception as e:
        logger.error("Input extraction failed: %s", str(e))
        raise ValueError(f"Invalid input format: {e}")
    
    # ========================================================================
    # STEP 2: BUILD ENHANCED MESSAGE WITH METADATA CONTEXT
    # ========================================================================
    
    progress.append("Building enhanced message with metadata context for Agent")
    
    # Build enhanced message containing per-request metadata context
    # The Agent will use its system prompt (loaded from files) + this enhanced message
    # This approach allows dynamic metadata per request while keeping base instructions static
    exec_ctx = exec_ctx or {}
    max_rows = exec_ctx.get("max_rows", Config.DEFAULT_MAX_ROWS)
    
    allowed_tables = metadata_ctx.get("allowed_tables", [])
    semantic_context = metadata_ctx.get("semantic_context", {})
    
    # Format allowed tables for message (handles both dict and string formats)
    formatted_tables = []
    for table in allowed_tables:
        if isinstance(table, dict):
            table_name = table.get("table_name", "")
            columns = table.get("columns", [])
            formatted_tables.append(f"   - Table: {table_name}")
            if columns:
                formatted_tables.append(f"     Columns: {', '.join(columns)}")
        else:
            formatted_tables.append(f"   - {table}")
    
    tables_list = "\n".join(formatted_tables) if formatted_tables else "   - No tables specified - infer appropriate tables from the user question"
    
    # Format semantic context (critical hints from metadata agent)
    semantic_items = []
    if semantic_context:
        for key, value in semantic_context.items():
            semantic_items.append(f"   - {key}: {value}")
    
    semantic_list = "\n".join(semantic_items) if semantic_items else "   - No semantic context"
    
    # Extract ALL grounding payload components from semantic_context (normalized format)
    # These come from the grounding payload after normalization in tool.py
    # The normalization puts filters, aggregations, group_by, order_by, formulas, joins, having into semantic_context
    filters = semantic_context.get("filters", [])
    aggregations = semantic_context.get("aggregations", [])
    group_by = semantic_context.get("group_by", [])
    order_by = semantic_context.get("order_by", [])
    formulas = semantic_context.get("formulas", [])  # Extract formulas from semantic_context
    joins = semantic_context.get("joins", [])  # Extract joins from semantic_context
    having = semantic_context.get("having", [])  # Extract having clauses from semantic_context
    query_pattern = semantic_context.get("query_pattern")  # Extract query pattern for complex SQL structures
    # Limit comes from execution_context (constraints.max_rows) or can be in original grounding
    limit = exec_ctx.get("max_rows") or metadata_ctx.get("limit")
    
    # Format filters
    filters_text = ""
    if filters:
        filters_text = "\nFilters (WHERE conditions):\n"
        for f in filters:
            col = f.get("column", "")
            op = f.get("operator", "=")
            val = f.get("value", "")
            if isinstance(val, dict):
                val_str = json.dumps(val)
            else:
                val_str = str(val)
            filters_text += f"   - {col} {op} {val_str}\n"
    
    # Format aggregations
    agg_text = ""
    if aggregations:
        agg_text = "\nAggregations:\n"
        for agg in aggregations:
            func = agg.get("function", "")
            col = agg.get("column", "")
            agg_text += f"   - {func}({col})\n"
    
    # Format group by
    group_text = ""
    if group_by:
        group_text = f"\nGroup By: {', '.join(group_by)}\n"
    
    # Format order by
    order_text = ""
    if order_by:
        order_text = "\nOrder By:\n"
        for order in order_by:
            if isinstance(order, dict):
                col = order.get("column", "")
                direction = order.get("direction", "ASC")
                order_text += f"   - {col} {direction}\n"
            else:
                order_text += f"   - {order}\n"
    
    # Format formulas (calculated fields)
    formulas_text = ""
    if formulas:
        formulas_text = "\nFormulas (Calculated Fields):\n"
        for formula in formulas:
            name = formula.get("name", "")
            expression = formula.get("expression", "")
            formulas_text += f"   - {name} = {expression}\n"
        logger.info(f"Formulas extracted: {len(formulas)} formula(s) included in prompt")
    
    # Format joins
    joins_text = ""
    if joins:
        joins_text = "\nJoins:\n"
        for i, join in enumerate(joins[:10], 1):  # Show first 10 joins
            if isinstance(join, dict):
                join_type = join.get("type", "LEFT")
                table1 = join.get("table1", "")
                table2 = join.get("table2", "")
                condition = join.get("condition", "")
                joins_text += f"   {i}. {join_type} JOIN {table2} ON {condition}\n"
            else:
                joins_text += f"   {i}. {join}\n"
        if len(joins) > 10:
            joins_text += f"   ... and {len(joins) - 10} more joins\n"
        logger.info(f"Joins extracted: {len(joins)} join(s) included in prompt")
    
    # Format having clauses
    having_text = ""
    if having:
        having_text = "\nHaving (HAVING conditions):\n"
        for i, having_clause in enumerate(having[:10], 1):  # Show first 10 having clauses
            if isinstance(having_clause, dict):
                col = having_clause.get("column", "")
                op = having_clause.get("operator", "=")
                val = having_clause.get("value", "")
                having_text += f"   {i}. {col} {op} {val}\n"
            else:
                having_text += f"   {i}. {having_clause}\n"
        if len(having) > 10:
            having_text += f"   ... and {len(having) - 10} more having clauses\n"
        logger.info(f"Having clauses extracted: {len(having)} having clause(s) included in prompt")
    
    # Format limit
    limit_text = f"\nLimit: No limit - return all data" if not limit else f"\nLimit: {limit} rows"

    # Format query pattern
    query_pattern_text = ""
    if query_pattern:
        query_pattern_text = f"\nQuery Pattern: {json.dumps(query_pattern)}\n"

    # Build enhanced message with all context for Agent
    # Agent's system prompt contains base instructions, this message adds request-specific context
    tables_section = tables_list
    if not allowed_tables:
        tables_section += "\n   - If no tables are specified, infer the most appropriate table(s) from the user question\n   - Common tables in this database may include: vendors, orders, transactions, customers, revenue, etc.\n   - Use your best judgment based on the question context"
    
    columns_section = "   - See table definitions above" if allowed_tables else "   - Infer appropriate columns from the question and table context"
    
    constraints_section = "   - Only SELECT queries allowed\n   - Only use allowed tables and columns\n   - Use the grounding payload information above to structure the query" if allowed_tables else "   - Only SELECT queries allowed\n   - Generate SQL that answers the user's question accurately\n   - Use the grounding payload information above to structure the query"
    
    # Build error feedback section if this is a retry with error context
    error_feedback_section = ""
    if previous_error:
        failed_sql = previous_error.get("failed_sql", "")
        error_message = previous_error.get("error_message", "")
        attempt_number = previous_error.get("attempt_number", 1)
        
        error_feedback_section = f"""
⚠️ PREVIOUS ATTEMPT FAILED (Attempt #{attempt_number}):
The following SQL query was generated but failed during execution:

Failed SQL:
{failed_sql}

Error from Redshift:
{error_message}

Please analyze the error and generate a CORRECTED SQL query that addresses the issue.
Common issues to check:
- Column names (verify they exist in the specified tables)
- Data types (ensure proper casting and comparisons)
- Syntax errors (missing commas, parentheses, quotes)
- Aggregation errors (columns must be in GROUP BY or aggregated)
- Join conditions (verify table relationships and column references)

"""
        logger.info(
            "Self-healing SQL generation: attempt #%d with error feedback",
            attempt_number
        )
    
    enhanced_message = f"""Generate a safe SQL SELECT query for Amazon Redshift.
{error_feedback_section}
User Question:
{user_question}

Allowed Tables:
{tables_section}

Allowed Columns:
{columns_section}

Semantic Context:
{semantic_list}{filters_text}{joins_text}{agg_text}{group_text}{order_text}{formulas_text}{having_text}{limit_text}{query_pattern_text}

Constraints:
{constraints_section}"""

    logger.info(json.dumps({
        "step": "enhanced_message_built",
        "model": Config.BEDROCK_MODEL_ID,
        "semantic_hints": len(metadata_ctx.get("semantic_context", {})),
        "tables_count": len(allowed_tables)
    }))
    
    # ========================================================================
    # STEP 3: INVOKE AGENT TO GENERATE SQL (True "Agent as Tool" pattern)
    # ========================================================================
    
    progress.append("Invoking QueryExec Agent instance for SQL generation")
    
    try:
        # Invoke Agent synchronously (Agent handles LLM interaction internally via Bedrock)
        # The Agent uses its system prompt + the enhanced message to generate SQL
        raw_sql, agent_metrics = _invoke_agent_for_sql(enhanced_message)
        if not raw_sql:
            raise ValueError("Agent returned empty response")
        
        progress.append(f"Agent generated {len(raw_sql)} characters of SQL")
        
    except Exception as e:
        # Agent invocation failed - generate fallback query if possible
        logger.error("Agent invocation failed: %s", str(e), exc_info=True)
        agent_metrics = {}  # Initialize metrics to empty dict for error case
        allowed_tables = metadata_ctx.get("allowed_tables", [])
        if allowed_tables:
            # Generate simple fallback query as last resort
            first_table = allowed_tables[0]
            table_name = first_table.get("table_name") if isinstance(first_table, dict) else str(first_table)
            raw_sql = f"SELECT * FROM {table_name}"  # No LIMIT - return all data
            progress.append("Using fallback query due to Agent error")
            logger.warning("Using fallback query: %s", raw_sql)
        else:
            raise ValueError(f"SQL generation failed and no fallback available: {e}")
    
    # Clean SQL output (remove markdown code blocks, trailing semicolons, etc.)
    sql_text = _clean_sql_output(raw_sql)
    
    # Extract table names from SQL for audit trail (regex-based extraction)
    tables_used = _extract_tables_from_sql(sql_text)
    
    progress.append("SQL generation completed successfully")
    
    logger.info(json.dumps({
        "step": "sql_generated",
        "sql_length": len(sql_text),
        "tables_used": tables_used
    }))
    
    result = {
        "query": sql_text,
        "tables_used": tables_used,
        "progress": progress
    }
    
    # Include agent metrics in result if available
    if agent_metrics:
        result["agent_metrics"] = agent_metrics
    
    return result
