"""
SQL Authorization Module

This module validates generated SQL queries using a hybrid approach: Python deterministic
validation first (fast), followed by LLM semantic validation (comprehensive) only when needed.

Architecture Flow:
    1. QueryExec Agent generates SQL from grounding payload
    2. Python performs fast safety checks (SELECT-only, dangerous keywords) - < 1ms
    3. Python performs table/column validation (extracts and validates against allowed lists) - < 1ms
    4. LLM performs semantic validation (only if Python checks pass):
       - CTE vs table disambiguation (Python regex can't distinguish)
       - Alias vs column disambiguation (Python regex can't distinguish)
       - Query intent validation (matches user question)
       - Business logic validation (correct calculations, formulas match requirements)
    5. Query executes if authorized

Validation Strategy:
    Python (Fast, Deterministic - handles clear validation cases):
    - SELECT-only enforcement (including WITH...SELECT for CTEs)
    - Dangerous keyword blocking (DROP, DELETE, UPDATE, INSERT, etc.)
    - Table extraction and validation (regex-based, excludes CTEs)
    - Column extraction and validation from SELECT/WHERE/HAVING only (regex-based, excludes aliases)
    - ORDER BY and GROUP BY validation deferred to LLM (often contain aliases/expressions)
    
    LLM (Semantic Understanding - handles complex cases Python can't reliably parse):
    - CTE disambiguation (distinguishes CTE names from actual database tables)
    - Alias disambiguation (distinguishes column aliases from base columns)
    - ORDER BY and GROUP BY validation (handles aliases, expressions, complex references)
    - Intent matching (SQL correctly answers user question)
    - Grounding compliance (filters, aggregations, formulas match requirements)

Authorization Rules:
    1. Only SELECT queries allowed (no DML/DDL operations)
    2. Only authorized base tables can be accessed
    3. Only authorized columns can be used
    4. SQL must semantically match user's intent
    5. Business logic must be correct (formulas, aggregations match requirements)

Key Functions:
    - authorize_sql(): Performs basic Python safety checks
    - _extract_tables_from_sql(): Extracts table names from SQL (excludes CTEs)
    - _extract_columns_from_sql(): Extracts column references from SQL (excludes aliases)
    - _validate_tables_columns(): Validates extracted tables/columns against allowed lists
    - validate_sql_with_llm(): LLM-based semantic validation using Llama 4 Scout
    - authorize_sql_hybrid(): Main entry point combining Python checks + LLM semantic validation

Author: PTG Team
Last Updated: 2025-12-04
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, Any, List, Set, Optional

logger = logging.getLogger(__name__)


# ============================================================================
# Authorization Validator
# ============================================================================

class SQLAuthorizer:
    """
    Performs basic SQL safety validation.
    
    This class provides fast, deterministic safety checks that act as a first line
    of defense before table/column validation and LLM semantic validation. It validates:
    - SELECT-only enforcement (no DML/DDL)
    - Dangerous keyword blocking
    
    Note: Table and column authorization is handled by Python validation first (fast regex-based),
    with LLM semantic validation only needed for CTE/alias disambiguation and intent matching.
    """
    
    DANGEROUS_KEYWORDS = [
        'DROP', 'DELETE', 'UPDATE', 'INSERT', 'TRUNCATE', 'ALTER',
        'CREATE', 'GRANT', 'REVOKE', 'COPY', 'UNLOAD', 'MERGE', 'EXEC'
    ]
    
    def __init__(self, metadata_context: Dict[str, Any]):
        """
        Initialize authorizer with metadata context.
        
        Args:
            metadata_context: Metadata from input (used for logging only)
        """
        self.metadata_context = metadata_context
    
    def authorize(self, sql_query: str) -> Dict[str, Any]:
        """
        Perform basic safety validation on SQL query.
        
        This method performs only essential security checks as a fast first line of defense:
        
        1. SELECT-only enforcement: Only SELECT queries (including CTEs) are allowed
        2. Dangerous keyword blocking: No DML/DDL operations
        
        Architecture Flow:
        - This method provides fast safety checks (less than 1ms)
        - Python table/column validation follows (handles most cases)
        - LLM validation only called if Python checks pass (handles semantic edge cases)
        - Python checks fail fast on obvious security violations
        
        Validation Hierarchy:
        - Security checks: Python (this method) - fast fail on dangerous operations
        - Table/column validation: Python regex extraction and validation - handles 80% of cases
        - Semantic validation: LLM (only if Python passes) - CTE/alias disambiguation, intent matching
        
        Args:
            sql_query: Generated SQL query to validate
        
        Returns:
            Dict containing:
                - authorized: bool - whether query passes basic safety checks
                - message: str - authorization message
                - violations: list - list of specific violations if any
        """
        violations = []
        
        # Rule 1: Must be SELECT only (or WITH clause followed by SELECT for CTEs)
        sql_upper = sql_query.upper().strip()
        
        # Allow CTEs: queries can start with WITH followed by SELECT
        is_select_query = sql_upper.startswith('SELECT') or sql_upper.startswith('WITH')
        
        # If it starts with WITH, verify there's a SELECT in the query
        if sql_upper.startswith('WITH'):
            if 'SELECT' not in sql_upper:
                return {
                    "authorized": False,
                    "message": "Only SELECT queries are allowed. CTEs must contain SELECT.",
                    "violations": ["CTE query missing SELECT statement"]
                }
        elif not is_select_query:
            return {
                "authorized": False,
                "message": "Only SELECT queries are allowed.",
                "violations": ["Query must start with SELECT or WITH"]
            }
        
        # Rule 2: No dangerous keywords (basic safety check)
        for keyword in self.DANGEROUS_KEYWORDS:
            if f' {keyword} ' in f' {sql_upper} ' or sql_upper.endswith(f' {keyword}'):
                return {
                    "authorized": False,
                    "message": f"{keyword} operations are forbidden.",
                    "violations": [f"Forbidden keyword: {keyword}"]
                }
        
        # All basic safety checks passed
        # Next: Python table/column validation, then LLM semantic validation (if needed)
        logger.info("Basic SQL safety checks passed - proceeding to table/column validation")
        
        return {
            "authorized": True,
            "message": "Query passed basic safety checks",
            "violations": []
        }


# ============================================================================
# Python Table/Column Extraction and Validation
# ============================================================================

def _extract_tables_from_sql(sql_text: str) -> List[str]:
    """
    Extract table names from FROM and JOIN clauses in SQL query.
    
    Extracts actual database table names, excluding CTE names (Common Table Expressions).
    This is used for fast Python validation - catches 80% of unauthorized table access
    before expensive LLM validation. LLM validation still needed for complex CTE cases.
    
    Handles schema-qualified table names (e.g., quinsight.table_name).
    
    Args:
        sql_text: SQL query string to parse
    
    Returns:
        List of unique table names found in FROM/JOIN clauses (excluding CTEs)
    
    Example:
        >>> sql = "WITH data_range AS (...) SELECT * FROM vendors v JOIN orders o ON v.id = o.vendor_id"
        >>> tables = _extract_tables_from_sql(sql)
        >>> print(tables)
        ['vendors', 'orders']
        # Note: data_range is excluded (it's a CTE, not a table)
    """
    sql_upper = sql_text.upper()
    
    # Extract CTE names from WITH clause (these are NOT tables)
    cte_names = set()
    if sql_upper.startswith('WITH'):
        # Find all CTE names before first SELECT
        first_select = sql_upper.find('SELECT')
        if first_select > 0:
            with_clause = sql_upper[:first_select]
            # Match pattern: WITH cte_name AS or WITH cte_name1 AS, cte_name2 AS
            cte_pattern = r'\b([A-Z0-9_]+)\s+AS\s*\('
            cte_matches = re.findall(cte_pattern, with_clause)
            cte_names = {name.lower() for name in cte_matches}
            logger.debug(f"Found CTE names: {cte_names}")
    
    # Extract table names from FROM and JOIN clauses
    # Pattern: FROM table_name or JOIN table_name
    # Handle schema.table_name format
    table_pattern = r'\b(?:FROM|JOIN)\s+(?:[A-Z0-9_]+\.)?([A-Z0-9_]+)\b'
    table_matches = re.findall(table_pattern, sql_upper)
    
    # Convert to lowercase and filter out CTEs
    tables = [name.lower() for name in table_matches if name.lower() not in cte_names]
    
    # Return unique table names
    return list(set(tables))


def _remove_all_functions(expr: str) -> str:
    """
    Recursively remove all function calls from expression.
    
    Handles nested functions by removing them from outside in:
    - Input: "SUM(COALESCE(revenue, 0))"
    - Step 1: "COALESCE(revenue, 0)"  (removed SUM)
    - Step 2: "revenue, 0"  (removed COALESCE)
    - Output: "revenue, 0"
    
    Args:
        expr: SQL expression string (uppercase recommended)
    
    Returns:
        Expression with all function calls removed, leaving only arguments
    """
    max_iterations = 20  # Prevent infinite loops
    iteration = 0
    
    while iteration < max_iterations:
        iteration += 1
        # Find function pattern: FUNC_NAME(arguments)
        func_match = re.search(r'([A-Z_][A-Z0-9_]*)\s*\(', expr)
        if not func_match:
            break
        
        # Find matching closing parenthesis (handle nested parentheses)
        start_pos = func_match.end() - 1  # Position of opening (
        paren_count = 0
        end_pos = start_pos
        
        for i in range(start_pos, len(expr)):
            if expr[i] == '(':
                paren_count += 1
            elif expr[i] == ')':
                paren_count -= 1
                if paren_count == 0:
                    end_pos = i
                    break
        
        if paren_count != 0:
            # Unmatched parentheses - stop processing
            break
        
        # Extract function arguments (content between parentheses)
        func_args = expr[start_pos + 1:end_pos]
        
        # Replace function call with just its arguments
        expr = expr[:func_match.start()] + func_args + expr[end_pos + 1:]
    
    return expr


def _extract_column_identifiers(text: str) -> set:
    """
    Extract column identifiers from text (functions already removed).
    
    Pattern: identifier starts with letter/underscore, followed by alphanumeric/underscore
    Filters: SQL keywords, function names, literals
    Handles table.column format (extracts only column part)
    
    Args:
        text: SQL text with functions removed (uppercase recommended)
    
    Returns:
        Set of column names (lowercase)
    """
    columns = set()
    
    # First, extract table.column patterns and extract only the column part
    # Pattern: identifier.identifier (table.column or schema.table.column)
    table_col_pattern = r'\b([A-Z_][A-Z0-9_]*\.[A-Z_][A-Z0-9_]*(?:\.[A-Z_][A-Z0-9_]*)?)\b'
    table_col_matches = re.findall(table_col_pattern, text, re.IGNORECASE)
    
    # Extract column names from table.column patterns (last part after dot)
    for match in table_col_matches:
        parts = match.split('.')
        col_name = parts[-1]  # Last part is the column
        if len(col_name) > 1:  # At least 2 characters
            columns.add(col_name.lower())
    
    # Remove table.column patterns from text to avoid double extraction
    text_no_table_col = re.sub(table_col_pattern, '', text)
    
    # Pattern for simple column identifiers (not table.column)
    # Starts with letter or underscore, followed by alphanumeric/underscore
    identifier_pattern = r'\b([A-Z_][A-Z0-9_]*)\b'
    matches = re.findall(identifier_pattern, text_no_table_col, re.IGNORECASE)
    
    # SQL keywords and function names to exclude
    sql_exclusions = {
        # SQL keywords
        'AND', 'OR', 'NOT', 'IN', 'LIKE', 'ILIKE', 'BETWEEN', 'IS', 'NULL',
        'TRUE', 'FALSE', 'SELECT', 'FROM', 'WHERE', 'GROUP', 'BY', 'ORDER',
        'HAVING', 'LIMIT', 'OFFSET', 'ASC', 'DESC', 'AS', 'CASE', 'WHEN',
        'THEN', 'ELSE', 'END', 'DISTINCT',
        # SQL functions
        'SUM', 'COUNT', 'AVG', 'MAX', 'MIN', 'COALESCE', 'NULLIF',
        'DATE_TRUNC', 'DATEADD', 'CAST', 'EXTRACT', 'CURRENT_DATE',
        'CURRENT_TIME', 'CURRENT_TIMESTAMP', 'SUBSTRING', 'TRIM', 'UPPER', 'LOWER',
        # SQL operators (as words) - includes plural forms for function parameters
        'DATE', 'MONTH', 'YEAR', 'WEEK', 'DAY', 'TIME', 'HOUR', 'MINUTE', 'SECOND',
        'DAYS', 'HOURS', 'MONTHS', 'YEARS', 'WEEKS', 'MINUTES', 'SECONDS'
    }
    
    for match in matches:
        match_upper = match.upper()
        
        # Exclude SQL keywords and functions
        if match_upper in sql_exclusions:
            continue
        
        # Exclude numeric literals
        if match.isdigit():
            continue
        
        # Valid column identifier (must be at least 2 characters to avoid single letter false positives)
        if len(match) > 1:
            columns.add(match.lower())
    
    return columns


def _split_by_comma_respecting_parens(text: str) -> list:
    """
    Split text by commas, but don't split inside parentheses.
    
    Example:
    - Input: "col1, SUM(COALESCE(col2, 0)), col3"
    - Output: ["col1", "SUM(COALESCE(col2, 0))", "col3"]
    
    Args:
        text: SQL text to split
    
    Returns:
        List of items split by comma, respecting parentheses
    """
    items = []
    current_item = ""
    paren_depth = 0
    
    for char in text:
        if char == '(':
            paren_depth += 1
            current_item += char
        elif char == ')':
            paren_depth -= 1
            current_item += char
        elif char == ',' and paren_depth == 0:
            if current_item.strip():
                items.append(current_item.strip())
            current_item = ""
        else:
            current_item += char
    
    if current_item.strip():
        items.append(current_item.strip())
    
    return items


def _extract_columns_from_sql(sql_text: str) -> List[str]:
    """
    Extract column references from SQL query.
    
    Extracts base column names from SELECT, WHERE, and HAVING clauses only.
    ORDER BY and GROUP BY validation is deferred to LLM semantic validation because
    these clauses often contain aliases, expressions, and complex references that Python
    regex cannot reliably distinguish from actual column names.
    
    This is used for fast Python validation - catches clear violations before expensive
    LLM validation. LLM validation handles complex cases (aliases, ORDER BY, GROUP BY).
    
    Handles:
    - Schema-qualified columns (table.column)
    - Function calls (SUM(column), COALESCE(col1, col2))
    - Nested functions (SUM(COALESCE(revenue, 0)))
    - Alias references (excludes aliases, returns base columns from SELECT)
    - CASE statements
    - Complex expressions with operators
    
    Note: This extracts base column names, not aliases. For example, 
    "SELECT revenue AS rev" will extract "revenue", not "rev".
    ORDER BY/GROUP BY validation is deferred to LLM semantic validation.
    
    Args:
        sql_text: SQL query string to parse
    
    Returns:
        List of unique base column names referenced in SELECT/WHERE/HAVING clauses
    
    Example:
        >>> sql = "SELECT revenue, SUM(COALESCE(cost, 0)) FROM vendors WHERE revenue > 0 ORDER BY rpi"
        >>> columns = _extract_columns_from_sql(sql)
        >>> print(columns)
        ['revenue', 'cost']
        # Note: 'rpi' from ORDER BY is not extracted (deferred to LLM validation)
    """
    sql_upper = sql_text.upper()
    columns = set()
    
    # Extract from SELECT clause (base columns, not aliases)
    select_match = re.search(r'\bSELECT\s+([^\n\r]+?)\s+FROM', sql_upper, re.DOTALL | re.IGNORECASE)
    if select_match:
        select_clause = select_match.group(1)
        # Split by comma respecting parentheses
        select_items = _split_by_comma_respecting_parens(select_clause)
        for item in select_items:
            # Remove AS alias part
            item = re.sub(r'\s+AS\s+[A-Z0-9_]+', '', item, flags=re.IGNORECASE)
            # Recursively remove all functions
            item_no_funcs = _remove_all_functions(item)
            # Extract column identifiers
            cols = _extract_column_identifiers(item_no_funcs)
            columns.update(cols)
    
    # Note: ORDER BY and GROUP BY validation is skipped - deferred to LLM semantic validation
    # These clauses often contain aliases, expressions, and complex references that Python
    # regex cannot reliably distinguish from actual column names. LLM validation handles these.
    
    # Extract from WHERE/HAVING conditions
    for clause_type in ['WHERE', 'HAVING']:
        clause_pattern = rf'\b{clause_type}\s+([^\n\r]+?)(?:\s+GROUP|\s+ORDER|\s+HAVING|\s+LIMIT|$)'
        clause_matches = re.findall(clause_pattern, sql_upper, re.IGNORECASE)
        for match in clause_matches:
            # Remove functions and extract columns
            match_no_funcs = _remove_all_functions(match)
            cols = _extract_column_identifiers(match_no_funcs)
            columns.update(cols)
    
    return list(columns)


def _validate_tables_columns(
    sql_query: str,
    metadata_context: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Validate that SQL query uses only authorized tables and columns.
    
    This performs fast, deterministic Python validation by extracting table and column
    names from SQL and comparing against allowed lists. This catches 80% of violations
    before expensive LLM validation, providing fast fail for unauthorized access.
    
    Validation Strategy:
    - Extracts tables from FROM/JOIN clauses (excludes CTE names)
    - Extracts columns from SELECT/WHERE/HAVING clauses only (excludes aliases)
    - ORDER BY and GROUP BY validation is deferred to LLM semantic validation
    - Compares against allowed_tables and allowed_columns from metadata_context
    - Returns fast failure if unauthorized resources detected
    
    Note: This validation uses regex and handles common cases. ORDER BY and GROUP BY
    clauses often contain aliases, expressions, and complex references that Python regex
    cannot reliably distinguish from actual column names, so validation of these clauses
    is deferred to LLM semantic validation. Complex edge cases (CTE disambiguation,
    nested aliases, ORDER BY/GROUP BY expressions) are handled by LLM validation which
    is only called if this validation passes.
    
    Args:
        sql_query: Generated SQL query to validate
        metadata_context: Metadata with allowed_tables and allowed_columns
    
    Returns:
        Authorization result dict:
            - authorized: bool - whether tables/columns are authorized
            - message: str - authorization message
            - violations: list - list of violations if any
    """
    violations = []
    
    # Extract allowed tables from metadata context
    allowed_tables_raw = metadata_context.get("allowed_tables", [])
    allowed_tables = set()
    
    for table in allowed_tables_raw:
        if isinstance(table, dict):
            table_name = table.get("table_name", "").lower()
            if table_name:
                allowed_tables.add(table_name)
                # Also add without schema if schema-qualified
                if '.' in table_name:
                    allowed_tables.add(table_name.split('.')[-1])
        elif isinstance(table, str):
            table_name = table.lower()
            allowed_tables.add(table_name)
            if '.' in table_name:
                allowed_tables.add(table_name.split('.')[-1])
    
    # Extract allowed columns from metadata context
    allowed_columns = set()
    for table in allowed_tables_raw:
        if isinstance(table, dict):
            columns = table.get("columns", [])
            for col in columns:
                if isinstance(col, str):
                    allowed_columns.add(col.lower())
    
    logger.debug(f"Allowed tables: {allowed_tables}")
    logger.debug(f"Allowed columns: {allowed_columns}")
    
    # Extract tables from SQL
    sql_tables = _extract_tables_from_sql(sql_query)
    logger.debug(f"[VALIDATION] Extracted SQL tables: {sql_tables}")
    logger.info(f"[VALIDATION] Found {len(sql_tables)} table(s) in SQL query")
    
    # Validate tables (if allowed_tables is specified)
    if allowed_tables:
        logger.debug(f"[VALIDATION] Checking against {len(allowed_tables)} allowed table(s)")
        unauthorized_tables = [t for t in sql_tables if t not in allowed_tables]
        if unauthorized_tables:
            violations.append(f"Unauthorized tables: {', '.join(unauthorized_tables)}")
            logger.warning(f"[VALIDATION] Unauthorized tables detected: {unauthorized_tables}")
            logger.warning(f"[VALIDATION] Allowed tables: {list(allowed_tables)}")
    else:
        logger.debug("[VALIDATION] No allowed_tables specified - skipping table validation")
    
    # Extract columns from SQL
    sql_columns = _extract_columns_from_sql(sql_query)
    logger.debug(f"[VALIDATION] Extracted SQL columns: {sql_columns}")
    logger.info(f"[VALIDATION] Found {len(sql_columns)} column reference(s) in SQL query")
    
    # Validate columns (if allowed_columns is specified and not empty)
    if allowed_columns:
        logger.debug(f"[VALIDATION] Checking against {len(allowed_columns)} allowed column(s)")
        unauthorized_columns = [c for c in sql_columns if c not in allowed_columns]
        if unauthorized_columns:
            # Some columns might be functions or SQL keywords - filter common ones
            sql_keywords = {'date', 'month', 'year', 'week', 'day', 'time', 'count', 'sum', 'avg', 'max', 'min'}
            unauthorized_columns = [c for c in unauthorized_columns if c not in sql_keywords]
            
            if unauthorized_columns:
                violations.append(f"Unauthorized columns: {', '.join(unauthorized_columns)}")
                logger.warning(f"[VALIDATION] Unauthorized columns detected: {unauthorized_columns}")
                logger.debug(f"[VALIDATION] Allowed columns: {list(allowed_columns)[:20]}..." if len(allowed_columns) > 20 else f"[VALIDATION] Allowed columns: {list(allowed_columns)}")
    else:
        logger.debug("[VALIDATION] No allowed_columns specified - skipping column validation")
    
    # Return result
    if violations:
        logger.warning(f"[VALIDATION] Python table/column validation FAILED with {len(violations)} violation(s)")
        return {
            "authorized": False,
            "message": f"Query uses unauthorized resources: {'; '.join(violations)}",
            "violations": violations
        }
    
    logger.info("[VALIDATION] Python table/column validation PASSED - all tables and columns are authorized")
    return {
        "authorized": True,
        "message": "Query uses only authorized tables and columns",
        "violations": []
    }


