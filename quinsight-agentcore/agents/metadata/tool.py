"""
Metadata Agent Tool - Schema Discovery and Grounding Payload Generation

This module implements the Metadata Agent as a callable tool function following the
Strands Agents SDK "Agents as Tools" pattern. The Metadata Agent is responsible for
converting natural language questions into structured grounding payloads that contain
schema information required for SQL generation.

ARCHITECTURE:
------------
The Metadata Agent operates in two phases:
1. Schema Discovery: Loads metadata instructions from DynamoDB table (quinstreet_metadata_instructions)
2. Grounding Generation: Uses Claude 3 Sonnet to analyze the question and extract:
   - Tables: Relevant database tables for the query
   - Columns: Required columns from those tables
   - Joins: Table relationships and join conditions
   - Filters: WHERE clause conditions
   - Aggregations: GROUP BY and aggregate functions
   - Formulas: Calculated fields and expressions
   - Ordering: ORDER BY clauses
   - Limits: Result set size constraints
   - Having: HAVING clause conditions for grouped data

GROUNDING PAYLOAD STRUCTURE:
----------------------------
The agent generates a JSON payload with the following structure:
{
    "tables": ["table1", "table2"],
    "columns": ["col1", "col2", "col3"],
    "joins": [{"type": "INNER", "table1": "...", "table2": "...", "condition": "..."}],
    "filters": [{"column": "...", "operator": "...", "value": "..."}],
    "group_by": ["col1"],
    "aggregations": [{"function": "SUM", "column": "revenue"}],
    "formulas": [{"name": "profit", "expression": "revenue - cost"}],
    "order_by": [{"column": "...", "direction": "ASC"}],
    "limit": 100,
    "having": [{"column": "...", "operator": "...", "value": "..."}],
    "question": "original NL question"
}

PERFORMANCE OPTIMIZATIONS:
--------------------------
- Singleton pattern for agent instance (reused across invocations)
- Cached metadata instructions from DynamoDB (per instructions_type)
- Lazy initialization of AWS clients (DynamoDB, config)
- Multiple path resolution for prompts/config (Docker + local development)

INTEGRATION:
------------
The Metadata Agent is called directly by the Supervisor Agent in the non-FAQ path.
The grounding payload it generates is then passed to the QueryExec Agent for SQL
generation and execution.
"""

import json
import logging
import re
import threading

# Configure logging first, before any logger usage
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
import os
import time
import boto3
from pathlib import Path
from typing import Any, Dict, Optional
from contextlib import contextmanager

# Import shared metrics utility
try:
    from shared.metrics import extract_agent_metrics
except ImportError:
    # Fallback if shared module not available
    extract_agent_metrics = None

try:
    from strands import Agent, tool
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

# Import Langfuse for observability
try:
    from observability.langfuse_config import get_langfuse_client
    langfuse_client = get_langfuse_client()
except ImportError:
    logger.warning("Failed to import Langfuse, tracing will be disabled")
    langfuse_client = None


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
                "component": "metadata",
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
                    "component": "metadata",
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
                "component": "metadata",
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
                "component": "metadata",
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
                        "component": "metadata",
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
                        "component": "metadata",
                        "span_name": name,
                        "error": str(err),
                        "event": "child_span_end_failed"
                    },
                    exc_info=True
                )

# Per-instructions_type cache for agent instances - one agent per role for correct instructions
# Each instructions_type (role) gets its own agent instance with role-specific metadata instructions
# This ensures that even if the first request uses wrong instructions_type, subsequent requests
# with correct instructions_type will get the right agent
_metadata_agent_cache = {}

# Cache for metadata instructions loaded from DynamoDB
# Instructions are cached per instructions_type to avoid repeated DynamoDB reads
# Cache structure: {instructions_type: instructions_text}
_metadata_instructions_cache = None

# AWS clients initialized lazily to avoid module-level initialization failures
# Lazy initialization supports both local development and Docker deployment scenarios
_dynamodb_resource = None
_config_cache = None

def get_dynamodb_resource():
    """
    Get or create DynamoDB resource using lazy initialization pattern.
    
    Lazy initialization ensures the DynamoDB resource is only created when needed,
    avoiding module-level initialization failures in environments where AWS credentials
    may not be immediately available (e.g., during import in local development).
    
    Returns:
        boto3 DynamoDB resource instance (singleton pattern)
    """
    global _dynamodb_resource
    if _dynamodb_resource is None:
        # Get region from environment variable or default to us-west-2
        # Supports both AWS_REGION and AWS_DEFAULT_REGION for compatibility
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _dynamodb_resource = boto3.resource('dynamodb', region_name=region)
    return _dynamodb_resource


