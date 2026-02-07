"""
Unified Analytics Agent

Single Strands Agent that handles the complete analytics pipeline:
schema analysis, SQL generation, SQL execution (via execute_sql tool),
and visualization JSON generation.

Replaces the 4-agent pipeline: Supervisor → Metadata → QueryExec → Visualization
with ~2 LLM turns: Generate SQL + call execute_sql → Generate viz JSON.
"""

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import boto3

from strands import Agent
from strands.models.bedrock import BedrockModel

from agents.unified.tools import execute_sql
from agents.unified.session import SessionManager

logger = logging.getLogger(__name__)

# Cached agents per instructions_type (role-specific metadata)
_unified_agent_cache: Dict[str, Dict[str, Any]] = {}

# Cached prompt components (loaded once per process)
_system_prompt_cache: Optional[str] = None
_sql_fewshots_cache: Optional[str] = None
_viz_fewshots_cache: Optional[str] = None

# DynamoDB resource (lazy init)
_dynamodb_resource = None

# Metadata instructions cache (per instructions_type)
_metadata_instructions_cache: Optional[Dict[str, str]] = None


def _get_dynamodb_resource():
    """Get or create DynamoDB resource (lazy initialization)."""
    global _dynamodb_resource
    if _dynamodb_resource is None:
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _dynamodb_resource = boto3.resource('dynamodb', region_name=region)
    return _dynamodb_resource


def _load_metadata_instructions(instructions_type: str = "default") -> Optional[str]:
    """
    Load metadata instructions from DynamoDB table with caching.

    Retrieves schema metadata instructions from quinstreet_metadata_instructions table.
    Instructions are cached per instructions_type for the process lifetime.

    Args:
        instructions_type: Type of instructions (role-based, e.g., "Personal Loans")

    Returns:
        Instructions text string, or None if not found
    """
    global _metadata_instructions_cache

    cache_key = instructions_type
    if _metadata_instructions_cache and cache_key in _metadata_instructions_cache:
        logger.debug(
            "Using cached metadata instructions",
            extra={
                "component": "unified",
                "instructions_type": instructions_type,
                "event": "using_cached_instructions"
            }
        )
        return _metadata_instructions_cache[cache_key]

    try:
        table_name = os.environ.get('METADATA_INSTRUCTIONS_TABLE_NAME', 'quinstreet_metadata_instructions')
        table = _get_dynamodb_resource().Table(table_name)

        logger.info(
            "Loading metadata instructions from DynamoDB",
            extra={
                "component": "unified",
                "table_name": table_name,
                "instructions_type": instructions_type,
                "event": "loading_instructions"
            }
        )

        response = table.get_item(Key={'instructions_type': instructions_type})

        if 'Item' in response:
            instructions = response['Item'].get('Instructions', '')

            if _metadata_instructions_cache is None:
                _metadata_instructions_cache = {}
            _metadata_instructions_cache[cache_key] = instructions

            logger.info(
                "Loaded metadata instructions",
                extra={
                    "component": "unified",
                    "instructions_type": instructions_type,
                    "instructions_length": len(instructions),
                    "event": "instructions_loaded"
                }
            )
            return instructions
        else:
            logger.warning(
                "Metadata instructions not found",
                extra={
                    "component": "unified",
                    "instructions_type": instructions_type,
                    "event": "instructions_not_found"
                }
            )
            return None

    except Exception as e:
        logger.error(
            "Failed to load metadata instructions from DynamoDB",
            extra={
                "component": "unified",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "dynamodb_load_failed"
            },
            exc_info=True
        )
        return None


def _load_prompts() -> Tuple[str, str, str]:
    """
    Load and cache all prompt components.

    Returns:
        Tuple of (system_prompt, sql_fewshots, viz_fewshots)
    """
    global _system_prompt_cache, _sql_fewshots_cache, _viz_fewshots_cache

    if _system_prompt_cache is not None:
        return _system_prompt_cache, "", ""

    from shared.prompt_loader import load_prompt

    _system_prompt_cache = load_prompt('unified', 'system.md')
    # Fewshots no longer loaded - the new system prompt is self-contained
    # with its own formulas (PRIORITY 3), table names (PRIORITY 4), and SQL rules (PRIORITY 8)
    _sql_fewshots_cache = ""
    _viz_fewshots_cache = ""

    logger.info(
        "Loaded unified prompts",
        extra={
            "component": "unified",
            "system_len": len(_system_prompt_cache),
            "event": "prompts_loaded"
        }
    )

    return _system_prompt_cache, "", ""