# ============================================================================
# LLM-Based Validation
# ============================================================================

def _extract_json_from_llama_response(response_text: str) -> dict:
    """
    Robust JSON extraction from Llama 4 Scout response (optimized for Llama output patterns).
    
    This function is specifically tuned for Llama's output characteristics, handling:
    - Markdown code blocks (```json or ```)
    - Leading/trailing explanatory text (Llama sometimes adds context)
    - Preambles before JSON
    - Trailing text after JSON
    - Various whitespace patterns
    - Multiple JSON-like patterns
    
    Uses pattern matching to find {"authorized": ...} structure for reliable extraction.
    
    Args:
        response_text: Raw response from Llama model
        
    Returns:
        Parsed JSON dict
        
    Raises:
        ValueError: If no valid JSON found or parsing fails
    """
    response_text = response_text.strip()
    original_length = len(response_text)
    
    # First, try to extract from markdown code blocks (common Llama pattern)
    if '```' in response_text:
        # Extract content between ```json and ``` or between ``` and ```
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1).strip()
            logger.debug("Extracted JSON from markdown code block")
    
    # Try to find JSON object pattern: {"authorized": ...}
    # This is more specific and handles cases where Llama adds text before/after
    json_pattern = r'\{\s*"authorized"\s*:\s*(?:true|false)'
    pattern_match = re.search(json_pattern, response_text, re.IGNORECASE)
    
    if pattern_match:
        # Found the start of our expected JSON structure
        start_pos = pattern_match.start()
        # Find the matching closing brace
        brace_count = 0
        end_pos = start_pos
        
        for i in range(start_pos, len(response_text)):
            if response_text[i] == '{':
                brace_count += 1
            elif response_text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_pos = i + 1
                    break
        
        if end_pos > start_pos:
            json_text = response_text[start_pos:end_pos]
            logger.debug(f"Extracted JSON using pattern matching (start={start_pos}, end={end_pos})")
        else:
            # Fallback: find first { and last }
            first_brace = response_text.find('{')
            last_brace = response_text.rfind('}')
            if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                json_text = response_text[first_brace:last_brace + 1]
                logger.debug("Extracted JSON using brace matching (fallback)")
            else:
                raise ValueError("Could not find complete JSON object in response")
    else:
        # Fallback: find first { and last } (handle cases without "authorized" pattern)
        first_brace = response_text.find('{')
        last_brace = response_text.rfind('}')
        
        if first_brace == -1 or last_brace == -1:
            logger.error(f"No valid JSON braces found in response (length: {original_length})")
            logger.error(f"Response preview: {response_text[:500]}")
            raise ValueError(f"No valid JSON found in response: {response_text[:200]}")
        
        json_text = response_text[first_brace:last_brace + 1]
        logger.debug("Extracted JSON using brace matching")
    
    # Clean up whitespace (Llama sometimes adds extra whitespace)
    json_text = json_text.strip()
    
    # Log extraction details
    removed_before = len(response_text) - len(json_text)
    if removed_before > 0:
        logger.debug(f"Removed {removed_before} characters before/after JSON")
    
    try:
        parsed = json.loads(json_text)
        logger.debug(f"Successfully parsed JSON with keys: {list(parsed.keys()) if isinstance(parsed, dict) else type(parsed)}")
        return parsed
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        logger.error(f"Attempted to parse (first 500 chars): {json_text[:500]}")
        logger.error(f"Full response text (first 1000 chars): {response_text[:1000]}")
        raise ValueError(f"Invalid JSON in response: {str(e)}")