def _load_config() -> dict:
    """
    Load configuration from env/dev.json with caching for performance.
    
    This function implements a singleton pattern with caching, loading the configuration
    file only once per process. It tries multiple file paths to support both Docker
    container and local development environments.
    
    PATH RESOLUTION ORDER:
    1. /app/env/dev.json (Docker container path)
    2. Relative path from tool.py location (quinsight-agentcore/env/dev.json)
    3. env/dev.json (current working directory)
    4. ./env/dev.json (relative to CWD)
    
    CONFIGURATION STRUCTURE:
    The config file contains:
    {
        "bedrock_model_id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
        ...
    }
    
    Returns:
        Configuration dictionary with bedrock_model_id and other settings
        
    Note:
        Configuration is cached after first load. Subsequent calls return cached values.
    """
    global _config_cache
    
    if _config_cache is not None:
        return _config_cache
    
    try:
        # Try multiple paths for config file
        config_paths = [
            Path('/app/env/dev.json'),  # Docker container path
        ]
        
        # Add path relative to this file location
        try:
            tool_file = Path(__file__).resolve()
            relative_path = tool_file.parent.parent.parent / 'env' / 'dev.json'
            config_paths.append(relative_path)
        except Exception as e:
            logger.debug(
                "Could not resolve config path from __file__",
                extra={
                    "component": "metadata",
                    "error": str(e),
                    "event": "config_path_resolution_failed"
                }
            )
        
        # Add paths relative to current working directory
        config_paths.extend([
            Path('env/dev.json'),
            Path('./env/dev.json')
        ])
        
        # Try to load config from file
        for config_path in config_paths:
            try:
                if config_path.exists() and config_path.is_file():
                    with open(config_path, 'r', encoding='utf-8') as f:
                        _config_cache = json.load(f)
                    logger.info(
                        "Loaded config from file",
                        extra={
                            "component": "metadata",
                            "config_path": str(config_path),
                            "event": "config_loaded"
                        }
                    )
                    return _config_cache
            except Exception as e:
                logger.debug(
                    "Failed to load config from file",
                    extra={
                        "component": "metadata",
                        "config_path": str(config_path),
                        "error": str(e),
                        "event": "config_load_failed"
                    }
                )
                continue
        
        # If not loaded, use model from config file
        logger.warning("Config file not found, using model from config")
        try:
            from shared.model_config import get_metadata_model
            model_id = get_metadata_model()
        except Exception:
            model_id = "anthropic.claude-3-5-sonnet-20241022-v2:0"
        
        _config_cache = {"bedrock_model_id": model_id}
        return _config_cache
        
    except Exception as e:
        logger.error(
            "Failed to load config",
            extra={
                "component": "metadata",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "config_load_failed"
            },
            exc_info=True
        )
        try:
            from shared.model_config import get_metadata_model
            model_id = get_metadata_model()
        except Exception:
            model_id = "anthropic.claude-3-5-sonnet-20241022-v2:0"
        
        _config_cache = {"bedrock_model_id": model_id}
        return _config_cache


