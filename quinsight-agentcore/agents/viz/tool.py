"""
Visualization Agent Tool

Implements the Visualization Agent as a callable tool function for the Supervisor Agent.
Uses the Strands Agents SDK "Agents as Tools" pattern to provide visualization
generation capabilities.

The tool analyzes SQL query results and generates Recharts-compatible visualizations
with KPIs, insights, and recommendations using Claude 3 Sonnet.
"""

import json
import logging
import re
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from contextlib import contextmanager

try:
    from strands import Agent, tool
    # Try to import MaxTokensReachedException if available
    try:
        from strands.exceptions import MaxTokensReachedException
    except ImportError:
        MaxTokensReachedException = None  # Not available in this version
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

# Ensure MaxTokensReachedException is defined even if import failed
if 'MaxTokensReachedException' not in globals():
    MaxTokensReachedException = None

try:
    from agents.viz.heuristics import analyze_data
except ImportError:
    from .heuristics import analyze_data

# Import Langfuse for observability
try:
    from observability.langfuse_config import get_langfuse_client
    langfuse_client = get_langfuse_client()
except ImportError:
    logger.warning("Failed to import Langfuse, tracing will be disabled")
    langfuse_client = None

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@contextmanager
def _child_span(parent_span, name: str, *, span_type: str = "span", **span_kwargs):
    """
    Safely create a Langfuse child span so we can build a hierarchy even if
    Langfuse is disabled or throws errors.
    """
    if not parent_span:
        yield None
        return

    try:
        if hasattr(parent_span, "start_observation"):
            span = parent_span.start_observation(
                name=name,
                as_type=span_type,
                **span_kwargs,
            )
        else:
            span = parent_span.start_span(name=name, **span_kwargs)
    except Exception as err:
        logger.warning("Failed to start child span %s: %s", name, err)
        span = None

    try:
        yield span
    finally:
        if span:
            try:
                span.end()
            except Exception as err:
                logger.warning("Failed to end child span %s: %s", name, err)

# Configuration: Model settings
# Load visualization model from config file (shared/model_config.json)
try:
    from shared.model_config import get_visualization_model
    CLAUDE_MODEL_ID = get_visualization_model()
    logger.info(f"Loaded visualization model from config: {CLAUDE_MODEL_ID}")
except Exception as e:
    logger.warning(f"Failed to load model config: {e}, using fallback")
    CLAUDE_MODEL_ID = os.getenv('CLAUDE_MODEL_ID', 'mistral.mistral-large-2407-v1:0')
BEDROCK_REGION = os.getenv('BEDROCK_REGION', 'us-west-2')
PROMPT_VERSION = os.getenv('PROMPT_VERSION', 'v1')  # Default to v1 for backward compatibility

# Constants (only for values used multiple times or in function defaults)
# Set to large values instead of None to avoid comparison errors
MAX_LOG_RESPONSE_LENGTH = float('inf')  # No limit - log complete responses
MAX_ERROR_PREVIEW_LENGTH = float('inf')  # No limit - log complete errors
MAX_RESULT_ROWS_FOR_AGENT = float('inf')  # No limit - pass all data rows
MAX_JSON_SIZE_FOR_AGENT = float('inf')  # No limit - pass complete JSON

# Singleton agent instance for performance optimization
_viz_agent_singleton = None


def _load_file_from_paths(filename: str, base_paths: List[Path]) -> Optional[str]:
    """
    Load a file by trying multiple paths.
    
    Tries each path in order and returns the content of the first file found.
    This is used for loading prompts, fewshots, and other configuration files
    that may be in different locations (Docker container, local development, etc.).
    
    Args:
        filename: Name of the file to load (e.g., 'system.md')
        base_paths: List of base paths to try (file will be appended to each)
        
    Returns:
        File content as string if found, None otherwise
    """
    for base_path in base_paths:
        try:
            file_path = base_path / filename if isinstance(base_path, Path) else Path(base_path) / filename
            if file_path.exists() and file_path.is_file():
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                logger.info(f"Loaded {filename} from file: {file_path}")
                return content
        except Exception as e:
            logger.debug(f"Failed to load {filename} from {file_path}: {str(e)}")
            continue
    
    return None