def create_unified_agent(
    role: str = "default",
    session_id: Optional[str] = None
) -> Tuple[Agent, str]:
    """
    Create a unified analytics agent configured for the given role.

    Uses per-role caching for the combined system prompt (base + metadata instructions).
    Each request gets a new Agent instance for concurrency safety, but the prompt
    components are cached.

    Args:
        role: Role/instructions_type for metadata (e.g., "Personal Loans")
        session_id: Session ID for conversation continuity

    Returns:
        Tuple of (Agent instance, session_id)
    """
    # Load base prompts (cached)
    system_prompt, sql_fewshots, viz_fewshots = _load_prompts()

    # Load role-specific metadata instructions (cached per role)
    metadata_instructions = _load_metadata_instructions(role)

    # Build combined system prompt
    combined_prompt = system_prompt

    if metadata_instructions:
        combined_prompt += "\n\n## Metadata Instructions\n\n" + metadata_instructions

    logger.info(
        "Combined system prompt assembled",
        extra={
            "component": "unified",
            "role": role,
            "combined_prompt_length": len(combined_prompt),
            "has_metadata_instructions": metadata_instructions is not None,
            "event": "prompt_assembled"
        }
    )

    # Get model configuration
    try:
        from shared.model_config import get_unified_model, get_extended_thinking_enabled, get_extended_thinking_budget
        model_id = get_unified_model()
        # Build BedrockModel with extended thinking if enabled
        if get_extended_thinking_enabled():
            additional_request_fields = {
                "thinking": {
                    "type": "enabled",
                    "budget_tokens": get_extended_thinking_budget()
                }
            }
        else:
            additional_request_fields = {}
    except Exception:
        model_id = os.getenv("UNIFIED_MODEL_ID", "global.anthropic.claude-opus-4-5-20251101-v1:0")
        additional_request_fields = {}

    bedrock_model = BedrockModel(
        model_id=model_id,
        max_tokens=8192,
        additional_request_fields=additional_request_fields if additional_request_fields else None
    )

    # Load previous messages for conversation continuity
    previous_messages = None
    if session_id:
        previous_messages = SessionManager.get_messages(session_id)
        if previous_messages:
            previous_messages = _validate_and_clean_messages(previous_messages)

    # Create agent
    agent = Agent(
        model=bedrock_model,
        name="unified_analytics_agent",
        system_prompt=combined_prompt,
        tools=[execute_sql],
        callback_handler=None,
        messages=previous_messages if previous_messages else None
    )

    logger.info(
        "Unified agent created",
        extra={
            "component": "unified",
            "role": role,
            "model_id": model_id,
            "session_id": session_id[:20] if session_id else None,
            "has_history": bool(previous_messages),
            "event": "agent_created"
        }
    )

    return agent, session_id


def build_user_message(
    question: str,
    session_id: Optional[str] = None,
    faq_data: Optional[Dict[str, Any]] = None
) -> str:
    """
    Build the user message for the unified agent.

    For first questions: Just the question.
    For follow-ups: Prepend summary of previous Q&A pairs.
    For FAQ path: Include pre-fetched results and ask for visualization only.

    Args:
        question: The user's natural language question
        session_id: Session ID for context injection
        faq_data: Pre-fetched FAQ data (if FAQ path)

    Returns:
        Formatted user message string
    """
    parts = []

    # Add conversation context for follow-ups
    if session_id:
        context = SessionManager.get_context_summary(session_id)
        if context:
            parts.append(context)

    if faq_data:
        # FAQ path: Results are already available, just generate visualization
        parts.append(f"The user asked: {question}\n")
        parts.append("The query has already been executed. Here are the results:\n")
        parts.append(f"SQL Query: {faq_data.get('sql_query', '')}\n")
        parts.append(f"Columns: {faq_data.get('columns', [])}\n")

        results = faq_data.get('results', [])
        # Truncate results for token efficiency
        display_results = results[:50] if len(results) > 50 else results
        parts.append(f"Results ({len(results)} rows):\n{display_results}\n")
        parts.append(
            "Format these results as an HTML table response following the output format rules. "
            "Do NOT call execute_sql - the data is already provided above. "
            "Include the SQL query at the end of your response."
        )
    else:
        # Normal path: Analyze question, generate SQL, execute, visualize
        parts.append(question)

    return "\n\n".join(parts)


def _validate_and_clean_messages(messages: List[Any]) -> List[Any]:
    """
    Validate and clean conversation messages for Bedrock API compatibility.

    Fixes common validation errors:
    1. Thinking blocks must come first in assistant messages
    2. toolUse must have matching toolResult
    3. toolResult must have matching toolUse

    Args:
        messages: List of conversation messages

    Returns:
        Cleaned messages list
    """
    if not messages:
        return messages

    cleaned = []
    tool_use_ids = set()
    tool_result_ids = set()

    # First pass: collect all toolUse and toolResult IDs
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        content = msg.get('content', [])
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    if 'toolUse' in block:
                        tool_use_ids.add(block['toolUse'].get('toolUseId'))
                    if 'toolResult' in block:
                        tool_result_ids.add(block['toolResult'].get('toolUseId'))

    # Second pass: clean messages
    for msg in messages:
        if not isinstance(msg, dict):
            cleaned.append(msg)
            continue

        role = msg.get('role', '')
        content = msg.get('content', [])

        if role == 'assistant' and isinstance(content, list):
            # Reorder: thinking first, then text, then toolUse
            thinking_blocks = []
            text_blocks = []
            tool_blocks = []
            other_blocks = []

            for block in content:
                if isinstance(block, dict):
                    if 'thinking' in block or block.get('type') == 'thinking':
                        thinking_blocks.append(block)
                    elif 'text' in block:
                        text_blocks.append(block)
                    elif 'toolUse' in block:
                        # Only keep if matching toolResult exists
                        tool_id = block['toolUse'].get('toolUseId')
                        if tool_id in tool_result_ids:
                            tool_blocks.append(block)
                    else:
                        other_blocks.append(block)
                else:
                    other_blocks.append(block)

            reordered = thinking_blocks + text_blocks + tool_blocks + other_blocks
            if reordered:
                cleaned.append({**msg, 'content': reordered})

        elif role == 'user' and isinstance(content, list):
            # Remove orphan toolResult blocks
            cleaned_content = []
            for block in content:
                if isinstance(block, dict) and 'toolResult' in block:
                    tool_id = block['toolResult'].get('toolUseId')
                    if tool_id in tool_use_ids:
                        cleaned_content.append(block)
                else:
                    cleaned_content.append(block)

            if cleaned_content:
                cleaned.append({**msg, 'content': cleaned_content})
        else:
            cleaned.append(msg)

    return cleaned
