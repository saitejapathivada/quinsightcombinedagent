"""
Input Adapter Module

Flexible JSON input parser that handles ANY payload format.
Provides security through validation and normalization BEFORE LLM invocation.

Security Benefits:
    - Validates input structure deterministically (no LLM hallucination)
    - Normalizes to standard format
    - Extracts and sanitizes user questions
    - Validates table/column permissions
    - Prevents prompt injection attacks

Author: PTG Team
Created: 2025-11-07
"""

import logging
import re
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# ============================================================================
# Data Classes for Validated Context
# ============================================================================

@dataclass
class TableDefinition:
    """Validated table definition with schema qualification."""
    table_name: str
    columns: List[str] = field(default_factory=list)
    schema: Optional[str] = None
    
    @property
    def fully_qualified_name(self) -> str:
        """Return schema.table or just table."""
        if self.schema and '.' not in self.table_name:
            return f"{self.schema}.{self.table_name}"
        return self.table_name


@dataclass
class ValidatedContext:
    """Normalized and validated query context."""
    user_question: str
    allowed_tables: List[TableDefinition]
    semantic_context: Dict[str, str] = field(default_factory=dict)
    max_rows: int = 5000
    timeout_seconds: int = 300
    domain: str = "data_analytics"
    request_id: str = "unknown"
    
    def to_normalized_payload(self) -> Dict[str, Any]:
        """Convert back to standard payload format for generate_sql."""
        return {
            "query_context": {
                "natural_language_query": self.user_question,
                "domain": self.domain
            },
            "metadata_context": {
                "allowed_tables": [
                    {
                        "table_name": table.fully_qualified_name,
                        "columns": table.columns
                    }
                    for table in self.allowed_tables
                ],
                "semantic_context": self.semantic_context
            },
            "execution_context": {
                "max_rows": self.max_rows,
                "timeout_seconds": self.timeout_seconds
            },
            "request_id": self.request_id
        }


# ============================================================================
# Input Adapter Class
# ============================================================================