def _load_metadata_instructions(instructions_type: str = "default") -> Optional[str]:
    """
    Load metadata instructions from DynamoDB table with caching.
    
    This function retrieves schema metadata instructions from the DynamoDB table
    (quinstreet_metadata_instructions). The instructions contain information about:
    - Available tables and their schemas
    - Column definitions and data types
    - Table relationships and join conditions
    - Business logic and formulas
    - Data constraints and validation rules
    
    CACHING STRATEGY:
    Instructions are cached per instructions_type to avoid repeated DynamoDB reads.
    The cache is stored in memory and persists for the lifetime of the process.
    
    DYNAMODB TABLE STRUCTURE:
    Table: quinstreet_metadata_instructions
    Partition Key: instructions_type (String)
    Attributes:
        - Instructions: String (contains the full metadata instructions text)
    
    Args:
        instructions_type: Type of instructions to load (default: "default")
                        role-based types (e.g., "Personal Loans", "Credit")
                         determined from JWT token
        
    Returns:
        Instructions text string containing schema metadata, or None if not found
        
    Note:
        Instructions are cached after first load. Subsequent calls with the same
        instructions_type return cached values without DynamoDB read.
    """
    global _metadata_instructions_cache
    
    # Cache check
    cache_key = instructions_type
    if _metadata_instructions_cache and cache_key in _metadata_instructions_cache:
        logger.debug(
            "Using cached instructions",
            extra={
                "component": "metadata",
                "instructions_type": instructions_type,
                "event": "using_cached_instructions"
            }
        )
        return _metadata_instructions_cache[cache_key]
    
    try:
        # Get table name from environment or use default
        table_name = os.environ.get('METADATA_INSTRUCTIONS_TABLE_NAME', 'quinstreet_metadata_instructions')
        table = get_dynamodb_resource().Table(table_name)
        
        logger.info(
            "Loading metadata instructions from DynamoDB",
            extra={
                "component": "metadata",
                "table_name": table_name,
                "instructions_type": instructions_type,
                "event": "loading_instructions"
            }
        )
        
        response = table.get_item(
            Key={
                'instructions_type': instructions_type
            }
        )
        
        if 'Item' in response:
            instructions = response['Item'].get('Instructions', '')
            
            # Cache instructions
            if _metadata_instructions_cache is None:
                _metadata_instructions_cache = {}
            _metadata_instructions_cache[cache_key] = instructions
            
            logger.info(
                "Loaded metadata instructions",
                extra={
                    "component": "metadata",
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
                    "component": "metadata",
                    "instructions_type": instructions_type,
                    "event": "instructions_not_found"
                }
            )
            return None
            
    except Exception as e:
        logger.error(
            "Failed to load metadata instructions from DynamoDB",
            extra={
                "component": "metadata",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "dynamodb_load_failed"
            },
            exc_info=True
        )
        return None