def _create_viz_agent() -> Agent:
    """
    Create and initialize Strands Agent for visualization generation.
    
    Implements singleton pattern for performance. Agent is configured with
    Claude 3 Sonnet and loads system prompt from file.
    
    Returns:
        Initialized Strands Agent instance (singleton)
        
    Raises:
        Exception: If agent initialization fails
    """
    global _viz_agent_singleton
    
    if _viz_agent_singleton is None:
        logger.info("Initializing Visualization Agent (singleton)")
        logger.info(f"Model: {CLAUDE_MODEL_ID}")
        try:
            # Try multiple paths: Docker container path, then relative paths for local development
            prompt_paths = [
                Path('/app/prompts/viz'),  # Docker container path
            ]
            
            # Add path relative to this file location
            try:
                tool_file = Path(__file__).resolve()
                relative_path = tool_file.parent.parent.parent / 'prompts' / 'viz'
                prompt_paths.append(relative_path)
                logger.debug("Trying relative path from tool.py: %s", relative_path)
            except Exception as e:
                logger.debug("Could not resolve path from __file__: %s", str(e))
            
            # Add paths relative to current working directory
            prompt_paths.extend([
                Path('prompts/viz'),
                Path('./prompts/viz')
            ])
            
            # Try to load system prompt from file using helper
            # Support v2/v3 prompts via PROMPT_VERSION environment variable
            if PROMPT_VERSION == 'v3':
                prompt_filename = 'system_v3.md'
            elif PROMPT_VERSION == 'v2':
                prompt_filename = 'system_v2.md'
            else:
                prompt_filename = 'system.md'
            system_prompt = _load_file_from_paths(prompt_filename, prompt_paths)
            
            # If not loaded, use default prompt
            if not system_prompt:
                logger.warning("System prompt file not found in any location, using default prompt")
                system_prompt = """You are a data visualization expert. Analyze SQL query results and generate visualizations.

CRITICAL OUTPUT FORMAT: Your response MUST be a single JSON object with this exact structure:
{
  "query": "<the original SQL query from the input message>",
  "result": [<the original query results array from the input message>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}

You MUST extract the SQL query and query results from the input message and include them in your response. The visualization field contains the visualization JSON.

Return ONLY valid JSON - no explanations or text outside the JSON."""
            
            # Ensure system_prompt is set (defensive check)
            if not system_prompt:
                raise ValueError("system_prompt is not set - this should never happen")
            
            # Load fewshots examples using helper (reuse same paths as system prompt)
            fewshots_prompt = _load_file_from_paths('fewshots.md', prompt_paths)
            
            # Append fewshots to system prompt if loaded
            if fewshots_prompt:
                system_prompt = system_prompt + "\n\n" + fewshots_prompt
                logger.info("Fewshots examples appended to system prompt")
            else:
                logger.warning("Fewshots file not found in any location - continuing without examples")
            
            # Create agent - Agent handles all data without truncation
            logger.info("Using standard Agent initialization")
            _viz_agent_singleton = Agent(
                model=CLAUDE_MODEL_ID,
                name="quinsight_viz_agent",
                description="Visualization Agent - Generates charts and insights from query results",
                system_prompt=system_prompt
            )
            
            logger.info("Visualization Agent initialized successfully (singleton)")
            
        except Exception as e:
            logger.error("Failed to initialize Visualization Agent: %s", str(e))
            raise
    
    return _viz_agent_singleton


def _extract_content_from_response(response: Any) -> str:
    """
    Extract text content from Strands Agent response.
    
    Handles various response formats and returns the raw text content.
    
    Args:
        response: Response from Strands Agent
        
    Returns:
        Raw text content as string
    """
    content = None
    
    # Try different response attribute patterns
    if isinstance(response, str):
        content = response
    elif isinstance(response, dict):
        content = json.dumps(response, default=str)
    elif hasattr(response, 'content'):
        content = response.content
    elif hasattr(response, 'text'):
        content = response.text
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
    elif hasattr(response, 'output') or hasattr(response, 'result'):
        content = getattr(response, 'output', None) or getattr(response, 'result', None)
        if content and not isinstance(content, str):
            content = json.dumps(content, default=str)
    
    # If still no content, try to convert response to string
    if not content:
        try:
            content = str(response)
            if content.startswith('<') and content.endswith('>'):
                if hasattr(response, '__dict__'):
                    content = json.dumps(response.__dict__, default=str)
        except Exception:
            pass
    
    if not content:
        logger.error(f"Could not extract content from response. Response type: {type(response)}, attributes: {dir(response)}")
        raise ValueError("No content found in response")
    
    return content if isinstance(content, str) else str(content)


def _extract_json_from_content(content: str) -> str:
    """
    Extract JSON from Claude's response content.
    
    Handles various response formats including [JSON] tags or raw JSON.
    
    Args:
        content: Raw response content from Claude
        
    Returns:
        Extracted JSON content as string
    """
    json_content = ""
    
    # Extract [JSON]...[/JSON] section (case-insensitive)
    json_match = re.search(
        r'\[JSON\](.*?)\[/JSON\]', 
        content, 
        re.DOTALL | re.IGNORECASE
    )
    if json_match:
        json_content = json_match.group(1).strip()
    else:
        # Fallback: try to extract JSON from the content if no [JSON] tags
        # Use balanced brace matching to find the complete JSON object
        brace_count = 0
        start_idx = -1
        best_json = None
        max_length = 0
        
        for i, char in enumerate(content):
            if char == '{':
                if brace_count == 0:
                    start_idx = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start_idx != -1:
                    candidate = content[start_idx:i+1]
                    # Try to parse it to verify it's valid JSON
                    try:
                        test_parsed = json.loads(candidate)
                        if len(candidate) > max_length:
                            max_length = len(candidate)
                            best_json = candidate
                    except:
                        pass
                    start_idx = -1
        
        if best_json:
            json_content = best_json.strip()
        else:
            # Last resort: use simple regex
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_content = json_match.group(0).strip()
            else:
                json_content = content
    
    return json_content