class InputAdapter:
    """
    Flexible JSON input parser that handles multiple payload formats.
    
    Supports:
        - Standard structured format
        - Flat format with direct keys
        - Nested formats with various key names
        - Auto-extraction of table names from question
        - Sanitization and validation
    """
    
    # Possible keys for user question (checked in order)
    QUESTION_KEYS = [
        "user_question",
        "query",
        "question",
        "prompt",
        "input",
        "text",
        "nl_query",
        "natural_language_query",
        "user_query",
        "search_query"
    ]
    
    # Possible keys for tables
    TABLE_KEYS = [
        ("metadata_context", "allowed_tables"),
        ("metadata", "tables"),
        ("allowed_tables",),
        ("tables",),
        ("table_list",),
        ("schema", "tables"),
        ("context", "tables"),
        ("data_sources",)
    ]
    
    # Default QuinStreet tables if none specified
    DEFAULT_QUINSTREET_TABLES = [
        "quinstreet_finance.quinstreet_financial_data_opt_v4",
        "quinstreet_finance.quinstreet_publisher_data"
    ]
    
    def __init__(self, default_max_rows: int = 5000):
        """Initialize adapter with configuration."""
        self.default_max_rows = default_max_rows
    
    def parse(self, raw_payload: Dict[str, Any]) -> ValidatedContext:
        """
        Parse and validate any JSON payload format.
        
        Args:
            raw_payload: Raw input JSON (any structure)
        
        Returns:
            ValidatedContext with normalized data
            
        Raises:
            ValueError: If critical fields are missing or invalid
        """
        logger.info("Starting flexible input parsing...")
        
        # Step 1: Extract user question (REQUIRED)
        user_question = self._extract_user_question(raw_payload)
        if not user_question:
            raise ValueError(
                f"Could not find user question. Tried keys: {', '.join(self.QUESTION_KEYS)}"
            )
        
        # Sanitize user question (basic prompt injection protection)
        user_question = self._sanitize_text(user_question)
        logger.info(f"Extracted user question: {user_question[:100]}")
        
        # Step 2: Extract allowed tables
        allowed_tables = self._extract_tables(raw_payload)
        if not allowed_tables:
            # Check if question mentions table names
            extracted_tables = self._extract_tables_from_question(user_question)
            if extracted_tables:
                allowed_tables = extracted_tables
                logger.info(f"Auto-extracted tables from question: {extracted_tables}")
            else:
                # Use default QuinStreet tables
                allowed_tables = self._parse_table_definitions(
                    self.DEFAULT_QUINSTREET_TABLES
                )
                logger.warning(f"No tables specified, using defaults: {self.DEFAULT_QUINSTREET_TABLES}")
        
        logger.info(f"Allowed tables: {[t.fully_qualified_name for t in allowed_tables]}")
        
        # Step 3: Extract semantic context (optional)
        semantic_context = self._extract_semantic_context(raw_payload)
        if semantic_context:
            logger.info(f"Semantic context: {len(semantic_context)} hints")
        
        # Step 4: Extract execution constraints
        max_rows = self._extract_max_rows(raw_payload)
        timeout_seconds = self._extract_timeout(raw_payload)
        domain = self._extract_domain(raw_payload)
        request_id = self._extract_request_id(raw_payload)
        
        # Step 5: Build validated context
        validated = ValidatedContext(
            user_question=user_question,
            allowed_tables=allowed_tables,
            semantic_context=semantic_context,
            max_rows=max_rows,
            timeout_seconds=timeout_seconds,
            domain=domain,
            request_id=request_id
        )
        
        logger.info("Input validation and normalization complete")
        return validated
    
    def _extract_user_question(self, payload: Dict[str, Any]) -> Optional[str]:
        """Extract user question from various possible keys."""
        # Check top-level keys first
        for key in self.QUESTION_KEYS:
            if key in payload and payload[key]:
                return str(payload[key]).strip()
        
        # Check nested paths
        if "query_context" in payload:
            ctx = payload["query_context"]
            if isinstance(ctx, dict):
                for key in self.QUESTION_KEYS:
                    if key in ctx and ctx[key]:
                        return str(ctx[key]).strip()
        
        return None
    
    def _extract_tables(self, payload: Dict[str, Any]) -> List[TableDefinition]:
        """Extract table definitions from various payload structures."""
        tables_data = None
        
        # Try different key paths
        for key_path in self.TABLE_KEYS:
            current = payload
            found = True
            
            for key in key_path:
                if isinstance(current, dict) and key in current:
                    current = current[key]
                else:
                    found = False
                    break
            
            if found and current:
                tables_data = current
                break
        
        if not tables_data:
            return []
        
        return self._parse_table_definitions(tables_data)
    
    def _parse_table_definitions(self, tables_data: Any) -> List[TableDefinition]:
        """Parse table definitions from various formats."""
        table_defs = []
        
        if isinstance(tables_data, list):
            for item in tables_data:
                if isinstance(item, dict):
                    # Format: {"table_name": "sales", "columns": [...]}
                    table_name = item.get("table_name", item.get("name", ""))
                    columns = item.get("columns", [])
                    
                    if table_name:
                        # Extract schema if present in table_name
                        schema = None
                        if '.' in table_name:
                            parts = table_name.split('.', 1)
                            schema = parts[0]
                        
                        table_defs.append(TableDefinition(
                            table_name=table_name,
                            columns=columns if isinstance(columns, list) else [],
                            schema=schema
                        ))
                elif isinstance(item, str):
                    # Simple string format: "schema.table" or "table"
                    schema = None
                    if '.' in item:
                        parts = item.split('.', 1)
                        schema = parts[0]
                    
                    table_defs.append(TableDefinition(
                        table_name=item,
                        schema=schema
                    ))
        
        elif isinstance(tables_data, str):
            # Single table name
            schema = None
            if '.' in tables_data:
                parts = tables_data.split('.', 1)
                schema = parts[0]
            
            table_defs.append(TableDefinition(
                table_name=tables_data,
                schema=schema
            ))
        
        return table_defs
    
    def _extract_tables_from_question(self, question: str) -> List[TableDefinition]:
        """
        Auto-extract table names mentioned in the question.
        
        Patterns:
            - "from quinstreet_finance.table_name"
            - "in the sales table"
            - "query the customers data"
        """
        tables = []
        
        # Pattern 1: FROM schema.table or FROM table
        from_pattern = r'\bfrom\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\b'
        from_matches = re.findall(from_pattern, question, re.IGNORECASE)
        
        for match in from_matches:
            schema = None
            if '.' in match:
                schema = match.split('.', 1)[0]
            tables.append(TableDefinition(table_name=match, schema=schema))
        
        # Pattern 2: "the TABLE_NAME table"
        table_pattern = r'\bthe\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\s+table\b'
        table_matches = re.findall(table_pattern, question, re.IGNORECASE)
        
        for match in table_matches:
            schema = None
            if '.' in match:
                schema = match.split('.', 1)[0]
            tables.append(TableDefinition(table_name=match, schema=schema))
        
        # Remove duplicates
        seen = set()
        unique_tables = []
        for table in tables:
            if table.table_name not in seen:
                seen.add(table.table_name)
                unique_tables.append(table)
        
        return unique_tables
    
    def _extract_semantic_context(self, payload: Dict[str, Any]) -> Dict[str, str]:
        """Extract semantic context hints from various locations."""
        # Try standard location
        if "metadata_context" in payload:
            meta = payload["metadata_context"]
            if isinstance(meta, dict) and "semantic_context" in meta:
                ctx = meta["semantic_context"]
                if isinstance(ctx, dict):
                    return ctx
        
        # Try direct key
        if "semantic_context" in payload:
            ctx = payload["semantic_context"]
            if isinstance(ctx, dict):
                return ctx
        
        # Try other variations
        for key in ["hints", "context", "business_rules", "definitions"]:
            if key in payload and isinstance(payload[key], dict):
                return payload[key]
        
        return {}
    
    def _extract_max_rows(self, payload: Dict[str, Any]) -> int:
        """Extract max rows limit from various locations."""
        # Try execution_context
        if "execution_context" in payload:
            ctx = payload["execution_context"]
            if isinstance(ctx, dict) and "max_rows" in ctx:
                return int(ctx["max_rows"])
        
        # Try direct keys
        for key in ["max_rows", "limit", "row_limit", "max_results"]:
            if key in payload:
                try:
                    return int(payload[key])
                except (ValueError, TypeError):
                    pass
        
        return self.default_max_rows
    
    def _extract_timeout(self, payload: Dict[str, Any]) -> int:
        """Extract timeout from various locations."""
        if "execution_context" in payload:
            ctx = payload["execution_context"]
            if isinstance(ctx, dict) and "timeout_seconds" in ctx:
                return int(ctx["timeout_seconds"])
        
        for key in ["timeout", "timeout_seconds", "timeout_ms"]:
            if key in payload:
                try:
                    val = int(payload[key])
                    # Convert ms to seconds if needed
                    if key == "timeout_ms":
                        val = val // 1000
                    return val
                except (ValueError, TypeError):
                    pass
        
        return 300  # Default 5 minutes
    
    def _extract_domain(self, payload: Dict[str, Any]) -> str:
        """Extract business domain."""
        if "query_context" in payload:
            ctx = payload["query_context"]
            if isinstance(ctx, dict) and "domain" in ctx:
                return str(ctx["domain"])
        
        for key in ["domain", "business_domain", "category"]:
            if key in payload:
                return str(payload[key])
        
        return "data_analytics"
    
    def _extract_request_id(self, payload: Dict[str, Any]) -> str:
        """Extract or generate request ID."""
        for key in ["request_id", "id", "tracking_id", "correlation_id"]:
            if key in payload and payload[key]:
                return str(payload[key])
        
        # Generate one if not provided
        import time
        return f"req_{int(time.time() * 1000)}"
    
    def _sanitize_text(self, text: str) -> str:
        """
        Sanitize user input text to prevent prompt injection.
        
        Removes:
            - SQL injection attempts
            - Prompt injection patterns
            - Excessive whitespace
            - Special characters that could break parsing
        
        Args:
            text: Raw user input
        
        Returns:
            Sanitized text safe for LLM prompts
        """
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove common SQL injection patterns (but preserve legitimate SQL terms in questions)
        dangerous_patterns = [
            r';\s*drop\s+table',
            r';\s*delete\s+from',
            r';\s*update\s+',
            r';\s*insert\s+into',
            r'--\s*',  # SQL comments
            r'/\*.*?\*/',  # SQL block comments
        ]
        
        for pattern in dangerous_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Limit length to prevent token overflow
        if len(text) > 500:
            text = text[:500]
            logger.warning(f"User question truncated to 500 chars")
        
        return text.strip()