def _create_metadata_agent(instructions_type: str = "default") -> Agent:
    """
    Create and initialize Strands Agent for metadata grounding using per-instructions_type caching.
    
    This function implements per-instructions_type caching to ensure each role gets its own
    agent instance with the correct metadata instructions. This prevents issues where the
    first request might use wrong instructions_type and lock the session to wrong instructions.
    
    The agent is configured with:
    - Claude 3 Sonnet model (from config file)
    - System prompt loaded from prompts/metadata/system.md
    - DynamoDB metadata instructions appended to system prompt (role-specific)
    
    AGENT CONFIGURATION:
    The agent combines:
    1. Base system prompt (from file): Defines the agent's role and output format
    2. DynamoDB instructions: Schema metadata, tables, columns, relationships (role-specific)
    
    The combined prompt enables the agent to understand the database schema and generate
    accurate grounding payloads that reference valid tables and columns.
    
    PATH RESOLUTION:
    System prompt is loaded from multiple possible paths:
    1. /app/prompts/metadata/system.md (Docker container path)
    2. Relative path from tool.py location
    3. prompts/metadata/system.md (current working directory)
    4. ./prompts/metadata/system.md (relative to CWD)
    
    Args:
        instructions_type: Type of instructions to load from DynamoDB (default: "default")
                         Used to select the appropriate metadata instructions for the context
                         Each instructions_type gets its own cached agent instance
        
    Returns:
        Initialized Strands Agent instance (cached per instructions_type)
        
    Raises:
        Exception: If agent initialization fails (e.g., model not found, prompt file error)
        
    Note:
        Agent instances are cached per instructions_type in _metadata_agent_cache.
        Subsequent calls with the same instructions_type return the cached instance.
        Different instructions_type values get different agent instances with role-specific instructions.
    """
    global _metadata_agent_cache
    
    # Check if agent for this instructions_type already exists
    if instructions_type in _metadata_agent_cache:
        logger.debug(
            "Reusing cached Metadata Agent",
            extra={
                "component": "metadata",
                "instructions_type": instructions_type,
                "event": "reusing_cached_agent"
            }
        )
        return _metadata_agent_cache[instructions_type]
    
    logger.info(
        "Initializing Metadata Agent",
        extra={
            "component": "metadata",
            "instructions_type": instructions_type,
            "event": "agent_initialization_start"
        }
    )
    try:
        # Try multiple paths for system prompt
        prompt_paths = [
            Path('/app/prompts/metadata/system.md'),  # Docker container path
        ]
        
        # Add path relative to this file location
        try:
            tool_file = Path(__file__).resolve()
            relative_path = tool_file.parent.parent.parent / 'prompts' / 'metadata' / 'system.md'
            prompt_paths.append(relative_path)
            logger.debug(
                "Trying relative path from tool.py",
                extra={
                    "component": "metadata",
                    "relative_path": str(relative_path),
                    "event": "trying_relative_path"
                }
            )
        except Exception as e:
            logger.debug(
                "Could not resolve path from __file__",
                extra={
                    "component": "metadata",
                    "error": str(e),
                    "event": "path_resolution_failed"
                }
            )
        
        # Add paths relative to current working directory
        prompt_paths.extend([
            Path('prompts/metadata/system.md'),
            Path('./prompts/metadata/system.md')
        ])
        
        # Try to load system prompt from file
        system_prompt = None
        loaded = False
        for prompt_path in prompt_paths:
            try:
                if prompt_path.exists() and prompt_path.is_file():
                    with open(prompt_path, 'r', encoding='utf-8') as f:
                        system_prompt = f.read()
                    logger.info(
                        "Loaded system prompt from file",
                        extra={
                            "component": "metadata",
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
                        "component": "metadata",
                        "prompt_path": str(prompt_path),
                        "error": str(e),
                        "event": "prompt_load_failed"
                    }
                )
                continue
        
        # If not loaded, use default prompt
        if not loaded or not system_prompt:
            logger.warning("System prompt file not found in any location, using default prompt")
            system_prompt = """You are a metadata grounding agent. Convert natural language questions to structured grounding payloads.

Your role is to analyze the user's question and extract structured information about:
- Tables involved
- Columns needed
- Joins required
- Filters to apply
- Grouping and aggregations
- Calculated formulas

Use the metadata instructions provided below to understand the available schema, columns, tables, joins, and formulas.

Return ONLY valid JSON matching the grounding payload structure - no explanations or text outside the JSON."""
        
        # Load instructions from DynamoDB for THIS instructions_type
        db_instructions = _load_metadata_instructions(instructions_type)
        
        # Combine system prompt with DynamoDB instructions
        if db_instructions:
            system_prompt = system_prompt + "\n\n## Metadata Instructions\n\n" + db_instructions
            logger.info(
                "Combined system prompt with DynamoDB instructions",
                extra={
                    "component": "metadata",
                    "instructions_type": instructions_type,
                    "event": "prompt_combined"
                }
            )
        else:
            logger.warning(
                "No DynamoDB instructions found, using system prompt only",
                extra={
                    "component": "metadata",
                    "instructions_type": instructions_type,
                    "event": "using_system_prompt_only"
                }
            )
        
        # Ensure system_prompt is set
        if not system_prompt:
            raise ValueError("system_prompt is not set - this should never happen")
        
        # Load model ID from config file
        config = _load_config()
        try:
            from shared.model_config import get_metadata_model
            model_id = config.get("bedrock_model_id", get_metadata_model())
            logger.info(
                "Using Metadata model from config",
                extra={
                    "component": "metadata",
                    "model_id": model_id,
                    "event": "model_config_loaded"
                }
            )
        except Exception:
            model_id = config.get("bedrock_model_id", "anthropic.claude-3-5-sonnet-20241022-v2:0")
            logger.info(
                "Using Metadata model from fallback",
                extra={
                    "component": "metadata",
                    "model_id": model_id,
                    "event": "model_fallback_used"
                }
            )
        
        # Create agent with role-specific name for better observability
        agent = Agent(
            model=model_id,
            name=f"quinsight_metadata_agent_{instructions_type}",
            description=f"Metadata Agent - Converts NL questions to grounding payloads (type: {instructions_type})",
            system_prompt=system_prompt
        )
        
        # Cache agent per instructions_type
        _metadata_agent_cache[instructions_type] = agent
        
        logger.info(
            "Metadata Agent initialized successfully",
            extra={
                "component": "metadata",
                "instructions_type": instructions_type,
                "event": "agent_initialization_complete"
            }
        )
        return agent
        
    except Exception as e:
        logger.error(
            "Failed to initialize Metadata Agent",
            extra={
                "component": "metadata",
                "instructions_type": instructions_type,
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "agent_initialization_failed"
            },
            exc_info=True
        )
        raise