def _sanitize_json_control_chars(json_str: str) -> str:
    """
    Sanitize JSON string by escaping control characters inside string values.
    
    This function processes JSON character-by-character to properly escape
    control characters (characters with ord < 32) that appear inside JSON
    string values, while preserving the JSON structure.
    
    Args:
        json_str: JSON string that may contain control characters
        
    Returns:
        Sanitized JSON string with control characters properly escaped
    """
    sanitized = ""
    in_string = False
    escape_next = False
    i = 0
    
    while i < len(json_str):
        char = json_str[i]
        
        if escape_next:
            # We're in an escape sequence, just copy it
            sanitized += char
            escape_next = False
            i += 1
            continue
        
        if char == '\\':
            # Escape sequence starts
            sanitized += char
            escape_next = True
            i += 1
            continue
        
        # Check if this is a quote (and not escaped)
        # Need to check if there's an odd number of backslashes before it
        if char == '"':
            # Count consecutive backslashes before this quote
            backslash_count = 0
            j = i - 1
            while j >= 0 and json_str[j] == '\\':
                backslash_count += 1
                j -= 1
            # If even number of backslashes (or zero), this quote is not escaped
            if backslash_count % 2 == 0:
                in_string = not in_string
            sanitized += char
            i += 1
            continue
        
        if in_string:
            # We're inside a string value, escape control characters
            if ord(char) < 32:  # Control character
                if char == '\n':
                    sanitized += '\\n'
                elif char == '\r':
                    sanitized += '\\r'
                elif char == '\t':
                    sanitized += '\\t'
                else:
                    # Other control characters
                    sanitized += f'\\u{ord(char):04x}'
            else:
                sanitized += char
        else:
            # Outside string, just copy
            sanitized += char
        
        i += 1
    
    return sanitized


def _invoke_viz_agent(
    enhanced_message: str,
    system_prompt: str
) -> Tuple[str, Any]:
    """
    Invoke Claude using Strands Agent for visualization generation.
    
    Args:
        enhanced_message: User message to send to Claude
        system_prompt: System prompt for Claude (not used directly, but agent has it)
        
    Returns:
        Tuple of (text_content, raw_response)
    """
    try:
        agent = _create_viz_agent()
        response = agent(enhanced_message)
        
        # Extract content
        content = _extract_content_from_response(response)
        text_content = _extract_json_from_content(content)
        
        # Ensure text_content is not None
        if not text_content:
            logger.warning("No text content extracted from agent response")
            text_content = ""
        
        return text_content, response
    except Exception as e:
        logger.error(f"Error in _invoke_viz_agent: {str(e)}")
        # Return empty content but still raise to be caught by caller
        raise