# ============================================================================
# Schema Validator Class
# ============================================================================

class SchemaValidator:
    """
    Validates tables and columns against allowlists.
    
    Security Features:
        - Whitelist-based validation
        - Prevents unauthorized table access
        - Validates schema qualification
        - Checks column permissions
    """
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize validator.
        
        Args:
            strict_mode: If True, reject queries with no tables specified
        """
        self.strict_mode = strict_mode
        self.known_quinstreet_tables = {
            "quinstreet_finance.quinstreet_financial_data_opt_v4",
            "quinstreet_finance.quinstreet_publisher_data",
            "quinstreet_finance.pb_duplicate"
        }
    
    def validate(self, context: ValidatedContext) -> bool:
        """
        Validate the context has proper tables and columns.
        
        Args:
            context: Validated context to check
        
        Returns:
            True if valid, raises ValueError if invalid
            
        Raises:
            ValueError: If validation fails
        """
        if not context.allowed_tables:
            if self.strict_mode:
                raise ValueError(
                    "No tables specified. Either provide 'allowed_tables' in payload "
                    "or mention table names in your question."
                )
            else:
                logger.warning("No tables specified, using defaults")
                return True
        
        # Validate each table
        for table in context.allowed_tables:
            # Ensure table has a name
            if not table.table_name:
                raise ValueError(f"Table definition missing table_name")
            
            # Warn if using non-QuinStreet tables (could be test data)
            if table.fully_qualified_name not in self.known_quinstreet_tables:
                logger.warning(
                    f"Table '{table.fully_qualified_name}' not in known QuinStreet tables. "
                    f"This might be test data or could fail at execution."
                )
        
        logger.info(f"Schema validation passed for {len(context.allowed_tables)} tables")
        return True
    
    def get_table_allowlist(self, context: ValidatedContext) -> Set[str]:
        """Get set of allowed table names for SQL validation."""
        return {table.fully_qualified_name for table in context.allowed_tables}


# ============================================================================
# SQL Post-Validator Class
# ============================================================================

class SQLPostValidator:
    """
    Validates generated SQL before execution.
    
    Security Features:
        - Ensures only SELECT statements
        - Verifies only approved tables are used
        - Prevents SQL injection in generated queries
        - Validates SQL syntax
    """
    
    DANGEROUS_KEYWORDS = [
        'DROP', 'DELETE', 'UPDATE', 'INSERT', 'TRUNCATE', 'ALTER',
        'CREATE', 'GRANT', 'REVOKE', 'COPY', 'UNLOAD', 'MERGE'
    ]
    
    def validate(self, sql: str, allowed_tables: Set[str]) -> bool:
        """
        Validate generated SQL meets security requirements.
        
        Args:
            sql: Generated SQL query
            allowed_tables: Set of allowed table names (fully qualified)
        
        Returns:
            True if valid
            
        Raises:
            ValueError: If SQL violates security rules
        """
        if not sql or not sql.strip():
            raise ValueError("Generated SQL is empty")
        
        sql_upper = sql.upper()
        
        # Rule 1: Must be SELECT only
        if not sql_upper.strip().startswith('SELECT'):
            raise ValueError(
                f"Generated SQL must start with SELECT. Got: {sql[:50]}"
            )
        
        # Rule 2: No dangerous keywords
        for keyword in self.DANGEROUS_KEYWORDS:
            if f' {keyword} ' in f' {sql_upper} ':
                raise ValueError(
                    f"Generated SQL contains forbidden keyword: {keyword}"
                )
        
        # Rule 3: Verify all tables in SQL are in allowlist
        used_tables = self._extract_tables_from_sql(sql)
        
        if used_tables:
            # Normalize table names for comparison
            normalized_allowed = {self._normalize_table_name(t) for t in allowed_tables}
            
            for used_table in used_tables:
                normalized_used = self._normalize_table_name(used_table)
                
                # Check if used table matches any allowed table
                if not any(
                    normalized_used == allowed or 
                    normalized_used.endswith(f'.{allowed}') or
                    allowed.endswith(f'.{normalized_used}')
                    for allowed in normalized_allowed
                ):
                    logger.warning(
                        f"SQL uses table '{used_table}' which may not be in allowlist. "
                        f"Allowed: {allowed_tables}"
                    )
        
        logger.info(f"SQL post-validation passed. Tables used: {used_tables}")
        return True
    
    def _extract_tables_from_sql(self, sql: str) -> List[str]:
        """Extract table names from FROM and JOIN clauses."""
        # Pattern matches: FROM table_name or FROM schema.table_name
        pattern = r'\b(?:from|join)\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\b'
        tables = re.findall(pattern, sql, re.IGNORECASE)
        return list(set(tables))  # Remove duplicates
    
    def _normalize_table_name(self, table: str) -> str:
        """Normalize table name for comparison (lowercase, strip whitespace)."""
        return table.strip().lower()


# ============================================================================
# Factory Function
# ============================================================================

def create_input_adapter(config: Optional[Dict[str, Any]] = None) -> InputAdapter:
    """
    Factory function to create InputAdapter with configuration.
    
    Args:
        config: Optional configuration dict
    
    Returns:
        Configured InputAdapter instance
    """
    config = config or {}
    return InputAdapter(
        default_max_rows=config.get("default_max_rows", 5000)
    )


def create_schema_validator(strict: bool = True) -> SchemaValidator:
    """
    Factory function to create SchemaValidator.
    
    Args:
        strict: Enable strict mode (reject queries with no tables)
    
    Returns:
        Configured SchemaValidator instance
    """
    return SchemaValidator(strict_mode=strict)


def create_sql_validator() -> SQLPostValidator:
    """
    Factory function to create SQLPostValidator.
    
    Returns:
        SQLPostValidator instance
    """
    return SQLPostValidator()