def _extract_json_from_response(response_text: str) -> dict:
    """
    Robust JSON extraction from LLM response (wrapper for Llama-optimized extraction).
    
    This is kept for backward compatibility. Internally uses Llama-optimized extraction
    which handles Llama 4 Scout output patterns effectively.
    
    Args:
        response_text: Raw response from LLM
        
    Returns:
        Parsed JSON dict
        
    Raises:
        ValueError: If no valid JSON found or parsing fails
    """
    return _extract_json_from_llama_response(response_text)


def _build_user_message(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any]
) -> str:
    """
    Build user message with all data for validation.
    
    This function builds the data portion of the validation message.
    The validation system prompt and fewshots are included separately
    when building the complete validation message.
    
    Args:
        sql_query: Generated SQL to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Execution constraints
    
    Returns:
        Formatted user message with validation data
    """
    # Extract contexts
    allowed_tables = metadata_context.get("allowed_tables", [])
    semantic_context = metadata_context.get("semantic_context", {})
    max_rows = execution_context.get("max_rows", 5000)
    
    # Format allowed tables
    formatted_tables = []
    for table in allowed_tables:
        if isinstance(table, dict):
            table_name = table.get("table_name", "")
            columns = table.get("columns", [])
            formatted_tables.append(f"  - Table: {table_name}")
            if columns:
                formatted_tables.append(f"    Columns: {', '.join(columns)}")
        else:
            formatted_tables.append(f"  - {table}")
    
    tables_list = "\n".join(formatted_tables) if formatted_tables else "  - None specified"
    
    # Format columns (reference table definitions)
    columns_list = "  See table definitions above"
    
    # Format semantic context
    if semantic_context:
        semantic_items = [f"  - {key}: {value}" for key, value in semantic_context.items()]
        semantic_list = "\n".join(semantic_items)
    else:
        semantic_list = "  - None provided"
    
    # Build user message
    user_message = f"""Validate this SQL query:

USER QUESTION:
{user_question}

SQL QUERY:
```sql
{sql_query}
```

ALLOWED TABLES:
{tables_list}

ALLOWED COLUMNS:
{columns_list}

SEMANTIC CONTEXT:
{semantic_list}

CONSTRAINTS:
- Max rows: {max_rows}

Respond with JSON only - no explanations, no markdown, just the JSON object."""
    
    return user_message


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
    Extract text content from Agent response (reused from generate_sql.py pattern).
    
    Handles various response formats from Strands Agent, following the same
    pattern as SQL generation for consistency.
    
    Args:
        response: Response from Strands Agent (can be AgentResult, str, dict, object, etc.)
    
    Returns:
        Extracted text content as string with markdown code blocks removed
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
        content = re.sub(r'```json\s*', '', content)
        content = re.sub(r'```\s*$', '', content)
        content = content.strip()
    
    return content if isinstance(content, str) else str(content).strip()


