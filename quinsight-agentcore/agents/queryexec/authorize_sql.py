"""
SQL Authorization Module

This module validates generated SQL queries using LLM-based semantic validation
with minimal Python safety checks.

Architecture Flow:
    1. QueryExec Agent generates SQL from grounding payload
    2. Python performs basic safety checks (SELECT-only, dangerous keywords)
    3. LLM performs comprehensive semantic validation:
       - Table authorization (understands CTEs vs actual tables)
       - Column authorization (understands aliases and functions)
       - Query intent validation (matches user question)
       - Business logic validation (correct calculations)
    4. Query executes if authorized

Validation Strategy:
    Python (Basic Safety - less than 1ms):
    - SELECT-only enforcement (including WITH...SELECT for CTEs)
    - Dangerous keyword blocking (DROP, DELETE, UPDATE, INSERT, etc.)
    
    LLM (Comprehensive Authorization - 1-2 seconds):
    - Table access validation (only authorized tables, excluding CTE names)
    - Column access validation (only authorized columns, excluding aliases)
    - Question alignment (SQL answers user question correctly)
    - Business logic validation (correct formulas, aggregations)
    - Security analysis (no data exposure risks)

Authorization Rules:
    1. Only SELECT queries allowed (no DML/DDL operations)
    2. Only authorized base tables can be accessed
    3. Only authorized columns can be used
    4. SQL must semantically match user's intent
    5. Business logic must be correct

Key Functions:
    - authorize_sql(): Performs basic Python safety checks
    - validate_sql_with_llm(): LLM-based comprehensive validation using Claude
    - authorize_sql_hybrid(): Main entry point combining both approaches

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
    of defense before expensive LLM validation. It validates:
    - SELECT-only enforcement (no DML/DDL)
    - Dangerous keyword blocking
    
    Table and column authorization is delegated to LLM semantic validation which
    understands SQL context, CTEs, aliases, and business logic.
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
        - LLM validation handles all authorization logic (tables, columns, intent)
        - Python checks fail fast on obvious security violations
        - LLM provides semantic understanding of SQL context
        
        Authorization Delegation:
        - Table authorization: Delegated to LLM (understands CTEs vs actual tables)
        - Column authorization: Delegated to LLM (understands aliases and functions)
        - Business logic: Delegated to LLM (validates correct calculations)
        - Intent matching: Delegated to LLM (SQL answers user question)
        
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
        # Table and column authorization will be handled by LLM semantic validation
        logger.info("Basic SQL safety checks passed - proceeding to LLM semantic validation")
        
        return {
            "authorized": True,
            "message": "Query passed basic safety checks",
            "violations": []
        }


# ============================================================================
# LLM-Based Validation
# ============================================================================

def _extract_json_from_response(response_text: str) -> dict:
    """
    Robust JSON extraction from Claude response.
    
    Handles:
    - Markdown code blocks (```json or ```)
    - Leading/trailing text
    - Preambles before JSON
    - Trailing text after JSON
    
    Args:
        response_text: Raw response from Claude
        
    Returns:
        Parsed JSON dict
        
    Raises:
        ValueError: If no valid JSON found or parsing fails
    """
    response_text = response_text.strip()
    
    # Remove markdown code blocks
    if '```' in response_text:
        # Extract content between ```json and ``` or between ``` and ```
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1)
            logger.info("Extracted JSON from markdown code block")
    
    # Find first { and last }
    first_brace = response_text.find('{')
    last_brace = response_text.rfind('}')
    
    if first_brace == -1 or last_brace == -1:
        logger.error(f"No valid JSON braces found in response (length: {len(response_text)})")
        logger.error(f"Response preview: {response_text[:500]}")
        raise ValueError(f"No valid JSON found in response: {response_text[:200]}")
    
    # Extract JSON substring
    json_text = response_text[first_brace:last_brace + 1]
    
    # Log extraction details
    if first_brace > 0:
        logger.info(f"Removed {first_brace} characters of preamble before JSON")
    if last_brace < len(response_text) - 1:
        logger.info(f"Removed {len(response_text) - last_brace - 1} characters after JSON")
    
    try:
        parsed = json.loads(json_text)
        logger.info(f"Successfully parsed JSON with keys: {list(parsed.keys()) if isinstance(parsed, dict) else type(parsed)}")
        return parsed
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        logger.error(f"Attempted to parse (first 500 chars): {json_text[:500]}")
        raise ValueError(f"Invalid JSON in response: {str(e)}")


def _build_user_message(
    sql_query: str,
    user_question: str,
    metadata_context: Dict[str, Any],
    execution_context: Dict[str, Any]
) -> str:
    """
    Build user message with all data for Claude to validate.
    
    This separates instructions (system prompt) from data (user message)
    which is the recommended pattern for Claude.
    
    Args:
        sql_query: Generated SQL to validate
        user_question: Original user question
        metadata_context: Metadata with allowed tables/columns
        execution_context: Execution constraints
    
    Returns:
        Formatted user message with all validation data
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
        prompts: Optional dict containing validation_system prompt
    
    Returns:
        Dict containing:
            - authorized: bool
            - validation_result: detailed validation results
            - authorization_message: user-friendly message
            - confidence_score: float (0-1)
    """
    execution_context = execution_context or {}
    
    try:
        # Get system prompt (instructions only, no data)
        if prompts and "validation_system" in prompts:
            system_prompt = prompts["validation_system"]
        else:
            # Fallback system prompt
            logger.warning("No validation_system prompt provided, using fallback")
            system_prompt = """You are a SQL authorization validator. Your task is to validate SQL queries and respond with ONLY valid JSON.