# Use shared metrics utility (imported at top of file)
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


def _parse_agent_response(response: Any) -> str:
    """
    Parse and format agent response into grounding payload JSON format.
    
    This function handles multiple response formats from the Strands Agent SDK and
    extracts the JSON grounding payload. It performs:
    1. Content extraction from various response structures
    2. Markdown code block removal (```json ... ```)
    3. JSON parsing and validation
    4. Error handling with structured error responses
    
    RESPONSE FORMAT HANDLING:
    The function supports multiple response formats:
    - String: Direct JSON string
    - Dict: Dictionary with JSON string
    - AgentResult: Strands SDK response object with message/content attributes
    - Custom objects: Objects with content/text attributes
    
    JSON EXTRACTION:
    If the response contains markdown code blocks, they are stripped before parsing.
    If JSON is embedded in text, regex extraction is attempted.
    
    ERROR HANDLING:
    If parsing fails, the function returns a structured error payload:
    {
        "error": "Failed to parse agent response as JSON",
        "raw_response": "..."
    }
    
    Args:
        response: Response from Strands Agent (various formats supported)
        
    Returns:
        JSON string with grounding payload structure:
        {
            "tables": [...],
            "columns": [...],
            "joins": [...],
            "filters": [...],
            ...
        }
        
        Or error payload:
        {
            "error": "...",
            "raw_response": "..."
        }
    """
    try:
        # Extract text content from AgentResult - handle multiple response formats
        content = None
        
        # Try different response attribute patterns
        if isinstance(response, str):
            content = response
        elif isinstance(response, dict):
            content = json.dumps(response, default=str)
        elif hasattr(response, 'message'):
            message = response.message
            if isinstance(message, dict):
                if 'content' in message:
                    content_list = message['content']
                    content = ""
                    for block in content_list:
                        if isinstance(block, dict):
                            content += block.get('text', '')
                        elif hasattr(block, 'text'):
                            content += block.text
                elif 'text' in message:
                    content = message['text']
            else:
                if hasattr(message, 'content'):
                    content_list = message.content
                    content = ""
                    for block in content_list:
                        if isinstance(block, dict):
                            content += block.get('text', '')
                        elif hasattr(block, 'text'):
                            content += block.text
                elif hasattr(message, 'text'):
                    content = message.text
        elif hasattr(response, 'content'):
            content = response.content
        elif hasattr(response, 'text'):
            content = response.text
        
        if not content:
            error_msg = f"Could not extract content from response. Response type: {type(response)}"
            logger.error(
                "Could not extract content from response",
                extra={
                    "component": "metadata",
                    "response_type": str(type(response)),
                    "event": "content_extraction_failed"
                }
            )
            raise ValueError("No content found in response")
        
        # Clean up the text
        if isinstance(content, str):
            content = content.strip()
            # Remove markdown code blocks if present
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*$', '', content)
            content = content.strip()
        
        # Try to parse as JSON
        try:
            parsed = json.loads(content)
            
            # Validate grounding payload structure (basic check)
            if isinstance(parsed, dict):
                # Ensure question field is present (will be added by supervisor if missing)
                logger.info("Parsed grounding payload successfully")
                return json.dumps(parsed, default=str, indent=2)
            else:
                raise ValueError("Response is not a dictionary")
                
        except json.JSONDecodeError:
            # Content is not JSON, try to extract JSON from text
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    if isinstance(parsed, dict):
                        logger.info("Extracted grounding payload from text")
                        return json.dumps(parsed, default=str, indent=2)
                except json.JSONDecodeError:
                    pass
            
            # If we can't parse JSON, return error response
            logger.warning("Could not parse JSON from response")
            error_payload = {
                "error": "Failed to parse agent response as JSON",
                "raw_response": content[:500] if len(content) > 500 else content
            }
            return json.dumps(error_payload, default=str, indent=2)
            
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        error_payload = {
            "error": f"Failed to process grounding payload: {str(e)}"
        }
        return json.dumps(error_payload, default=str, indent=2)


