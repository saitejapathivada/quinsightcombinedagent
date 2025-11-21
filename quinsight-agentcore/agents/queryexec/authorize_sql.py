"""
SQL Authorization Module

This module validates generated SQL queries using a hybrid approach that combines
fast Python-based security checks with LLM-powered semantic validation.

Hybrid Validation Approach:
    1. Python Validation (Security Gate - <1ms):
       - Fast keyword checking (blocks dangerous operations)
       - SELECT-only enforcement
       - Table/column allowlist validation
       - Fails fast on obvious security violations
    
    2. LLM Validation (Semantic Check - ~1-2s):
       - Intent matching: Does the SQL answer the user's question?
       - Logical correctness: Are JOINs, WHERE clauses correct?
       - Business logic validation: Does it make semantic sense?

Authorization Rules:
    1. Only SELECT queries are allowed (no DML/DDL operations)
    2. Only tables in allowed_tables can be accessed
    3. Only columns in allowed_columns can be used (if column restrictions specified)
    4. No dangerous SQL operations (DROP, DELETE, UPDATE, INSERT, etc.)
    5. SQL must semantically match user's intent (validated by LLM)

The module exports authorize_sql_hybrid() which is the recommended function for
production use, combining both Python and LLM validation for comprehensive security.

Architecture:
    - SQLAuthorizer class: Fast Python-based security validation
    - validate_sql_with_llm(): LLM-based semantic validation using Claude
    - authorize_sql_hybrid(): Combines both approaches for maximum security

Author: PTG Team
Last Updated: 2025-11-20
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
    Validates SQL queries against authorization rules from metadata context.
    
    This is the security gate that determines if a query should execute.
    """
    
    DANGEROUS_KEYWORDS = [
        'DROP', 'DELETE', 'UPDATE', 'INSERT', 'TRUNCATE', 'ALTER',
        'CREATE', 'GRANT', 'REVOKE', 'COPY', 'UNLOAD', 'MERGE', 'EXEC'
    ]
    
    def __init__(self, metadata_context: Dict[str, Any]):
        """
        Initialize authorizer with metadata context.
        
        Args:
            metadata_context: Metadata from input containing:
                - allowed_tables: List of authorized tables
                - semantic_context: Optional additional context
        """
        self.metadata_context = metadata_context
        self.allowed_tables = self._extract_allowed_tables()
        self.allowed_columns = self._extract_allowed_columns()
    
    def _extract_allowed_tables(self) -> Set[str]:
        """Extract set of allowed table names from metadata context."""
        tables = set()
        allowed_tables = self.metadata_context.get("allowed_tables", [])
        
        for table in allowed_tables:
            if isinstance(table, dict):
                table_name = table.get("table_name", "")
                if table_name:
                    tables.add(table_name.lower())
            elif isinstance(table, str):
                tables.add(table.lower())
        
        return tables
    
    def _extract_allowed_columns(self) -> Dict[str, Set[str]]:
        """
        Extract allowed columns per table from metadata context.
        
        Returns:
            Dict mapping table_name -> set of allowed column names
        """
        columns_per_table = {}
        allowed_tables = self.metadata_context.get("allowed_tables", [])
        
        for table in allowed_tables:
            if isinstance(table, dict):
                table_name = table.get("table_name", "").lower()
                columns = table.get("columns", [])
                if table_name and columns:
                    columns_per_table[table_name] = {col.lower() for col in columns}
        
        return columns_per_table
    
    def authorize(self, sql_query: str) -> Dict[str, Any]:
        """
        Validate SQL query against authorization rules.
        
        Args:
            sql_query: Generated SQL query to validate
        
        Returns:
            Dict containing:
                - authorized: bool - whether query is authorized
                - message: str - authorization message
                - violations: list - list of specific violations (if any)
        """
        violations = []
        
        # Rule 1: Must be SELECT only
        sql_upper = sql_query.upper().strip()
        if not sql_upper.startswith('SELECT'):
            return {
                "authorized": False,
                "message": "You are not authorized to execute this query. Only SELECT queries are allowed.",
                "violations": ["Query must start with SELECT"]
            }
        
        # Rule 2: No dangerous keywords
        for keyword in self.DANGEROUS_KEYWORDS:
            if f' {keyword} ' in f' {sql_upper} ' or sql_upper.endswith(f' {keyword}'):
                return {
                    "authorized": False,
                    "message": f"You are not authorized to execute this query. {keyword} operations are forbidden.",
                    "violations": [f"Forbidden keyword: {keyword}"]
                }
        
        # Rule 3: Verify all tables used are in allowed list
        tables_in_sql = self._extract_tables_from_sql(sql_query)
        
        if not tables_in_sql:
            logger.warning("Could not extract any tables from SQL")
        
        unauthorized_tables = []
        for table in tables_in_sql:
            table_lower = table.lower()
            # Check if table matches any allowed table
            if not any(
                table_lower == allowed or
                table_lower.endswith(f'.{allowed}') or
                allowed.endswith(f'.{table_lower}')
                for allowed in self.allowed_tables
            ):
                unauthorized_tables.append(table)
        
        if unauthorized_tables:
            return {
                "authorized": False,
                "message": f"You are not authorized to access the following tables: {', '.join(unauthorized_tables)}",
                "violations": [f"Unauthorized table: {t}" for t in unauthorized_tables]
            }
        
        # Rule 4: Verify columns (if column restrictions exist)
        if self.allowed_columns:
            columns_in_sql = self._extract_columns_from_sql(sql_query)
            
            # Group columns by their table
            for table in tables_in_sql:
                table_lower = table.lower()
                
                # Find matching allowed columns for this table
                allowed_for_table = None
                for allowed_table, allowed_cols in self.allowed_columns.items():
                    if (table_lower == allowed_table or 
                        table_lower.endswith(f'.{allowed_table}') or
                        allowed_table.endswith(f'.{table_lower}')):
                        allowed_for_table = allowed_cols
                        break
                
                if allowed_for_table:
                    # Check if any columns from this table are unauthorized
                    for col in columns_in_sql:
                        col_lower = col.lower()
                        # Skip wildcard - aggregate functions are already handled in _extract_columns_from_sql
                        # which extracts the column inside the aggregate (e.g., SUM(revenue) -> revenue)
                        if col_lower == '*':
                            continue
                        if col_lower not in allowed_for_table:
                            violations.append(f"Unauthorized column: {col} in table {table}")
            
            if violations:
                return {
                    "authorized": False,
                    "message": "You are not authorized to access some columns used in this query.",
                    "violations": violations
                }
        
        # All checks passed
        return {
            "authorized": True,
            "message": "Query authorized for execution",
            "violations": []
        }
    
    def _extract_tables_from_sql(self, sql: str) -> List[str]:
        """Extract table names from FROM and JOIN clauses."""
        pattern = r'\b(?:from|join)\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\b'
        tables = re.findall(pattern, sql, re.IGNORECASE)
        return list(set(tables))
    
    def _extract_columns_from_sql(self, sql: str) -> List[str]:
        """
        Extract column names from SELECT clause.
        
        Note: This is a best-effort extraction. Complex queries may not
        be fully parsed.
        
        Handles:
        - Aggregate functions: COUNT(*), SUM(column), AVG(column), etc.
        - Regular columns: column_name, table.column_name
        - Wildcards: *
        """
        # Extract SELECT clause (between SELECT and FROM)
        select_pattern = r'select\s+(.*?)\s+from'
        match = re.search(select_pattern, sql, re.IGNORECASE | re.DOTALL)
        
        if not match:
            return []
        
        select_clause = match.group(1)
        
        # Aggregate function patterns
        aggregate_patterns = [
            r'\b(count|sum|avg|min|max)\s*\([^)]*\)',
            r'\bcount\s*\(\s*\*\s*\)',  # COUNT(*)
        ]
        
        # Split by comma and extract column names
        columns = []
        for item in select_clause.split(','):
            item = item.strip()
            
            # Check if this is an aggregate function
            is_aggregate = False
            for pattern in aggregate_patterns:
                if re.search(pattern, item, re.IGNORECASE):
                    is_aggregate = True
                    # Extract column inside aggregate if present (e.g., SUM(revenue) -> revenue)
                    col_match = re.search(r'\(([^)]+)\)', item, re.IGNORECASE)
                    if col_match:
                        inner_col = col_match.group(1).strip()
                        # Remove table prefix if present
                        if '.' in inner_col:
                            inner_col = inner_col.split('.')[-1]
                        # Skip if it's just * (COUNT(*) case)
                        if inner_col != '*':
                            columns.append(inner_col.lower())
                    break
            
            if is_aggregate:
                continue
            
            # Handle regular columns
            # Remove aliases (AS column_alias)
            item = re.sub(r'\s+as\s+\w+', '', item, flags=re.IGNORECASE)
            
            # Skip wildcards
            if item.strip() == '*':
                continue
            
            # Extract column name (last word in expression)
            words = item.split()
            if words:
                col_name = words[-1]
                # Remove table prefixes (table.column -> column)
                if '.' in col_name:
                    col_name = col_name.split('.')[-1]
                # Remove parentheses and other SQL syntax
                col_name = re.sub(r'[()]', '', col_name)
                if col_name and col_name != '*':
                    columns.append(col_name.lower())
        
        return columns