def _build_validation_message(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any],
    validation_system: str,
    validation_fewshots: str = ""
) -> str:
    """
    Build complete validation message for QueryExec Agent.
    
    Since the Agent's system prompt is for SQL generation, we include
    validation instructions (system prompt + fewshots) in the user message
    along with the SQL query and context to validate.
    
    Args:
        sql_query: Generated SQL to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Execution constraints
        validation_system: Validation system prompt (from validation_system.md)
        validation_fewshots: Validation fewshot examples (from validation_fewshots.md)
    
    Returns:
        Complete validation message with instructions and data
    """
    # Build the data portion
    user_message = _build_user_message(
        sql_query=sql_query,
        user_question=user_question,
        metadata_context=metadata_context,
        execution_context=execution_context
    )
    
    # Combine validation system prompt + fewshots + user message
    validation_message = validation_system
    
    if validation_fewshots:
        validation_message += "\n\n=== EXAMPLES FOR REFERENCE ===\n\n" + validation_fewshots
    
    validation_message += "\n\n---\n\n" + user_message
    
    return validation_message


async def validate_sql_with_llm(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any] = None,
    prompts: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Validate SQL query using QueryExec Agent for semantic validation.
    
    This provides intelligent semantic validation using the QueryExec Agent that understands:
    - CTE vs table disambiguation (Python regex can't distinguish CTE names from actual tables)
    - Alias vs column disambiguation (Python regex can't distinguish aliases from base columns)
    - Intent matching: Does SQL answer the user's question correctly?
    - Grounding compliance: Do filters, aggregations, formulas match requirements?
    
    Note: Python already handled:
    - Security checks (SELECT-only, dangerous keywords)
    - Basic table/column list validation (regex-based extraction and comparison)
    
    LLM validation is only called for semantic edge cases that Python can't handle deterministically.
    
    Args:
        sql_query: Generated SQL query to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Optional execution constraints
        prompts: Optional dict containing validation_system prompt
    
    Returns:
        Dict containing:
            - authorized: bool
            - authorization_message: str
            - validation_result: detailed breakdown from LLM
            - confidence_score: float (0-1)
            - llm_used: bool
    """
    execution_context = execution_context or {}
    
    try:
        # Get validation prompts
        if prompts and "validation_system" in prompts:
            validation_system = prompts["validation_system"]
            validation_fewshots = prompts.get("validation_fewshots", "")
        else:
            # Fallback: try to load from tool module
            logger.warning("No validation prompts provided, attempting to load from tool module")
            try:
                from agents.queryexec.tool import _load_validation_prompts
                validation_system, validation_fewshots = _load_validation_prompts()
            except Exception as e:
                logger.error(f"Failed to load validation prompts: {e}")
                # Fallback system prompt (simplified)
                validation_system = """You validate SQL queries for semantic correctness. Python already handled security checks and table/column list validation.

CRITICAL: Output ONLY valid JSON. No explanations, no markdown, just JSON.

Required format:
{"authorized": true, "authorization_message": "brief reason"}
OR
{"authorized": false, "authorization_message": "brief reason"}

Your job:
1. Verify SQL uses authorized tables (ignore CTE names like data_range, date_range)
2. Verify SQL uses authorized columns (ignore aliases)
3. Verify SQL matches user intent (answers the question)
4. Verify SQL implements required grounding components (if specified)

Return ONLY the JSON object, nothing else."""
                validation_fewshots = ""
        
        # Get QueryExec Agent (same one used for SQL generation)
        from agents.queryexec.generate_sql import _get_queryexec_agent
        agent = _get_queryexec_agent()
        if not agent:
            logger.error("QueryExec Agent not available for validation")
            return {
                "authorized": False,
                "authorization_message": "LLM validation unavailable, query blocked for safety",
                "validation_result": {
                    "security_check": {"passed": False, "issues": ["Agent unavailable"]},
                    "semantic_check": {"passed": False, "issues": ["Could not perform semantic check"]},
                    "logical_check": {"passed": False, "issues": ["Could not perform logical check"]}
                },
                "confidence_score": 0.0,
                "llm_used": False
            }
        
        # Build complete validation message (includes validation prompts + data)
        validation_message = _build_validation_message(
            sql_query=sql_query,
            user_question=user_question,
            metadata_context=metadata_context,
            execution_context=execution_context,
            validation_system=validation_system,
            validation_fewshots=validation_fewshots
        )
        
        logger.info("Invoking QueryExec Agent for SQL semantic validation...")
        logger.debug(f"Validation message length: {len(validation_message)} chars")
        
        # Call Agent (Agent handles LLM interaction internally)
        response = agent(validation_message)
        
        # Extract response text from Agent
        response_text = _extract_agent_response_text(response)
        
        logger.debug(f"Agent response length: {len(response_text)} chars")
        logger.debug(f"Agent response preview (first 500 chars): {response_text[:500]}")
        
        if not response_text:
            logger.error("Agent returned empty validation response")
            return {
                "authorized": False,
                "authorization_message": "LLM returned empty response. Query blocked for safety.",
                "validation_result": {
                    "security_check": {"passed": False, "issues": ["Empty response"]},
                    "semantic_check": {"passed": False, "issues": ["Empty response"]},
                    "logical_check": {"passed": False, "issues": ["Empty response"]}
                },
                "confidence_score": 0.0,
                "llm_used": True
            }
        
        # Parse JSON response using Llama-optimized extraction
        try:
            validation_result = _extract_json_from_llama_response(response_text)
            
            # Ensure result is a dict
            if not isinstance(validation_result, dict):
                logger.error(f"Agent returned non-dict type: {type(validation_result)}")
                raise ValueError(f"Response is not a JSON object: {type(validation_result)}")
            
            # Ensure required fields exist
            if "authorized" not in validation_result:
                logger.error("Response missing 'authorized' field")
                logger.error(f"Available fields: {list(validation_result.keys())}")
                validation_result["authorized"] = False
                validation_result["authorization_message"] = "Validation failed: Invalid response format"
            
            # Ensure authorization_message exists (required by caller)
            if "authorization_message" not in validation_result:
                logger.warning("Response missing 'authorization_message' field, adding default")
                validation_result["authorization_message"] = (
                    "Query authorized" if validation_result.get("authorized", False) 
                    else "Query not authorized"
                )
            
            # Add metadata
            validation_result["llm_used"] = True
            validation_result["llm_validation_method"] = "queryexec-agent"
            
            logger.info(f"LLM validation result: authorized={validation_result['authorized']}")
            
            return validation_result
            
        except ValueError as e:
            logger.error(f"JSON extraction failed: {e}")
            logger.error(f"Full response text: {response_text}")
            
            # Return safe failure
            return {
                "authorized": False,
                "authorization_message": f"JSON parsing failed: {str(e)}. Query blocked for safety.",
                "validation_result": {
                    "security_check": {"passed": False, "issues": ["JSON parse error"]},
                    "semantic_check": {"passed": False, "issues": ["Could not parse response"]},
                    "logical_check": {"passed": False, "issues": ["Could not parse response"]}
                },
                "confidence_score": 0.0,
                "llm_used": True,
                "error": f"JSON parsing failed: {str(e)}"
            }
        
    except Exception as e:
        logger.error(f"LLM validation failed: {e}", exc_info=True)
        # On error, block for safety
        return {
            "authorized": False,
            "authorization_message": f"SQL validation failed: {str(e)}. Query blocked for safety.",
            "validation_result": {
                "security_check": {"passed": False, "issues": [str(e)]},
                "semantic_check": {"passed": False, "issues": ["Validation error"]},
                "logical_check": {"passed": False, "issues": ["Validation error"]}
            },
            "confidence_score": 0.0,
            "llm_used": False,
            "error": str(e)
        }


# ============================================================================
# Factory Functions
# ============================================================================

def authorize_sql(sql_query: str, metadata_context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Perform basic Python safety validation on SQL query.
    
    This function provides fast security checks (first stage of validation):
    - SELECT-only enforcement (including WITH...SELECT)
    - Dangerous keyword blocking (DROP, DELETE, UPDATE, etc.)
    
    Architecture:
    - Called first in the authorization flow (Stage 1)
    - Fails fast on obvious security violations (< 1ms)
    - If this passes, table/column validation follows (Stage 2)
    - LLM semantic validation only called if both Python stages pass (Stage 3)
    
    Args:
        sql_query: Generated SQL query to validate
        metadata_context: Metadata context (for logging only)
    
    Returns:
        Authorization result dict:
            - authorized: bool - whether basic safety checks passed
            - message: str - authorization message
            - violations: list - list of violations if any
    """
    authorizer = SQLAuthorizer(metadata_context)
    result = authorizer.authorize(sql_query)
    
    logger.info(f"Python authorization result: {result['authorized']}")
    if not result['authorized']:
        logger.warning(f"Authorization failed: {result['message']}")
        logger.warning(f"Violations: {result['violations']}")
    
    return result


async def authorize_sql_hybrid(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any] = None,
    prompts: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Hybrid SQL authorization: Python checks first (fast fail), then LLM semantic validation (edge cases).
    
    Three-stage validation approach:
    1. Python safety checks (fast, deterministic, < 1ms): SELECT-only, dangerous keywords
    2. Python table/column validation (fast, deterministic, < 1ms): Extract and validate tables/columns
    3. LLM semantic validation (comprehensive, 1-2s, only if Python passes): CTE disambiguation, alias handling, intent matching
    
    Uses Llama 4 Scout for semantic validation including:
    - CTE vs table disambiguation (Python regex can't distinguish)
    - Alias vs column disambiguation (Python regex can't distinguish)
    - Intent matching (does SQL answer the question?)
    - Business logic validation (formulas, aggregations match requirements)
    
    Args:
        sql_query: Generated SQL query to validate
        user_question: Original user question for intent matching
        metadata_context: Metadata with allowed tables/columns
        execution_context: Optional execution constraints
        prompts: Optional validation prompts (loaded in tool.py)
    
    Returns:
        Authorization result:
            - authorized: bool
            - authorization_message: str
            - validation_result: detailed breakdown from LLM (if LLM was called)
            - confidence_score: float (if LLM was called)
            - llm_used: bool
    """
    execution_context = execution_context or {}
    
    # Check if SQL validation is enabled (feature flag)
    try:
        from shared.model_config import get_sql_validation_enabled
        sql_validation_enabled = get_sql_validation_enabled()
    except Exception as e:
        logger.warning(f"Failed to get SQL validation feature flag: {e}, defaulting to enabled")
        sql_validation_enabled = True
    
    logger.info("[VALIDATION] Starting hybrid SQL validation (Python checks + LLM semantic validation)")
    logger.info(f"[VALIDATION] SQL validation enabled: {sql_validation_enabled}")
    logger.info(f"[VALIDATION] SQL query length: {len(sql_query)} chars")
    logger.info(f"[VALIDATION] User question: {user_question[:100]}..." if len(user_question) > 100 else f"[VALIDATION] User question: {user_question}")
    
    # Step 1: Python safety check (fast fail on obvious security violations)
    logger.info("[VALIDATION] Step 1: Performing Python safety checks")
    python_check = authorize_sql(sql_query, metadata_context)
    if not python_check["authorized"]:
        logger.warning(f"[VALIDATION] Python safety check FAILED: {python_check['message']}")
        logger.warning(f"[VALIDATION] Violations: {python_check.get('violations', [])}")
        logger.info("[VALIDATION] Validation terminated at Python safety check (fast fail)")
        # Convert to expected format for consistency
        return {
            "authorized": False,
            "authorization_message": python_check.get("message", "Python safety check failed"),
            "validation_result": {
                "security_check": {"passed": False, "issues": python_check.get("violations", [])},
                "python_validation": {"passed": False, "stage": "safety_check"}
            },
            "confidence_score": 0.0,
            "llm_used": False
        }
    
    logger.info("[VALIDATION] Python safety check PASSED")
    
    # Step 2: Python table/column validation (fast fail on unauthorized resources)
    logger.info("[VALIDATION] Step 2: Performing Python table/column validation")
    table_col_check = _validate_tables_columns(sql_query, metadata_context)
    if not table_col_check["authorized"]:
        logger.warning(f"[VALIDATION] Python table/column validation FAILED: {table_col_check['message']}")
        logger.warning(f"[VALIDATION] Violations: {table_col_check.get('violations', [])}")
        logger.info("[VALIDATION] Validation terminated at Python table/column check (fast fail)")
        # Convert to expected format for consistency
        return {
            "authorized": False,
            "authorization_message": table_col_check.get("message", "Python table/column validation failed"),
            "validation_result": {
                "security_check": {"passed": True},
                "table_column_check": {"passed": False, "issues": table_col_check.get("violations", [])},
                "python_validation": {"passed": False, "stage": "table_column_check"}
            },
            "confidence_score": 0.0,
            "llm_used": False
        }
    
    logger.info("[VALIDATION] Python table/column validation PASSED")
    
    # Step 3: LLM semantic validation (only if Python checks pass and validation is enabled)
    if not sql_validation_enabled:
        logger.info("[VALIDATION] Step 3: LLM semantic validation SKIPPED (feature flag disabled)")
        logger.info("[VALIDATION] SQL validation is disabled - authorizing based on Python checks only")
        # Return authorized result based on Python checks only
        return {
            "authorized": True,
            "authorization_message": "Query authorized (SQL validation disabled - Python checks passed)",
            "validation_result": {
                "security_check": {"passed": True},
                "table_column_check": {"passed": True},
                "python_validation": {"passed": True, "safety_check": True, "table_column_check": True},
                "llm_validation": {"skipped": True, "reason": "feature_flag_disabled"}
            },
            "confidence_score": 0.8,  # Lower confidence since LLM validation was skipped
            "llm_used": False
        }
    
    # This handles CTE disambiguation, alias handling, intent matching, business logic
    logger.info("[VALIDATION] Step 3: Performing LLM semantic validation (QueryExec Agent)")
    logger.info("[VALIDATION] Python checks passed - proceeding to LLM validation")
    llm_result = await validate_sql_with_llm(
        sql_query=sql_query,
        user_question=user_question,
        metadata_context=metadata_context,
        execution_context=execution_context,
        prompts=prompts
    )
    
    authorized = llm_result.get('authorized', False)
    logger.info(f"[VALIDATION] LLM validation complete: authorized={authorized}")
    if authorized:
        logger.info(f"[VALIDATION] Authorization message: {llm_result.get('authorization_message', 'N/A')[:200]}")
    else:
        logger.warning(f"[VALIDATION] Authorization message: {llm_result.get('authorization_message', 'N/A')[:200]}")
    
    # Add Python validation metadata to LLM result
    if "validation_result" not in llm_result:
        llm_result["validation_result"] = {}
    llm_result["validation_result"]["python_validation"] = {
        "passed": True,
        "safety_check": True,
        "table_column_check": True
    }
    
    logger.info(f"[VALIDATION] Final validation result: authorized={authorized}, llm_used={llm_result.get('llm_used', False)}")
    
    return llm_result