Output format (no other text):
{"authorized": true, "authorization_message": "reason"}
or
{"authorized": false, "authorization_message": "reason"}

Validation checks:
1. Does SQL answer the user's question?
2. Does SQL use only allowed tables? (CTE names are NOT tables)
3. Are all columns from authorized tables?
4. Is SQL syntax valid for Redshift?
5. Are calculations correct?

Rules:
- Authorize if query is safe and correct
- Deny if query uses unauthorized tables/columns or has errors
- CTEs and subqueries are allowed
- Return ONLY the JSON object, no explanation before or after"""
        
        # Build user message with all the data
        user_message = _build_user_message(
            sql_query=sql_query,
            user_question=user_question,
            metadata_context=metadata_context,
            execution_context=execution_context
        )
        
        # Get model
        model = _get_strands_model()
        if not model:
            logger.error("LLM model not available for validation")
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
        logger.info(f"System prompt length: {len(system_prompt)} chars")
        logger.info(f"User message length: {len(user_message)} chars")
        
        # Prepare messages
        messages = [
            {
                "role": "user",
                "content": [{"text": user_message}]
            }
        ]
        
        # Use converse API for more reliable JSON output
        try:
            response = model.converse(
                messages=messages,
                system=[{"text": system_prompt}],
                inferenceConfig={
                    "maxTokens": 1000,
                    "temperature": 0,  # Deterministic output
                    "stopSequences": []  # Let it complete naturally
                }
            )
            
            # Extract text from converse response
            response_text = ""
            if 'output' in response and 'message' in response['output']:
                for content in response['output']['message']['content']:
                    if 'text' in content:
                        response_text += content['text']
            
            logger.info(f"Claude response length: {len(response_text)} chars")
            logger.info(f"Claude response preview (first 500 chars): {response_text[:500]}")
            
        except Exception as e:
            logger.error(f"Converse API call failed: {e}")
            logger.info("Falling back to stream API...")
            
            # Fallback to stream if converse fails
            response_text = ""
            async for event in model.stream(messages=messages, system_prompt=system_prompt):
                if isinstance(event, dict):
                    if 'contentBlockDelta' in event:
                        content_delta = event['contentBlockDelta']
                        if isinstance(content_delta, dict) and 'delta' in content_delta:
                            delta = content_delta['delta']
                            if isinstance(delta, dict) and 'text' in delta:
                                response_text += delta['text']
            
            logger.info(f"Stream response length: {len(response_text)} chars")
        
        if not response_text:
            logger.error("Claude returned empty validation response")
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
        
        # Parse JSON response using robust extraction
        try:
            validation_result = _extract_json_from_response(response_text)
            
            # Ensure result is a dict
            if not isinstance(validation_result, dict):
                logger.error(f"Claude returned non-dict type: {type(validation_result)}")
                raise ValueError(f"Response is not a JSON object: {type(validation_result)}")
            
            # Ensure required fields exist
            if "authorized" not in validation_result:
                logger.error("Response missing 'authorized' field")
                logger.error(f"Available fields: {list(validation_result.keys())}")
                validation_result["authorized"] = False
                validation_result["authorization_message"] = "Validation failed: Invalid response format"
            
            # Add metadata
            validation_result["llm_used"] = True
            validation_result["llm_validation_method"] = "claude-3.5-sonnet"
            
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
    
    This function provides fast security checks before expensive LLM validation:
    - SELECT-only enforcement (including WITH...SELECT)
    - Dangerous keyword blocking (DROP, DELETE, UPDATE, etc.)
    
    Architecture:
    - Called first in the authorization flow
    - Fails fast on obvious security violations
    - Does NOT validate tables or columns (delegated to LLM)
    - LLM validation follows if this passes
    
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
    LLM-based SQL authorization.
    
    Uses Claude 3.5 Sonnet v2 for comprehensive validation including:
    - Basic safety (SELECT-only, no dangerous keywords)
    - Table authorization (understands CTEs vs actual tables)
    - Column authorization
    - Intent matching (does SQL answer the question?)
    - Business logic validation
    - Security analysis
    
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
            - validation_result: detailed breakdown from LLM
            - confidence_score: float
            - llm_used: bool
    """
    execution_context = execution_context or {}
    
    logger.info("Starting LLM-based SQL validation (Claude 3.5 Sonnet v2)")
    
    # Use LLM for all validation (comprehensive check)
    llm_result = await validate_sql_with_llm(
        sql_query=sql_query,
        user_question=user_question,
        metadata_context=metadata_context,
        execution_context=execution_context,
        prompts=prompts
    )
    
    logger.info(f"LLM validation complete: authorized={llm_result.get('authorized', False)}")
    
    return llm_result