# ============================================================================
# LLM-Based Validation
# ============================================================================

def _build_validation_prompt(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any],
    prompts: Optional[Dict[str, str]] = None
) -> str:
    """
    Build validation prompt for Claude.
    
    Args:
        sql_query: Generated SQL to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Execution constraints
        prompts: Optional dict containing loaded prompts:
            - validation_system: System prompt template
            - validation_fewshots: Few-shot examples
    
    Returns:
        Complete validation prompt
    """
    # Use prompts passed from tool.py (loaded there to match viz pattern)
    if prompts:
        template = prompts.get("validation_system", "")
        fewshots = prompts.get("validation_fewshots", "")
    else:
        # Fallback for backward compatibility (should not happen in normal flow)
        logger.warning("No prompts provided, using fallback")
        template = (
            "Validate the SQL query against the user's question and authorized tables.\n"
            "Respond with JSON: {{\"authorized\": true/false, \"authorization_message\": \"...\"}}\n"
            "User question: {user_question}\n"
            "SQL query: {sql_query}\n"
            "Allowed tables:\n{allowed_tables_list}\n"
            "Allowed columns:\n{allowed_columns_list}\n"
            "Semantic context:\n{semantic_context}\n"
            "Max rows: {max_rows}\n"
        )
        fewshots = ""
    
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
            formatted_tables.append(f"   - Table: {table_name}")
            if columns:
                formatted_tables.append(f"     Columns: {', '.join(columns)}")
        else:
            formatted_tables.append(f"   - {table}")
    
    tables_list = "\n".join(formatted_tables) if formatted_tables else "   - None specified"
    
    # Format columns
    columns_list = "   - See table definitions above"
    
    # Format semantic context
    if semantic_context:
        semantic_items = [f"   - {key}: {value}" for key, value in semantic_context.items()]
        semantic_list = "\n".join(semantic_items)
    else:
        semantic_list = "   - None provided"
    
    # Fill template
    prompt = template.format(
        user_question=user_question,
        sql_query=sql_query,
        allowed_tables_list=tables_list,
        allowed_columns_list=columns_list,
        semantic_context=semantic_list,
        max_rows=max_rows
    )
    
    # Append few-shot examples if available
    if fewshots:
        prompt = prompt + "\n\n=== EXAMPLES FOR REFERENCE ===\n\n" + fewshots
        logger.info("Added few-shot examples to validation prompt")
    
    return prompt