@tool
def metadata_agent_tool(
    question: str,
    instructions_type: str = "default",
    parent_span: Optional[Any] = None
) -> str:
    """
    Convert natural language question to structured grounding payload with detailed Langfuse tracing.
    
    This is the main entry point for the Metadata Agent tool. It orchestrates the
    complete grounding payload generation process:
    1. Validates input parameters
    2. Loads metadata instructions from DynamoDB (cached)
    3. Gets or creates the metadata agent (singleton)
    4. Invokes the agent with the question and instructions
    5. Parses and validates the response
    6. Ensures question field is included in payload
    
    GROUNDING PAYLOAD GENERATION:
    The agent analyzes the natural language question and extracts:
    - Tables: Relevant database tables (from schema metadata)
    - Columns: Required columns from those tables
    - Joins: Table relationships and join conditions
    - Filters: WHERE clause conditions (including relative dates)
    - Aggregations: GROUP BY and aggregate functions
    - Formulas: Calculated fields and expressions
    - Ordering: ORDER BY clauses
    - Limits: Result set size constraints
    - Having: HAVING clause conditions
    
    RELATIVE DATE HANDLING:
    The agent is instructed to use relative date objects for relative dates:
    - "last month" → {"relative": "last", "unit": "month", "count": 1}
    - NOT hardcoded dates like "2024-10-01"
    
    ERROR HANDLING:
    All errors are caught and returned as structured error payloads:
    {
        "error": "Error message",
        "question": "original question"
    }
    
    Args:
        question: Natural language question from the user
                 Example: "Show me top 10 vendors by revenue last month"
        instructions_type: Type of instructions to load from DynamoDB (default: "default")
                         Future: Will support role-based types (e.g., "admin", "user")
        trace_id: Langfuse trace ID for distributed tracing (optional)
        parent_obs_id: Parent observation ID for span hierarchy (optional)
        
    Returns:
        JSON string with grounding payload structure:
        {
            "tables": ["table1", "table2"],
            "columns": ["col1", "col2", "col3"],
            "joins": [{"type": "INNER", "table1": "...", "table2": "...", "condition": "..."}],
            "filters": [{"column": "...", "operator": "...", "value": "..."}],
            "group_by": ["col1"],
            "aggregations": [{"function": "SUM", "column": "revenue"}],
            "formulas": [{"name": "profit", "expression": "revenue - cost"}],
            "order_by": [{"column": "...", "direction": "DESC"}],
            "limit": 10,
            "having": [...],
            "question": "original NL question"
        }
        
        Or error payload:
        {
            "error": "Error message",
            "question": "original question"
        }
        
    Raises:
        ValueError: If required parameters are missing (question is None or empty)
        
    Note:
        This function is decorated with @tool to make it callable as a Strands tool.
        It is called directly by the Supervisor Agent in the non-FAQ path.
    """
    
    # Use parent span from supervisor to create child spans for detailed flowchart
    obs = parent_span  # Parent span created by supervisor
    
    try:
        # Step 1: Validate inputs
        logger.info(
            "Metadata agent tool invoked",
            extra={
                "component": "metadata",
                "question_length": len(question) if question else 0,
                "instructions_type": instructions_type,
                "event": "metadata_agent_invoked"
            }
        )
        
        # FALLBACK: Extract role from question if instructions_type is default
        # This handles cases where Supervisor Agent didn't extract it properly from context
        if instructions_type == "default" and question:
            import re
            # Try to extract from "User Role: <role>" pattern in context message
            # Updated regex to match roles with spaces (e.g., "Personal Loans")
            # Match everything after "User Role: " until newline or end
            role_match = re.search(r'User\s+Role:\s*([^\n]+)', question, re.IGNORECASE)
            if role_match:
                extracted_role = role_match.group(1).strip()
                # Preserve exact case - don't convert to lowercase
                # Header sends exact DynamoDB keys: "Credit" or "Personal Loans"
                instructions_type = extracted_role
                logger.warning(
                    "⚠️  Fallback extraction: instructions_type was 'default', but extracted role '%s' from question text. "
                    "Supervisor Agent should have extracted this from context.",
                    extracted_role
                )
            else:
                logger.info("Using default instructions_type (no role found in question text)")
        
        # Validate inputs
        if not question:
            raise ValueError("Missing required parameter: question")
        if not isinstance(question, str):
            raise ValueError("question must be a string")
        
        # Step 2: metadata_load_instructions - load from DynamoDB
        with _child_span(obs, "metadata_load_instructions", span_type="event") as load_span:
            if load_span:
                load_span.update(input={"instructions_type": instructions_type})
            
            # Load instructions from DynamoDB (will cache)
            db_instructions = _load_metadata_instructions(instructions_type)
            
            if load_span:
                load_span.update(
                    output={
                        "instructions_length": len(db_instructions) if db_instructions else 0,
                        "cached": instructions_type in _metadata_instructions_cache if _metadata_instructions_cache else False
                    }
                )
        
        # If instructions not found, return error payload
        if not db_instructions:
            error_msg = f"Metadata instructions not found for type: {instructions_type}"
            logger.error(
                "Metadata instructions not found",
                extra={
                    "component": "metadata",
                    "instructions_type": instructions_type,
                    "event": "instructions_not_found"
                }
            )
            # Industry standard: Update span with error status
            if load_span:
                _update_span_with_error(
                    load_span,
                    error=ValueError(error_msg),
                    error_message=error_msg,
                    instructions_type=instructions_type
                )
            error_payload = {
                "error": error_msg,
                "question": question
            }
            return json.dumps(error_payload, default=str, indent=2)
        
        # Step 3: metadata_get_agent - get or create agent
        with _child_span(obs, "metadata_get_agent", span_type="event") as agent_span:
            if agent_span:
                agent_span.update(input={"instructions_type": instructions_type})
            
            # Get or create the metadata agent (will reload if instructions changed)
            agent = _create_metadata_agent(instructions_type)
            
            if agent_span:
                agent_span.update(output={"agent_created": agent is not None})
        
        # Step 4: metadata_invoke_agent - invoke agent with question
        with _child_span(obs, "metadata_invoke_agent", span_type="generation") as claude_span:
            # Build message for agent
            enhanced_message = f"""Convert the following natural language question into a structured grounding payload.

Question: {question}

Extract all required information and return ONLY valid JSON matching the grounding payload structure. Use relative date objects for relative dates (e.g., "last month" → {{"relative": "last", "unit": "month", "count": 1}}), NOT hardcoded dates. Include ALL columns needed for business logic. Include order_by, limit, and having when user intent requires them.

Return ONLY valid JSON - no explanations or text outside the JSON."""
            
            if claude_span:
                # Get model ID for token calculation
                try:
                    from shared.model_config import get_metadata_model
                    model_id = get_metadata_model()
                except Exception:
                    model_id = "anthropic.claude-3-5-sonnet-20241022-v2:0"
                
                claude_span.update(
                    input=enhanced_message,  # Actual prompt text for token calculation
                    metadata={"model": model_id}  # Model name for tokenizer
                )
            
            claude_start = time.time()
            response = agent(enhanced_message)
            claude_duration = time.time() - claude_start
            
            # Log response type for debugging
            logger.info(
                "Agent response received",
                extra={
                    "component": "metadata",
                    "response_type": str(type(response)),
                    "event": "agent_response_received"
                }
            )
            
            # Extract metrics from AgentResult
            agent_metrics = _extract_agent_metrics(response)
            
            # Log metrics for observability
            if agent_metrics:
                logger.info(
                    "[METRICS] Metadata Agent - duration=%.3fs, cycles=%d, tokens=%d (in=%d, out=%d), latency=%.1fms",
                    agent_metrics.get('total_duration', claude_duration),
                    agent_metrics.get('cycle_count', 0),
                    agent_metrics.get('tokens', {}).get('total', 0),
                    agent_metrics.get('tokens', {}).get('input', 0),
                    agent_metrics.get('tokens', {}).get('output', 0),
                    agent_metrics.get('latency_ms', 0)
                )
            # Extract response text for token calculation
            response_text = _parse_agent_response(response)
            
            if claude_span:
                # Calculate usage and cost for Langfuse tracking
                # Reference: https://langfuse.com/docs/observability/features/token-and-cost-tracking
                try:
                    from agents.queryexec.query_executor import _calculate_usage_and_cost
                    usage_cost = _calculate_usage_and_cost(agent_metrics, model_id)
                    
                    # Update span with usage and cost details
                    update_kwargs = {
                        "output": response_text,
                        "usage_details": usage_cost["usage_details"]
                    }
                    if usage_cost["cost_details"]:
                        update_kwargs["cost_details"] = usage_cost["cost_details"]
                    
                    claude_span.update(**update_kwargs)
                    
                    # Also update metadata with Strands metrics for backward compatibility
                    span_metadata = {"duration_seconds": claude_duration}
                    if agent_metrics:
                        span_metadata.update({
                            "strands_total_duration": agent_metrics.get('total_duration', 0),
                            "strands_cycle_count": agent_metrics.get('cycle_count', 0),
                            "strands_tokens_total": agent_metrics.get('tokens', {}).get('total', 0),
                            "strands_tokens_input": agent_metrics.get('tokens', {}).get('input', 0),
                            "strands_tokens_output": agent_metrics.get('tokens', {}).get('output', 0),
                            "strands_latency_ms": agent_metrics.get('latency_ms', 0)
                        })
                    claude_span.update(metadata=span_metadata)
                except Exception as update_err:
                    logger.warning(
                        "Failed to update Langfuse generation with usage/cost",
                        extra={
                            "component": "metadata",
                            "error": str(update_err),
                            "event": "langfuse_update_failed"
                        }
                    )
                    # Fallback to original update without usage/cost
                    span_metadata = {"duration_seconds": claude_duration}
                    if agent_metrics:
                        span_metadata.update({
                            "strands_total_duration": agent_metrics.get('total_duration', 0),
                            "strands_cycle_count": agent_metrics.get('cycle_count', 0),
                            "strands_tokens_total": agent_metrics.get('tokens', {}).get('total', 0),
                            "strands_tokens_input": agent_metrics.get('tokens', {}).get('input', 0),
                            "strands_tokens_output": agent_metrics.get('tokens', {}).get('output', 0),
                            "strands_latency_ms": agent_metrics.get('latency_ms', 0)
                        })
                    claude_span.update(
                        output=response_text,
                        metadata=span_metadata
                    )
        
        # Step 5: metadata_parse_response - parse grounding payload
        with _child_span(obs, "metadata_parse_response", span_type="event") as parse_span:
            # Parse and format the response
            result = _parse_agent_response(response)
            
            if parse_span:
                parse_span.update(
                    output={
                        "result_length": len(result),
                        "parsed_successfully": True
                    }
                )
        
        # Ensure question is included in payload and add agent metrics
        try:
            parsed_result = json.loads(result)
            if "question" not in parsed_result or not parsed_result["question"]:
                parsed_result["question"] = question
            # Add agent metrics to the response (will be extracted by supervisor)
            if agent_metrics:
                parsed_result["_agent_metrics"] = {
                    "agent_name": "metadata",
                    "duration": agent_metrics.get('total_duration', 0),
                    "cycles": agent_metrics.get('cycle_count', 0),
                    "tokens": agent_metrics.get('tokens', {}),
                    "latency_ms": agent_metrics.get('latency_ms', 0)
                }
            result = json.dumps(parsed_result, default=str, indent=2)
        except json.JSONDecodeError:
            # If result is not valid JSON, it's already an error payload
            pass
        
        logger.info("Metadata grounding complete")
        return result
        
    except ValueError as e:
        error_msg = f"Validation error: {str(e)}"
        logger.error(
            "Validation error in metadata agent tool",
            extra={
                "component": "metadata",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "validation_error"
            },
            exc_info=True
        )
        # Industry standard: Update span with error status if available
        if obs:
            try:
                _update_span_with_error(
                    obs,
                    error=e,
                    error_message=error_msg,
                    error_category="validation"
                )
            except Exception:
                pass  # Don't fail on span update error
        error_payload = {
            "error": error_msg,
            "question": question if question else ""
        }
        # Industry standard: Flush with timeout before returning
        _flush_langfuse_with_timeout(timeout=2.0)
        return json.dumps(error_payload, default=str, indent=2)
    except Exception as e:
        error_msg = f"Metadata grounding failed: {str(e)}"
        logger.error(
            "Error in metadata agent tool",
            extra={
                "component": "metadata",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "metadata_grounding_failed"
            },
            exc_info=True
        )
        # Industry standard: Update span with error status if available
        if obs:
            try:
                _update_span_with_error(
                    obs,
                    error=e,
                    error_message=error_msg,
                    error_category="execution"
                )
            except Exception:
                pass  # Don't fail on span update error
        error_payload = {
            "error": error_msg,
            "question": question if question else ""
        }
        # Industry standard: Flush with timeout before returning
        _flush_langfuse_with_timeout(timeout=2.0)
        return json.dumps(error_payload, default=str, indent=2)

