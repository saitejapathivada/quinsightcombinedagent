"""
SQL Generation Module (Simplified)

Converts natural language questions into SQL queries using AWS Bedrock Claude 3 Sonnet.
Accepts pre-validated input from Metadata & Semantics Agent.

New Architecture (Post Metadata Agent Integration):
    1. Accept clean, pre-validated JSON from metadata agent
    2. Extract user_question and semantic_context hints
    3. Generate SQL using Claude 3 Sonnet
    4. Return SQL immediately (validation happens after)
    5. Authorization check runs separately before execution

Author: PTG Team
Updated: 2025-11-11 (Simplified for Metadata Agent Integration)
"""

import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

from agents.queryexec.config import Config

# ============================================================================
# Module Constants
# ============================================================================

# Path to prompt template files
_GENERATION_SYSTEM_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "queryexec" / "system.md"
_GENERATION_FEWSHOTS_PATH = Path(__file__).parent.parent.parent / "prompts" / "queryexec" / "fewshots.md"

logger = logging.getLogger(__name__)


# ============================================================================
# Prompt Template Management
# ============================================================================

def _load_prompt_template() -> str:
    """Load the SQL generation system prompt template from file."""
    try:
        with open(_GENERATION_SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Prompt template not found: {_GENERATION_SYSTEM_PROMPT_PATH}")
        return (
            "Generate a safe SQL SELECT query for Amazon Redshift.\n"
            "Only use allowed tables and columns.\n"
            "Maximum rows: {max_rows}"
        )
    except Exception as e:
        logger.error(f"Failed to load prompt template: {e}")
        raise


def _load_fewshot_examples() -> str:
    """Load few-shot SQL generation examples from file."""
    try:
        with open(_GENERATION_FEWSHOTS_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning(f"Few-shot examples not found: {_GENERATION_FEWSHOTS_PATH}")
        return ""
    except Exception as e:
        logger.warning(f"Failed to load few-shot examples: {e}")
        return ""


def _build_system_prompt(payload: Dict[str, Any]) -> str:
    """
    Build system prompt from template with metadata context and few-shot examples.
    
    Args:
        payload: Clean input from metadata agent containing:
            - metadata_context: Allowed tables, columns, semantic hints
            - execution_context: Query constraints
    
    Returns:
        Complete system prompt for Claude (includes few-shot examples)
    """
    template = _load_prompt_template()
    fewshots = _load_fewshot_examples()
    
    # Extract contexts (pre-validated by metadata agent)
    exec_ctx = payload.get("execution_context", {}) or {}
    max_rows = exec_ctx.get("max_rows", Config.DEFAULT_MAX_ROWS)
    
    metadata_ctx = payload.get("metadata_context", {}) or {}
    allowed_tables = metadata_ctx.get("allowed_tables", [])
    semantic_context = metadata_ctx.get("semantic_context", {})
    
    # Format allowed tables for prompt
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
    
    tables_list = "\n".join(formatted_tables) if formatted_tables else "   - No tables specified"
    
    # Format semantic context (critical hints from metadata agent)
    semantic_items = []
    if semantic_context:
        for key, value in semantic_context.items():
            semantic_items.append(f"   - {key}: {value}")
    
    semantic_list = "\n".join(semantic_items) if semantic_items else "   - No semantic context"
    
    # Fill template
    prompt = template.format(
        max_rows=max_rows,
        allowed_tables_list=tables_list,
        allowed_columns_list="   - See table definitions above",
        domain="data_analytics",
        semantic_context=semantic_list
    )
    
    # Append few-shot examples if available
    if fewshots:
        prompt = prompt + "\n\n=== EXAMPLES FOR REFERENCE ===\n\n" + fewshots
        logger.info("Added few-shot examples to generation prompt")
    
    return prompt


# ============================================================================
# LLM Invocation
# ============================================================================

def _get_strands_model():
    """Get Strands model instance from agent_graph module."""
    try:
        from agents.queryexec.agent_graph import sql_generation_model
        return sql_generation_model
    except ImportError:
        logger.warning("Could not import model from agent_graph")
        return None


async def _invoke_claude_async(nl_query: str, system_prompt: str) -> str:
    """
    Invoke Claude 3 Sonnet via Strands BedrockModel.
    
    Args:
        nl_query: Natural language question from user
        system_prompt: Complete system prompt with validation rules
    
    Returns:
        Generated SQL query as string
    """
    model = _get_strands_model()
    if not model:
        raise ValueError("LLM model not initialized")
    
    try:
        logger.info(f"Invoking Claude: {Config.BEDROCK_MODEL_ID}")
        
        messages = [
            {
                "role": "user",
                "content": [{"text": nl_query}]
            }
        ]
        
        # Stream response from Claude
        response_text = ""
        
        async for event in model.stream(messages=messages, system_prompt=system_prompt):
            # Extract text from Bedrock streaming events
            if isinstance(event, dict):
                if 'contentBlockDelta' in event:
                    content_delta = event['contentBlockDelta']
                    if isinstance(content_delta, dict) and 'delta' in content_delta:
                        delta = content_delta['delta']
                        if isinstance(delta, dict) and 'text' in delta:
                            response_text += delta['text']
        
        if not response_text:
            raise ValueError("Claude returned empty response")
        
        return response_text.strip()
        
    except Exception as e:
        logger.error(f"Error invoking Claude: {e}", exc_info=True)
        raise


# ============================================================================
# SQL Post-Processing
# ============================================================================

def _clean_sql_output(raw_sql: str) -> str:
    """
    Clean up SQL output from Claude response.
    
    Removes markdown code blocks, trailing semicolons, extra whitespace.
    """
    sql_text = raw_sql.strip()
    
    # Remove markdown code blocks
    if sql_text.startswith("```"):
        lines = sql_text.split("\n")
        if len(lines) > 2:
            sql_text = "\n".join(lines[1:-1]).strip()
    
    # Remove trailing semicolon
    sql_text = sql_text.rstrip(";").strip()
    
    return sql_text


def _extract_tables_from_sql(sql_text: str) -> List[str]:
    """Extract table names from FROM and JOIN clauses."""
    pattern = r'\b(?:from|join)\s+([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)?)\b'
    tables = re.findall(pattern, sql_text, re.IGNORECASE)
    return list(set(tables))


# ============================================================================
# Main SQL Generation Function
# ============================================================================

async def generate_sql(payload: Dict[str, Any], progress: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Generate SQL query from natural language using Claude 3 Sonnet.
    
    NEW SIMPLIFIED FLOW (Post Metadata Agent Integration):
    1. Accept pre-validated input from metadata agent
    2. Extract user_question and semantic_context
    3. Build prompt with semantic hints
    4. Invoke Claude to generate SQL
    5. Return SQL immediately (validation happens separately)
    
    Args:
        payload: Clean input from metadata agent:
            {
                "user_question": "Show me top vendors...",
                "execution_context": {"max_rows": 100, "timeout_seconds": 300},
                "metadata_context": {
                    "allowed_tables": [...],
                    "semantic_context": {...}
                }
            }
        
        progress: Optional list to track execution progress
    
    Returns:
        Dictionary containing:
            - query: Generated SQL query
            - tables_used: List of tables referenced in SQL
            - progress: Execution progress log
    """
    progress = progress or []
    
    # ========================================================================
    # STEP 1: EXTRACT INPUT (No complex parsing needed)
    # ========================================================================
    
    progress.append("Extracting query parameters from metadata agent")
    
    try:
        # Simple extraction - input is already validated by metadata agent
        user_question = payload.get("user_question", "")
        if not user_question:
            raise ValueError("user_question is required")
        
        metadata_ctx = payload.get("metadata_context", {})
        exec_ctx = payload.get("execution_context", {})
        
        logger.info(json.dumps({
            "step": "input_extracted",
            "user_question_length": len(user_question),
            "tables_count": len(metadata_ctx.get("allowed_tables", []))
        }))
        
    except Exception as e:
        logger.error(f"Input extraction failed: {e}")
        raise ValueError(f"Invalid input format: {e}")
    
    # ========================================================================
    # STEP 2: BUILD PROMPT WITH SEMANTIC HINTS
    # ========================================================================
    
    progress.append("Building prompt with semantic context from metadata agent")
    
    system_prompt = _build_system_prompt(payload)
    
    logger.info(json.dumps({
        "step": "prompt_built",
        "model": Config.BEDROCK_MODEL_ID,
        "semantic_hints": len(metadata_ctx.get("semantic_context", {}))
    }))
    
    # ========================================================================
    # STEP 3: INVOKE CLAUDE TO GENERATE SQL
    # ========================================================================
    
    progress.append("Invoking Claude 3 Sonnet for SQL generation")
    
    try:
        raw_sql = await _invoke_claude_async(user_question, system_prompt)
        if not raw_sql:
            raise ValueError("Claude returned empty response")
        
        progress.append(f"Claude generated {len(raw_sql)} chars of SQL")
        
    except Exception as e:
        logger.error(f"Claude invocation failed: {e}", exc_info=True)
        # Generate fallback query if Claude fails
        allowed_tables = metadata_ctx.get("allowed_tables", [])
        if allowed_tables:
            first_table = allowed_tables[0]
            table_name = first_table.get("table_name") if isinstance(first_table, dict) else str(first_table)
            max_rows = exec_ctx.get("max_rows", Config.DEFAULT_MAX_ROWS)
            raw_sql = f"SELECT * FROM {table_name} LIMIT {max_rows}"
            progress.append("Using fallback query due to Claude error")
        else:
            raise ValueError(f"SQL generation failed and no fallback available: {e}")
    
    # Clean up SQL output
    sql_text = _clean_sql_output(raw_sql)
    
    # Extract tables used (for audit trail)
    tables_used = _extract_tables_from_sql(sql_text)
    
    progress.append("SQL generation completed")
    
    logger.info(json.dumps({
        "step": "sql_generated",
        "sql_length": len(sql_text),
        "tables_used": tables_used
    }))
    
    return {
        "query": sql_text,
        "tables_used": tables_used,
        "progress": progress
    }