def _get_strands_model():
    """Get Strands model instance from query_executor module."""
    try:
        from agents.queryexec.query_executor import sql_generation_model
        return sql_generation_model
    except ImportError:
        logger.warning("Could not import model from query_executor")
        return None


async def validate_sql_with_llm(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any] = None,
    prompts: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Validate SQL query using Claude LLM for semantic and security analysis.
    
    This provides intelligent validation that understands:
    - Intent matching: Does SQL answer the question?
    - Logical correctness: Are JOINs, aggregations correct?
    - Business logic: Does it make sense?
    - Security: Are tables/columns authorized?
    
    Args:
        sql_query: Generated SQL query to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Optional execution constraints
    
    Returns:
        Dict containing:
            - authorized: bool
            - validation_result: detailed validation results
            - authorization_message: user-friendly message
            - confidence_score: float (0-1)
    """
    execution_context = execution_context or {}
    
    try:
        # Build validation prompt
        validation_prompt = _build_validation_prompt(
            sql_query=sql_query,
            user_question=user_question,
            metadata_context=metadata_context,
            execution_context=execution_context,
            prompts=prompts
        )
        
        # Get model
        model = _get_strands_model()
        if not model:
            logger.error("LLM model not available for validation")
            # Fall back to Python-only validation
            return {
                "authorized": False,
                "authorization_message": "LLM validation unavailable, query blocked for safety",
                "validation_result": {
                    "security_check": {"passed": False, "issues": ["LLM unavailable"]},
                    "semantic_check": {"passed": False, "issues": ["Could not perform semantic check"]},
                    "logical_check": {"passed": False, "issues": ["Could not perform logical check"]}
                },
                "confidence_score": 0.0,
                "llm_used": False
            }
        
        logger.info("Invoking Claude for SQL validation...")
        
        # Invoke Claude with validation prompt
        messages = [
            {
                "role": "user",
                "content": [{"text": "Please validate the SQL query above."}]
            }
        ]
        
        # Stream response from Claude
        response_text = ""
        async for event in model.stream(messages=messages, system_prompt=validation_prompt):
            if isinstance(event, dict):
                if 'contentBlockDelta' in event:
                    content_delta = event['contentBlockDelta']
                    if isinstance(content_delta, dict) and 'delta' in content_delta:
                        delta = content_delta['delta']
                        if isinstance(delta, dict) and 'text' in delta:
                            response_text += delta['text']
        
        if not response_text:
            raise ValueError("Claude returned empty validation response")
        
        # Parse JSON response from Claude
        response_text = response_text.strip()
        
        # Remove markdown code blocks if present
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            if len(lines) > 2:
                response_text = "\n".join(lines[1:-1]).strip()
        
        # Extract first valid JSON object (handle cases where Claude adds extra text after JSON)
        # Try to find the JSON object boundaries
        json_start = response_text.find('{')
        if json_start == -1:
            raise ValueError("No JSON object found in Claude response")
        
        # Find the matching closing brace
        brace_count = 0
        json_end = -1
        for i in range(json_start, len(response_text)):
            if response_text[i] == '{':
                brace_count += 1
            elif response_text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_end = i + 1
                    break
        
        if json_end == -1:
            # If we can't find matching braces, try parsing the whole thing
            json_text = response_text[json_start:]
        else:
            json_text = response_text[json_start:json_end]
        
        # Parse JSON
        try:
            validation_result = json.loads(json_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Claude validation response: {e}")
            logger.error(f"Response text: {response_text[:500]}")
            logger.error(f"Extracted JSON text: {json_text[:500]}")
            raise ValueError(f"Invalid JSON response from Claude: {e}")
        
        # Ensure required fields exist
        if "authorized" not in validation_result:
            logger.error("Claude response missing 'authorized' field")
            validation_result["authorized"] = False
            validation_result["authorization_message"] = "Validation failed: Invalid response format"
        
        # Add metadata
        validation_result["llm_used"] = True
        validation_result["llm_validation_method"] = "claude-3-sonnet"
        
        logger.info(f"LLM validation result: authorized={validation_result['authorized']}")
        
        return validation_result
        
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
    Validate SQL query against metadata context authorization rules.
    
    This is the main entry point for SQL authorization.
    
    Args:
        sql_query: Generated SQL query to validate
        metadata_context: Metadata context from input containing allowed_tables
    
    Returns:
        Authorization result dict:
            - authorized: bool
            - message: str
            - violations: list
    
    Example:
        >>> result = authorize_sql(
        ...     "SELECT * FROM restricted_table",
        ...     {"allowed_tables": [{"table_name": "public_table"}]}
        ... )
        >>> print(result)
        {
            "authorized": False,
            "message": "You are not authorized to access the following tables: restricted_table",
            "violations": ["Unauthorized table: restricted_table"]
        }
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
    HYBRID SQL authorization: Python (fast security) + Claude (semantic validation).
    
    This is the RECOMMENDED approach for production use.
    
    Workflow:
        1. Python Validation (Fast - <1ms)
           - Keywords check, SELECT-only, table/column allowlist
           - Fails fast on obvious violations
        
        2. If Python passes → Claude Validation (Smart - ~1-2s)
           - Intent matching, logical correctness, business logic
           - Provides detailed semantic analysis
    
    Args:
        sql_query: Generated SQL query to validate
        user_question: Original user question for intent matching
        metadata_context: Metadata with allowed tables/columns
        execution_context: Optional execution constraints
    
    Returns:
        Combined authorization result:
            - authorized: bool
            - authorization_message: str
            - validation_result: detailed breakdown
            - confidence_score: float
            - python_check: result from Python validation
            - llm_check: result from LLM validation
    """
    execution_context = execution_context or {}
    
    logger.info("Starting HYBRID validation (Python + LLM)")
    
    # ========================================================================
    # STEP 1: Fast Python Validation (Security Gate)
    # ========================================================================
    
    logger.info("Step 1: Python security validation...")
    python_result = authorize_sql(sql_query, metadata_context)
    
    if not python_result["authorized"]:
        # Python validation failed - fail fast, don't call LLM
        logger.warning("Python validation failed - blocking without LLM check")
        return {
            "authorized": False,
            "authorization_message": python_result["message"],
            "validation_result": {
                "security_check": {
                    "passed": False,
                    "issues": python_result.get("violations", [])
                },
                "semantic_check": {
                    "passed": None,
                    "issues": ["Skipped due to security failure"]
                },
                "logical_check": {
                    "passed": None,
                    "issues": ["Skipped due to security failure"]
                }
            },
            "confidence_score": 1.0,
            "python_check": python_result,
            "llm_check": None,
            "validation_method": "python_only"
        }
    
    # ========================================================================
    # STEP 2: Claude LLM Validation (Semantic Gate)
    # ========================================================================
    
    logger.info("Step 2: Claude semantic validation...")
    llm_result = await validate_sql_with_llm(
        sql_query=sql_query,
        user_question=user_question,
        metadata_context=metadata_context,
        execution_context=execution_context,
        prompts=prompts
    )
    
    # Combine results
    combined_result = {
        "authorized": llm_result.get("authorized", False),
        "authorization_message": llm_result.get("authorization_message", "Validation completed"),
        "validation_result": llm_result.get("validation_result", {}),
        "confidence_score": llm_result.get("confidence_score", 0.5),
        "python_check": python_result,
        "llm_check": llm_result,
        "validation_method": "hybrid",
        "llm_used": llm_result.get("llm_used", False)
    }
    
    logger.info(f"Hybrid validation complete: authorized={combined_result['authorized']}")
    
    return combined_result