def _parse_agent_response(
    text_content: str,
    sql_query: str,
    results: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Parse and format agent response into standardized JSON format.
    
    Handles various response formats and ensures output matches the expected
    visualization schema.
    
    Args:
        text_content: Text content from Claude (should contain JSON)
        sql_query: Original SQL query
        results: Original query results
        metadata: Optional request metadata
        
    Returns:
        JSON string with format: {query, result, visualization}
    """
    try:
        # Validate text_content
        if not text_content or not isinstance(text_content, str):
            logger.warning(f"Invalid text_content: {type(text_content)}, using empty string")
            text_content = ""
        
        # Clean up the text content
        content = text_content.strip()
        # Remove markdown code blocks more carefully
        content = re.sub(r'^```(?:json)?\s*', '', content, flags=re.MULTILINE)
        content = re.sub(r'\s*```\s*$', '', content, flags=re.MULTILINE)
        # Remove any leading/trailing whitespace or newlines
        content = content.strip()
        
        # If content looks like it might be JSON wrapped in text, try to extract it
        # Check if content starts with { (likely JSON) or has JSON-like structure
        if not content.startswith('{') and '{' in content:
            # Try to find the first { and extract from there
            first_brace = content.find('{')
            if first_brace > 0:
                logger.debug(f"Content doesn't start with {{, found at position {first_brace}, extracting from there")
                content = content[first_brace:]
        
        # If content is empty after cleaning, return error response
        if not content:
            logger.warning("Empty text content after cleaning - cannot parse JSON")
            error_response = {
                "query": sql_query,
                "result": results,
                "visualization": {
                    "status": "error",
                    "error": "Empty response from Claude - no content received"
                }
            }
            return json.dumps(error_response, default=str, indent=2)
        
        # Try to parse as JSON
        parsed = None
        parse_error_details = None
        try:
            # First, try direct parsing
            parsed = json.loads(content)
            logger.debug("Successfully parsed JSON directly")
        except json.JSONDecodeError as first_error:
            parse_error_details = str(first_error)
            logger.debug(f"Direct JSON parse failed: {parse_error_details}, trying alternatives")
            
            # If parsing fails due to control characters, try to sanitize them
            if "control character" in str(first_error).lower():
                try:
                    # Use helper function to sanitize control characters
                    sanitized = _sanitize_json_control_chars(content)
                    # Try parsing the sanitized version
                    parsed = json.loads(sanitized)
                    logger.debug("Successfully parsed JSON after sanitizing control characters")
                    content = sanitized  # Update content for later use
                except (json.JSONDecodeError, ValueError) as sanitize_error:
                    logger.debug(f"Sanitization didn't help: {str(sanitize_error)}")
                    # Continue to other strategies
                    pass
            
            # If sanitization didn't work, try double-encoding check
            if parsed is None:
                try:
                    # Try parsing as a string first, then parse the result
                    if content.startswith('"') and content.endswith('"'):
                        unquoted = json.loads(content)  # This gives us the inner string
                        if isinstance(unquoted, str):
                            # Now parse the inner JSON - might also have control characters
                            try:
                                parsed = json.loads(unquoted)
                                logger.debug("Successfully parsed double-encoded JSON")
                            except json.JSONDecodeError as inner_error:
                                # If inner JSON also has control characters, sanitize it
                                if "control character" in str(inner_error).lower():
                                    # Use helper function to sanitize the inner JSON
                                    sanitized_inner = _sanitize_json_control_chars(unquoted)
                                    parsed = json.loads(sanitized_inner)
                                    logger.debug("Successfully parsed double-encoded JSON after sanitizing inner JSON")
                                else:
                                    raise inner_error
                        else:
                            parsed = unquoted
                    else:
                        # Not double-encoded, continue to extraction strategies
                        pass
                except (json.JSONDecodeError, ValueError) as second_error:
                    logger.debug(f"Double-encoding parse also failed: {str(second_error)}")
                    # Continue to extraction strategies
                    parsed = None
        
        # If we successfully parsed JSON, process it
        if parsed is not None:
            try:
                # Check if agent already returned combined format
                if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
                    logger.info("Agent returned combined format with query, result, and visualization")
                    return json.dumps(parsed, default=str, indent=2)
                
                # Check if agent returned just visualization (needs to be combined)
                elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
                    logger.info("Agent returned visualization only, combining with query and result")
                    combined_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": parsed
                    }
                    return json.dumps(combined_response, default=str, indent=2)
                
                # Check if parsed dict looks like a visualization object (not just a data row)
                # A valid visualization should have at least one of: status, kpis, visualization, chart_type
                elif isinstance(parsed, dict):
                    has_visualization_structure = any(key in parsed for key in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    # Also check if it's NOT just a data row (data rows typically have column names as keys)
                    is_data_row = len(parsed) <= 5 and not has_visualization_structure
                    
                    if has_visualization_structure:
                        # It's a valid visualization object
                        return json.dumps(parsed, default=str, indent=2)
                    elif is_data_row:
                        # This looks like a single data row, not a visualization - return error response
                        logger.warning(f"Parsed JSON appears to be a single data row, not a visualization object. Keys: {list(parsed.keys())}")
                        error_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": {
                                "status": "error",
                                "error": f"Agent returned a data row instead of visualization object. Detected keys: {list(parsed.keys())}",
                                "raw_response_preview": json.dumps(parsed, default=str)[:500]
                            }
                        }
                        return json.dumps(error_response, default=str, indent=2)
                    else:
                        # Unknown format, but might be valid - return as-is
                        logger.warning(f"Unexpected visualization format, but returning anyway. Keys: {list(parsed.keys())}")
                        return json.dumps(parsed, default=str, indent=2)
                
                # If parsed is not a dict or doesn't match any pattern, wrap it in error response
                elif not isinstance(parsed, dict):
                    logger.warning(f"Parsed JSON is not a dict (type: {type(parsed)}), wrapping in error response")
                    error_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": {
                            "status": "error",
                            "error": f"Agent returned unexpected format: {type(parsed).__name__}",
                            "raw_response_preview": str(parsed)[:500]
                        }
                    }
                    return json.dumps(error_response, default=str, indent=2)
                
                # If it's a dict but doesn't match expected patterns, return as-is
                return json.dumps(parsed, default=str, indent=2)
            except Exception as e:
                logger.debug(f"Error processing parsed JSON: {str(e)}")
                # Continue to extraction strategies
        
        # If we get here, the initial parse failed, try extraction strategies
        # Content is not JSON, try to extract JSON from text
        logger.debug(f"Initial JSON parse failed, trying to extract JSON from text")
        logger.debug(f"Content length: {len(content)}, first 500 chars: {content[:500]}")
        
        # Try multiple extraction strategies
        json_candidates = []
        
        # Strategy 0: Try to find JSON object that starts at the beginning (most common case)
        brace_count = 0
        start_idx = -1
        for i, char in enumerate(content):
            if char == '{':
                if brace_count == 0:
                    start_idx = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start_idx != -1:
                    candidate = content[start_idx:i+1]
                    try:
                        test_parsed = json.loads(candidate)
                        if isinstance(test_parsed, dict):
                            json_candidates.append(("first_complete_json", candidate))
                            break
                    except:
                        pass
                    start_idx = -1
        
        # Strategy 1: Look for JSON in code blocks
        code_block_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
        if code_block_match:
            json_candidates.append(("code_block", code_block_match.group(1)))
        
        # Strategy 2: Try to find the largest JSON object (balanced braces)
        brace_count = 0
        start_idx = -1
        max_length = 0
        best_match = None
        for i, char in enumerate(content):
            if char == '{':
                if brace_count == 0:
                    start_idx = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start_idx != -1:
                    candidate = content[start_idx:i+1]
                    if len(candidate) > max_length:
                        max_length = len(candidate)
                        best_match = candidate
                    start_idx = -1
        if best_match and best_match not in [c[1] for c in json_candidates]:
            json_candidates.append(("balanced_braces", best_match))
        
        # Strategy 3: Look for JSON object with regex (fallback)
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
        if json_match:
            candidate = json_match.group(0)
            if candidate not in [c[1] for c in json_candidates]:
                json_candidates.append(("regex_match", candidate))
        
        # Try each candidate (prioritize first_complete_json if available)
        json_candidates.sort(key=lambda x: 0 if x[0] == 'first_complete_json' else 1)
        for strategy, candidate_json in json_candidates:
            try:
                candidate_clean = candidate_json.strip()
                # Try parsing first, and if it fails due to control characters, sanitize
                try:
                    parsed = json.loads(candidate_clean)
                except json.JSONDecodeError as candidate_error:
                    # If error is due to control characters, try sanitizing
                    if "control character" in str(candidate_error).lower():
                        # Use helper function to sanitize
                        sanitized_candidate = _sanitize_json_control_chars(candidate_clean)
                        # Try parsing sanitized version
                        parsed = json.loads(sanitized_candidate)
                        logger.debug(f"Successfully parsed {strategy} candidate after sanitizing control characters")
                    else:
                        # Not a control character error, re-raise
                        raise candidate_error
                
                # Process parsed JSON
                if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
                    logger.info(f"Extracted combined format from text using {strategy}")
                    return json.dumps(parsed, default=str, indent=2)
                elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
                    logger.info(f"Extracted visualization from text using {strategy}, combining with query and result")
                    combined_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": parsed
                    }
                    return json.dumps(combined_response, default=str, indent=2)
                elif isinstance(parsed, dict):
                    has_visualization_structure = any(key in parsed for key in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    is_data_row = len(parsed) <= 5 and not has_visualization_structure
                    if has_visualization_structure:
                        logger.info(f"Extracted visualization dict from text using {strategy}, combining with query and result")
                        combined_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": parsed
                        }
                        return json.dumps(combined_response, default=str, indent=2)
                    elif is_data_row:
                        logger.warning(f"Extracted dict appears to be a data row (keys: {list(parsed.keys())}), not a visualization. Continuing search...")
                        continue
                    else:
                        logger.info(f"Extracted dict from text using {strategy} (unknown format), using as visualization")
                        combined_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": parsed
                        }
                        return json.dumps(combined_response, default=str, indent=2)
            except json.JSONDecodeError:
                continue
        
        # If we can't parse JSON, return error response with detailed debugging
        logger.warning(f"Could not parse JSON from response after trying {len(json_candidates)} strategies")
        logger.warning(f"Content preview (first 1000 chars): {content[:1000] if content else 'Empty'}")
        logger.warning(f"Content preview (last 1000 chars): {content[-1000:] if content and len(content) > 1000 else content}")
        
        # Try one more time with the full content - sometimes the issue is with extraction
        # If content looks like it might be valid JSON, try parsing the whole thing
        if content and content.strip().startswith('{') and content.strip().endswith('}'):
            try:
                # Use helper function to sanitize control characters
                sanitized_content = _sanitize_json_control_chars(content.strip())
                # Try parsing the sanitized version
                final_attempt = json.loads(sanitized_content)
                if isinstance(final_attempt, dict):
                    logger.info("Successfully parsed JSON on final attempt after sanitizing control characters")
                    # Process it as if it was parsed successfully
                    if 'query' in final_attempt and 'result' in final_attempt and 'visualization' in final_attempt:
                        return json.dumps(final_attempt, default=str, indent=2)
                    elif 'visualization' in final_attempt:
                        combined = {
                            "query": sql_query,
                            "result": results,
                            "visualization": final_attempt.get('visualization', final_attempt)
                        }
                        return json.dumps(combined, default=str, indent=2)
            except json.JSONDecodeError as final_error:
                logger.debug(f"Final parse attempt also failed: {str(final_error)}")
        
        raw_response_preview = content[:MAX_ERROR_PREVIEW_LENGTH] if content and len(content) > MAX_ERROR_PREVIEW_LENGTH else (content if content else "Empty content")
        if content and len(content) > MAX_ERROR_PREVIEW_LENGTH:
            raw_response_preview += f"\n... (truncated, total length: {len(content)} chars)"
        error_response = {
            "query": sql_query,
            "result": results,
            "visualization": {
                "status": "error",
                "error": "Failed to parse agent response as JSON",
                "raw_response": raw_response_preview,
                "content_length": len(content) if content else 0,
                "parse_error": parse_error_details if parse_error_details else "Unknown parsing error"
            }
        }
        return json.dumps(error_response, default=str, indent=2)
            
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        error_response = {
            "query": sql_query,
            "result": results,
            "visualization": {
                "status": "error",
                "error": f"Failed to process visualization: {str(e)}"
            }
        }
        return json.dumps(error_response, default=str, indent=2)


@tool
def visualization_agent_tool(
    sql_query: str,
    results: Any,  # Can be List[Dict[str, Any]] or JSON string
    metadata: Optional[Dict[str, Any]] = None,
    parent_span: Optional[Any] = None
) -> str:
    """
    Generate data visualizations from SQL query results with detailed Langfuse tracing.
    
    Analyzes query results and generates Recharts-compatible visualizations with
    KPIs, insights, and recommendations using Claude 3 Sonnet.
    
    Args:
        sql_query: The SQL query that generated the results
        results: List of dictionaries representing query results, OR a JSON string that will be parsed.
            The tool handles both formats automatically.
        metadata: Optional metadata dictionary (can be Dict or JSON string - will be parsed)
        trace_id: Langfuse trace ID for distributed tracing (optional)
        parent_obs_id: Parent observation ID for span hierarchy (optional)
        
    Returns:
        JSON string with format:
        {
            "query": "<original SQL query>",
            "result": [<query results array>],
            "visualization": {...}
        }
        
    Raises:
        ValueError: If required parameters are missing
    """
    
    # Use parent span from supervisor to create child spans for detailed flowchart
    obs = parent_span  # Parent span created by supervisor
    
    try:
        # Step 1: Parse inputs
        # Parse results if it's a JSON string (from supervisor agent)
        parsed_results = results
        if isinstance(results, str):
            try:
                parsed_results = json.loads(results)
                logger.info("Parsed results from JSON string (length=%d)", len(results))
            except json.JSONDecodeError as e:
                logger.error("Failed to parse results JSON string: %s", str(e))
                raise ValueError(f"results must be a valid JSON string or list: {str(e)}")
        
        # Parse metadata if it's a JSON string
        parsed_metadata = metadata
        if metadata is not None and isinstance(metadata, str):
            try:
                parsed_metadata = json.loads(metadata)
                logger.info("Parsed metadata from JSON string")
            except json.JSONDecodeError as e:
                logger.warning("Failed to parse metadata JSON string, using as-is: %s", str(e))
                parsed_metadata = metadata
        
        # Initialize variables for error handling
        truncated_results = parsed_results if parsed_results else []
        original_result_count = len(parsed_results) if parsed_results else 0
        
        logger.info("Visualization agent tool invoked: query_length=%d, rows=%d", 
                   len(sql_query) if sql_query else 0, 
                   len(parsed_results) if parsed_results else 0)
        
        # Validate inputs
        if not sql_query:
            raise ValueError("Missing required parameter: sql_query")
        if not parsed_results:
            raise ValueError("Missing required parameter: results")
        if not isinstance(parsed_results, list):
            raise ValueError("results must be a list of dictionaries (or a JSON string representing a list)")
        
        # Truncate large datasets to avoid token limits
        # Strategy: First truncate by row count, then by JSON size if still too large
        original_result_count = len(parsed_results)
        truncated_results = parsed_results
        
        # Step 1: Pass all data to agent - no row truncation
        if MAX_RESULT_ROWS_FOR_AGENT and original_result_count > MAX_RESULT_ROWS_FOR_AGENT:
            logger.info(f"Large dataset: {original_result_count} rows (limit disabled - passing all data)")
            truncated_results = parsed_results  # No truncation
        else:
            truncated_results = parsed_results
        
        # Step 2: No JSON size truncation - pass all data to agent
        result_json = json.dumps(truncated_results, default=str)
        logger.info(f"Passing full dataset to visualization agent: {len(truncated_results)} rows, JSON size: {len(result_json)} chars")
        
        # result_json is now set and will be reused below
        
        # Step 2: Apply heuristics layer for pre-computed analysis
        with _child_span(obs, "viz_heuristics_analysis", span_type="event") as heuristics_span:
            heuristics_context = ""
            try:
                if heuristics_span:
                    heuristics_span.update(
                        input={
                            "result_count": len(truncated_results),
                            "sql_query": sql_query[:200]
                        }
                    )
                
                if truncated_results and isinstance(truncated_results, list):
                    heuristics_context = analyze_data(truncated_results, sql_query)
                    logger.info("Heuristics applied successfully: added %d characters", len(heuristics_context))
                    
                if heuristics_span:
                    heuristics_span.update(
                        output={
                            "heuristics_length": len(heuristics_context),
                            "heuristics_preview": heuristics_context[:200] if heuristics_context else ""
                        }
                    )
            except Exception as e:
                logger.warning("Heuristics layer failed, continuing without: %s", str(e))
                if heuristics_span:
                    heuristics_span.update(output={"error": str(e)})
        
        # Step 3: Prepare payload for agent
        with _child_span(obs, "viz_prepare_payload", span_type="event") as prepare_span:
            # Get agent for system prompt
            agent = _create_viz_agent()
            # Safely get system prompt - Strands Agent may not expose this attribute
            system_prompt = ""
            try:
                if hasattr(agent, 'system_prompt'):
                    system_prompt = getattr(agent, 'system_prompt', "")
                elif hasattr(agent, '_system_prompt'):
                    system_prompt = getattr(agent, '_system_prompt', "")
                elif hasattr(agent, 'model') and hasattr(agent.model, 'system_prompt'):
                    system_prompt = getattr(agent.model, 'system_prompt', "")
            except Exception as e:
                logger.debug(f"Could not extract system prompt from agent: {str(e)}, using empty string")
                system_prompt = ""
            
            # Build enhanced message for Claude with complete results
            row_count_note = f" ({original_result_count} total, showing first {len(truncated_results)})" if original_result_count > len(truncated_results) else ""
            enhanced_message = f"""Analyze the following SQL query results and generate a complete visualization.

SQL Query:
{sql_query}

Query Results ({len(truncated_results)} rows{row_count_note}):
{result_json}"""
            
            if heuristics_context:
                enhanced_message += f"\n\nData Analysis Context:\n{heuristics_context}"
            
            if prepare_span:
                prepare_span.update(
                    input={
                        "result_count": len(truncated_results),
                        "has_heuristics": bool(heuristics_context)
                    },
                    output={
                        "message_length": len(enhanced_message),
                        "message_preview": enhanced_message[:300]
                    }
                )
        
        # Request JSON response
        enhanced_message += """

Generate a structured visualization response with:
- chart_type: The most appropriate chart type (bar, line, pie, etc.)
- chart_data: Recharts compatible data structure (array of objects with named properties)
- kpis: Key performance indicators extracted from the data
- insights: Data-driven insights
- recommendations: Actionable recommendations

Return the response as valid JSON matching the VisualizationOutput schema.
Your response MUST be a single JSON object with this exact structure:
{
  "query": "<the original SQL query from above>",
  "result": [<the original query results array from above>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}

Return ONLY valid JSON - no explanations or text outside the JSON."""
        
        # Log the full prompt being sent to Claude (Level 2 logging)
        # Truncate very long messages to avoid log overflow
        truncated_message = enhanced_message
        if len(enhanced_message) > 100000:  # Log message length threshold
            truncated_message = enhanced_message[:10000] + "... [truncated]"
            logger.debug(f"Enhanced message truncated for logging (original length: {len(enhanced_message)})")
        
        try:
            log_entry = {
                "event_type": "viz_agent_invocation",
                "timestamp": time.time(),
                "sql_query": sql_query,
                "result_count": original_result_count,
                "enhanced_message": truncated_message,
                "enhanced_message_length": len(enhanced_message),
                "metadata": parsed_metadata,
                "model_id": CLAUDE_MODEL_ID
            }
            logger.info(f"VIZ_AGENT_REQUEST: {json.dumps(log_entry, default=str, ensure_ascii=False)}")
        except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
            logger.warning(f"Failed to log request (non-fatal): {str(log_error)}")
            # Log at least basic info even if full logging fails
            logger.info(f"VIZ_AGENT_REQUEST (simplified): event=viz_agent_invocation, sql_query_length={len(sql_query)}, result_count={original_result_count}")
        except Exception as log_error:
            logger.warning(f"Failed to log request (non-fatal): {str(log_error)}")
        
        # Step 4: Execute agent
        with _child_span(
            obs, 
            "viz_agent_executing", 
            span_type="chain",
            input={
                "sql_query": sql_query,
                "results": parsed_results[:10] if parsed_results and len(parsed_results) > 10 else parsed_results,  # Include sample of results
                "result_count": len(parsed_results) if parsed_results else 0,
                "metadata": parsed_metadata
            }
        ) as executing_span:
            
            # Step 4a: Invoke agent
            with _child_span(executing_span, "invoke_agent", span_type="event") as invoke_span:
                try:
                    if invoke_span:
                        invoke_span.update(
                            input={
                                "message_length": len(enhanced_message),
                                "model": CLAUDE_MODEL_ID
                            }
                        )
                    
                    logger.info("Invoking Claude agent (message length=%d)", len(enhanced_message))
                    text_content, raw_response = _invoke_viz_agent(
                        enhanced_message, system_prompt
                    )
                    
                    # Validate response
                    if not text_content:
                        logger.error("Empty text content from Claude invocation - no response received")
                        logger.error(f"Response details: type={type(raw_response)}, has_content={hasattr(raw_response, 'content') if raw_response else False}")
                        # Raise an error to be caught by outer handler
                        raise ValueError("Empty response from Claude agent - no text content extracted")
                    
                    if invoke_span:
                        invoke_span.update(
                            output={
                                "text_content_length": len(text_content),
                                "response_type": type(raw_response).__name__
                            }
                        )
                        
                except Exception as invoke_error:
                    logger.error(f"Error invoking Claude: {str(invoke_error)}", exc_info=True)
                    if invoke_span:
                        invoke_span.update(output={"error": str(invoke_error)})
                    # Re-raise to be caught by outer exception handler
                    raise
            
            # Log the full response from Claude (Level 2 logging)
            # Handle large responses safely
            try:
                raw_response_for_log = raw_response
                if isinstance(raw_response, dict):
                    # Log complete response - no truncation
                    raw_response_str = json.dumps(raw_response, default=str)
                    if MAX_LOG_RESPONSE_LENGTH and len(raw_response_str) > MAX_LOG_RESPONSE_LENGTH:
                        raw_response_for_log = {"error": "Response too large for logging", "size": len(raw_response_str)}
                    else:
                        raw_response_for_log = raw_response
                else:
                    raw_response_str = str(raw_response)
                    if MAX_LOG_RESPONSE_LENGTH and len(raw_response_str) > MAX_LOG_RESPONSE_LENGTH:
                        raw_response_for_log = f"[Response too large for logging: {len(raw_response_str)} chars]"
                    else:
                        raw_response_for_log = raw_response_str
                
                response_log_entry = {
                    "event_type": "viz_agent_response",
                    "timestamp": time.time(),
                    "raw_response": raw_response_for_log,
                    "text_length": len(text_content) if text_content else 0
                }
                logger.info(f"VIZ_AGENT_RESPONSE: {json.dumps(response_log_entry, default=str, ensure_ascii=False)}")
            except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
                logger.warning(f"Failed to log response (non-fatal): {str(log_error)}")
                # Log at least basic info even if full logging fails
                logger.info(f"VIZ_AGENT_RESPONSE (simplified): event=viz_agent_response, text_length={len(text_content) if text_content else 0}")
            except Exception as log_error:
                logger.warning(f"Failed to log response (non-fatal): {str(log_error)}")
            
            # Step 5: Parse response (within executing span)
            with _child_span(executing_span, "viz_parse_response", span_type="event") as parse_span:
                if parse_span:
                    parse_span.update(
                        input={"text_content_length": len(text_content)}
                    )
                
                # Parse and format the response
                result = _parse_agent_response(
                    text_content,
                    sql_query,
                    parsed_results,
                    parsed_metadata
                )
                
                if parse_span:
                    parse_span.update(
                        output={
                            "parsed_response_length": len(result),
                            "has_visualization": "visualization" in result
                        }
                    )
                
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
        
        logger.info("Visualization generation complete")
        return result
        
    except ValueError as e:
        logger.error("Validation error in visualization agent tool: %s", str(e))
        
        # Error will be recorded by supervisor's span
        
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": f"Validation error: {str(e)}"
            }
        }
        return json.dumps(error_response, default=str, indent=2)
    except Exception as e:
        error_message = str(e)
        logger.exception("Error in visualization agent tool: %s", error_message)
        
        # Error will be recorded by supervisor's span
        
        # Check for specific error types - MaxTokensReachedException
        is_max_tokens_error = False
        if MaxTokensReachedException and isinstance(e, MaxTokensReachedException):
            is_max_tokens_error = True
        elif "max_tokens" in error_message.lower():
            is_max_tokens_error = True
        elif "MaxTokensReached" in str(type(e).__name__):
            is_max_tokens_error = True
        elif "unrecoverable state" in error_message.lower() and "max_tokens" in error_message.lower():
            is_max_tokens_error = True
        
        if is_max_tokens_error:
            error_message = f"Dataset too large for visualization generation. Consider reducing the number of rows or columns. Original error: {error_message}"
            logger.warning(f"Max tokens error detected. Dataset size: {original_result_count} rows, truncated to: {len(truncated_results)} rows")
        
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": f"Visualization generation failed: {error_message}"
            }
        }
        return json.dumps(error_response, default=str, indent=2)

