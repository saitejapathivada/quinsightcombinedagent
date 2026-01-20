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
import threading
import boto3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from contextlib import contextmanager

# Import shared metrics utility
try:
    from shared.metrics import extract_agent_metrics
except ImportError:
    # Fallback if shared module not available
    extract_agent_metrics = None

try:
    from strands import Agent, tool
    try:
        from strands.exceptions import MaxTokensReachedException
    except ImportError:
        MaxTokensReachedException = None
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

if 'MaxTokensReachedException' not in globals():
    MaxTokensReachedException = None

try:
    from agents.viz.heuristics import analyze_data
except ImportError:
    from .heuristics import analyze_data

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
                "component": "viz",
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
                    "component": "viz",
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
                "component": "viz",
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
                "component": "viz",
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
                        "component": "viz",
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
                        "component": "viz",
                        "span_name": name,
                        "error": str(err),
                        "event": "child_span_end_failed"
                    },
                    exc_info=True
                )

# Configuration: Model settings
# Load visualization model from config file (shared/model_config.py)
try:
    from shared.model_config import get_visualization_model, get_viz_heuristics_enabled
    CLAUDE_MODEL_ID = get_visualization_model()
    ENABLE_HEURISTICS = get_viz_heuristics_enabled()
    logger.info(
        "Loaded visualization model from config",
        extra={
            "component": "viz",
            "model_id": CLAUDE_MODEL_ID,
            "event": "model_config_loaded"
        }
    )
    logger.info(
        "Heuristics layer enabled",
        extra={
            "component": "viz",
            "heuristics_enabled": ENABLE_HEURISTICS,
            "event": "heuristics_config_loaded"
        }
    )
except Exception as e:
    logger.warning(
        "Failed to load model config, using fallback",
        extra={
            "component": "viz",
            "error": str(e),
            "event": "model_config_fallback"
        }
    )
    CLAUDE_MODEL_ID = os.getenv('CLAUDE_MODEL_ID', 'mistral.mistral-large-2407-v1:0')
    ENABLE_HEURISTICS = os.getenv('ENABLE_VIZ_HEURISTICS', 'true').lower() in ('true', '1', 'yes', 'on')
BEDROCK_REGION = os.getenv('BEDROCK_REGION', 'us-west-2')
PROMPT_VERSION = os.getenv('PROMPT_VERSION', 'v1')

# Constants
MAX_LOG_RESPONSE_LENGTH = float('inf')
MAX_ERROR_PREVIEW_LENGTH = float('inf')
MAX_RESULT_ROWS_FOR_AGENT = float('inf')
MAX_JSON_SIZE_FOR_AGENT = float('inf')

_viz_agent_singleton = None


def _load_file_from_paths(filename: str, base_paths: List[Path]) -> Optional[str]:
    """Load a file by trying multiple paths."""
    for base_path in base_paths:
        try:
            file_path = base_path / filename if isinstance(base_path, Path) else Path(base_path) / filename
            if file_path.exists() and file_path.is_file():
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                logger.info(
                    "Loaded file",
                    extra={
                        "component": "viz",
                        "filename": filename,
                        "file_path": str(file_path),
                        "event": "file_loaded"
                    }
                )
                return content
        except Exception as e:
            logger.debug(
                "Failed to load file",
                extra={
                    "component": "viz",
                    "filename": filename,
                    "file_path": str(file_path),
                    "error": str(e),
                    "event": "file_load_failed"
                }
            )
            continue
    return None


def _get_prompt_filenames() -> Tuple[str, str]:
    """Get prompt filenames based on PROMPT_VERSION."""
    if PROMPT_VERSION == 'v4':
        return 'system_v4.md', 'fewshots_v4.md'
    elif PROMPT_VERSION == 'v3':
        return 'system_v3.md', 'fewshots.md'
    elif PROMPT_VERSION == 'v2':
        return 'system_v2.md', 'fewshots.md'
    else:
        return 'system.md', 'fewshots.md'


def _create_viz_agent() -> Agent:
    """Create and initialize Strands Agent for visualization generation."""
    global _viz_agent_singleton
    
    if _viz_agent_singleton is None:
        logger.info("Initializing Visualization Agent (singleton)")
        logger.info(
            "Model configuration",
            extra={
                "component": "viz",
                "model_id": CLAUDE_MODEL_ID,
                "event": "model_config"
            }
        )
        try:
            prompt_paths = [Path('/app/prompts/viz')]
            try:
                tool_file = Path(__file__).resolve()
                relative_path = tool_file.parent.parent.parent / 'prompts' / 'viz'
                prompt_paths.append(relative_path)
            except Exception:
                pass
            prompt_paths.extend([Path('prompts/viz'), Path('./prompts/viz')])
            
            prompt_filename, fewshots_filename = _get_prompt_filenames()
            system_prompt = _load_file_from_paths(prompt_filename, prompt_paths)
            
            if not system_prompt:
                logger.warning("System prompt file not found, using default prompt")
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
            
            fewshots_prompt = _load_file_from_paths(fewshots_filename, prompt_paths)
            if fewshots_prompt:
                system_prompt = system_prompt + "\n\n" + fewshots_prompt
                logger.info("Fewshots examples appended to system prompt")
            
            logger.info(
                "Using prompt version",
                extra={
                    "component": "viz",
                    "prompt_version": PROMPT_VERSION,
                    "system_filename": prompt_filename,
                    "fewshots_filename": fewshots_filename,
                    "event": "prompt_version_selected"
                }
            )
            
            _viz_agent_singleton = Agent(
                model=CLAUDE_MODEL_ID,
                name="quinsight_viz_agent",
                description="Visualization Agent - Generates charts and insights from query results",
                system_prompt=system_prompt
            )
            logger.info("Visualization Agent initialized successfully")
        except Exception as e:
            logger.error(
                "Failed to initialize Visualization Agent",
                extra={
                    "component": "viz",
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "event": "agent_initialization_failed"
                },
                exc_info=True
            )
            raise
    
    return _viz_agent_singleton


def _extract_content_from_response(response: Any) -> str:
    """Extract text content from Strands Agent response."""
    if isinstance(response, str):
        return response
    elif isinstance(response, dict):
        return json.dumps(response, default=str)
    elif hasattr(response, 'content'):
        return response.content
    elif hasattr(response, 'text'):
        return response.text
    elif hasattr(response, 'message'):
        message = response.message
        if isinstance(message, dict):
            if 'content' in message:
                return ''.join(block.get('text', '') if isinstance(block, dict) else (block.text if hasattr(block, 'text') else '') for block in message['content'])
            return message.get('text', '')
        elif hasattr(message, 'content'):
            return ''.join(block.get('text', '') if isinstance(block, dict) else (block.text if hasattr(block, 'text') else '') for block in message.content)
        elif hasattr(message, 'text'):
            return message.text
    elif hasattr(response, 'output') or hasattr(response, 'result'):
        content = getattr(response, 'output', None) or getattr(response, 'result', None)
        return json.dumps(content, default=str) if content and not isinstance(content, str) else (content or '')
    
    try:
        content = str(response)
        if content.startswith('<') and content.endswith('>') and hasattr(response, '__dict__'):
            return json.dumps(response.__dict__, default=str)
        return content
    except Exception:
        pass
    
    logger.error(
        "Could not extract content from response",
        extra={
            "component": "viz",
            "response_type": str(type(response)),
            "event": "content_extraction_failed"
        }
    )
    raise ValueError("No content found in response")


def _extract_json_from_content(content: str) -> str:
    """Extract JSON from Claude's response content."""
    json_match = re.search(r'\[JSON\](.*?)\[/JSON\]', content, re.DOTALL | re.IGNORECASE)
    if json_match:
        return json_match.group(1).strip()
    
    # Find largest valid JSON object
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
                try:
                    json.loads(candidate)
                    if len(candidate) > max_length:
                        max_length = len(candidate)
                        best_json = candidate
                except:
                    pass
                start_idx = -1
    
    if best_json:
        return best_json.strip()
    
    json_match = re.search(r'\{.*\}', content, re.DOTALL)
    return json_match.group(0).strip() if json_match else content


def _sanitize_json_control_chars(json_str: str) -> str:
    """Sanitize JSON string by escaping control characters inside string values."""
    sanitized = ""
    in_string = False
    escape_next = False
    i = 0
    
    while i < len(json_str):
        char = json_str[i]
        
        if escape_next:
            sanitized += char
            escape_next = False
            i += 1
            continue
        
        if char == '\\':
            sanitized += char
            escape_next = True
            i += 1
            continue
        
        if char == '"':
            backslash_count = sum(1 for j in range(i-1, -1, -1) if json_str[j] == '\\')
            if backslash_count % 2 == 0:
                in_string = not in_string
            sanitized += char
            i += 1
            continue
        
        if in_string and ord(char) < 32:
            if char == '\n':
                sanitized += '\\n'
            elif char == '\r':
                sanitized += '\\r'
            elif char == '\t':
                sanitized += '\\t'
            else:
                sanitized += f'\\u{ord(char):04x}'
        else:
            sanitized += char
        
        i += 1
    
    return sanitized


def _repair_json(json_str: str) -> str:
    """
    Attempt to repair common JSON syntax errors.
    
    Fixes:
    - Trailing quotes in string values (e.g., "value"" -> "value")
    - Missing commas between array/object elements (e.g., }{ -> },{)
    - Unescaped quotes in strings (basic cases)
    - Extra commas before closing brackets/braces
    
    Returns repaired JSON string, or original if repair fails.
    """
    if not json_str or not isinstance(json_str, str):
        return json_str
    
    repaired = json_str
    original = json_str
    
    try:
        # Strategy 1: Fix trailing quotes in string values
        # Pattern: "value"" -> "value" (but not "value": "value")
        # We need to be careful not to break valid JSON like: "key": "value"
        # Look for patterns like: "value"" followed by comma, bracket, or brace
        repaired = re.sub(r'("(?:[^"\\]|\\.)*?)"([,}\]])', r'\1"\2', repaired)
        
        # Strategy 2: Fix missing commas between objects/arrays
        # Pattern: }{ -> },{ and ][ -> ],[
        repaired = re.sub(r'}\s*{', '},{', repaired)
        repaired = re.sub(r']\s*\[', '],[', repaired)
        
        # Strategy 3: Fix missing commas before closing brackets/braces when there's content
        # Pattern: "value" } -> "value", } (but not if comma already exists)
        # This is tricky - we'll be conservative
        repaired = re.sub(r'(["\d\]}])\s*([}\]])', r'\1\2', repaired)
        
        # Strategy 4: Fix extra commas before closing brackets/braces
        # Pattern: ,} -> } and ,] -> ]
        repaired = re.sub(r',\s*([}\]])', r'\1', repaired)
        
        # Strategy 5: Fix unescaped quotes in string values (basic case)
        # This is complex - we'll try to escape quotes that aren't already escaped
        # Pattern: "text"text" -> "text\"text" (but be careful with already escaped quotes)
        # We'll use a more conservative approach - only fix obvious cases
        
        # Strategy 6: Remove control characters that might cause issues
        # Already handled by _sanitize_json_control_chars, but we can apply it here too
        repaired = _sanitize_json_control_chars(repaired)
        
        # Try to validate the repaired JSON
        try:
            json.loads(repaired)
            logger.info("Successfully repaired JSON syntax errors")
            return repaired
        except json.JSONDecodeError:
            # Repair didn't work, try one more aggressive pass
            # Fix common issue: missing quotes around keys
            # But this is risky, so we'll skip it
            
            # Try removing any trailing commas more aggressively
            repaired = re.sub(r',(\s*[}\]])', r'\1', repaired)
            
            # Try one more validation
            try:
                json.loads(repaired)
                logger.info("Successfully repaired JSON after second pass")
                return repaired
            except json.JSONDecodeError:
                # Repair failed, return original
                logger.debug("JSON repair failed, returning original")
                return original
                
    except Exception as e:
        logger.debug(
            "Error during JSON repair, returning original",
            extra={
                "component": "viz",
                "error": str(e),
                "event": "json_repair_error"
            }
        )
        return original


def _create_error_response(sql_query: str, results: List[Dict], error: str, **kwargs) -> str:
    """Create standardized error response - returns only visualization object."""
    error_response = {
        "visualization": {
            "status": "error",
            "error": error,
            **kwargs
        }
    }
    return json.dumps(error_response, default=str, indent=2)


def _try_parse_json(content: str) -> Optional[Dict]:
    """Try to parse JSON with multiple strategies including repair."""
    # Strategy 1: Direct parse
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        if "control character" in str(e).lower():
            try:
                return json.loads(_sanitize_json_control_chars(content))
            except:
                pass
    
    # Strategy 2: Double-encoded
    if content.startswith('"') and content.endswith('"'):
        try:
            unquoted = json.loads(content)
            if isinstance(unquoted, str):
                try:
                    return json.loads(unquoted)
                except json.JSONDecodeError as inner_error:
                    if "control character" in str(inner_error).lower():
                        sanitized = _sanitize_json_control_chars(unquoted)
                        try:
                            return json.loads(sanitized)
                        except json.JSONDecodeError:
                            # Try repair on double-encoded content
                            repaired = _repair_json(unquoted)
                            if repaired != unquoted:
                                try:
                                    return json.loads(repaired)
                                except:
                                    pass
        except:
            pass
    
    # Strategy 3: Try JSON repair before giving up
    try:
        repaired = _repair_json(content)
        if repaired != content:
            try:
                parsed = json.loads(repaired)
                logger.info("Successfully parsed JSON after repair")
                return parsed
            except json.JSONDecodeError:
                # Repair didn't help, continue to next strategy
                pass
    except Exception as e:
        logger.debug(
            "JSON repair attempt failed",
            extra={
                "component": "viz",
                "error": str(e),
                "event": "json_repair_attempt_failed"
            }
        )
    
    # Strategy 4: Try repair on sanitized content
    try:
        sanitized = _sanitize_json_control_chars(content)
        repaired = _repair_json(sanitized)
        if repaired != sanitized:
            try:
                return json.loads(repaired)
            except:
                pass
    except:
        pass
    
    return None


def _extract_json_candidates(content: str) -> List[Tuple[str, str]]:
    """Extract JSON candidates using multiple strategies."""
    candidates = []
    
    # Strategy 1: First complete JSON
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
                    if isinstance(json.loads(candidate), dict):
                        candidates.append(("first_complete_json", candidate))
                        break
                except:
                    pass
                start_idx = -1
    
    # Strategy 2: Code blocks
    code_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
    if code_match:
        candidates.append(("code_block", code_match.group(1)))
    
    # Strategy 3: Largest JSON object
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
    if best_match and best_match not in [c[1] for c in candidates]:
        candidates.append(("balanced_braces", best_match))
    
    # Strategy 4: Regex fallback
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
    if json_match:
        candidate = json_match.group(0)
        if candidate not in [c[1] for c in candidates]:
            candidates.append(("regex_match", candidate))
    
    return candidates


def _format_parsed_response(parsed: Dict, sql_query: str, results: List[Dict]) -> str:
    """Format parsed JSON into standardized response format - returns only visualization object."""
    if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
        logger.info("Agent returned combined format, extracting visualization only")
        # Extract only the visualization object
        viz_obj = parsed.get('visualization', {})
        return json.dumps({"visualization": viz_obj}, default=str, indent=2)
    
    if isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
        logger.info("Agent returned visualization structure, returning as visualization object")
        # The parsed dict is the visualization object itself
        return json.dumps({"visualization": parsed}, default=str, indent=2)
    
    if isinstance(parsed, dict):
        has_viz_structure = any(k in parsed for k in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
        is_data_row = len(parsed) <= 5 and not has_viz_structure
        
        if has_viz_structure:
            # The parsed dict is the visualization object
            return json.dumps({"visualization": parsed}, default=str, indent=2)
        elif is_data_row:
            logger.warning(
                "Parsed JSON appears to be a data row",
                extra={
                    "component": "viz",
                    "keys": list(parsed.keys()),
                    "event": "unexpected_data_row_format"
                }
            )
            return _create_error_response(
                sql_query, results,
                f"Agent returned a data row instead of visualization object. Keys: {list(parsed.keys())}",
                raw_response_preview=json.dumps(parsed, default=str)[:500]
            )
        else:
            logger.warning(
                "Unexpected format, treating as visualization",
                extra={
                    "component": "viz",
                    "keys": list(parsed.keys()),
                    "event": "unexpected_format_treated_as_viz"
                }
            )
            # Treat unexpected format as visualization object
            return json.dumps({"visualization": parsed}, default=str, indent=2)
    
    logger.warning(
        "Parsed JSON is not a dict",
        extra={
            "component": "viz",
            "parsed_type": type(parsed).__name__,
            "event": "parsed_json_not_dict"
        }
    )
    return _create_error_response(
        sql_query, results,
        f"Agent returned unexpected format: {type(parsed).__name__}",
        raw_response_preview=str(parsed)[:500]
    )


def _parse_agent_response(text_content: str, sql_query: str, results: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None) -> str:
    """Parse and format agent response into standardized JSON format."""
    parse_error_details = None
    try:
        if not text_content or not isinstance(text_content, str):
            text_content = ""
        
        content = re.sub(r'^```(?:json)?\s*', '', text_content.strip(), flags=re.MULTILINE)
        content = re.sub(r'\s*```\s*$', '', content, flags=re.MULTILINE).strip()
        
        if not content.startswith('{') and '{' in content:
            first_brace = content.find('{')
            if first_brace > 0:
                content = content[first_brace:]
        
        if not content:
            return _create_error_response(sql_query, results, "Empty response from Claude - no content received")
        
        # Try parsing
        try:
            parsed = _try_parse_json(content)
            if parsed:
                return _format_parsed_response(parsed, sql_query, results)
        except Exception as e:
            parse_error_details = str(e)
            logger.debug(
                "Initial parse attempt failed",
                extra={
                    "component": "viz",
                    "error": parse_error_details,
                    "event": "initial_parse_failed"
                }
            )
        
        # Try extraction strategies
        candidates = _extract_json_candidates(content)
        candidates.sort(key=lambda x: 0 if x[0] == 'first_complete_json' else 1)
        
        for strategy, candidate_json in candidates:
            try:
                candidate_clean = candidate_json.strip()
                parsed = None
                
                # Try direct parse
                try:
                    parsed = json.loads(candidate_clean)
                except json.JSONDecodeError as e:
                    if "control character" in str(e).lower():
                        # Try sanitizing control characters
                        try:
                            parsed = json.loads(_sanitize_json_control_chars(candidate_clean))
                        except json.JSONDecodeError:
                            # Try repair after sanitization
                            try:
                                sanitized = _sanitize_json_control_chars(candidate_clean)
                                repaired = _repair_json(sanitized)
                                if repaired != sanitized:
                                    parsed = json.loads(repaired)
                            except:
                                pass
                    else:
                        # Try JSON repair for other syntax errors
                        try:
                            repaired = _repair_json(candidate_clean)
                            if repaired != candidate_clean:
                                parsed = json.loads(repaired)
                                logger.info(
                                    "Repaired JSON using strategy",
                                    extra={
                                        "component": "viz",
                                        "strategy": strategy,
                                        "event": "json_repaired"
                                    }
                                )
                        except json.JSONDecodeError:
                            if not parse_error_details:
                                parse_error_details = str(e)
                            continue
                
                if parsed and isinstance(parsed, dict):
                    has_viz_structure = any(k in parsed for k in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    is_data_row = len(parsed) <= 5 and not has_viz_structure
                    
                    if has_viz_structure or not is_data_row:
                        logger.info(
                            "Extracted JSON using strategy",
                            extra={
                                "component": "viz",
                                "strategy": strategy,
                                "event": "json_extracted"
                            }
                        )
                        return _format_parsed_response(parsed, sql_query, results)
            except json.JSONDecodeError as e:
                if not parse_error_details:
                    parse_error_details = str(e)
                continue
            except Exception as e:
                logger.debug(
                    "Error processing candidate from strategy",
                    extra={
                        "component": "viz",
                        "strategy": strategy,
                        "error": str(e),
                        "event": "candidate_processing_failed"
                    }
                )
                continue
        
        # Final attempt with full content - try repair strategies
        if content.strip().startswith('{') and content.strip().endswith('}'):
            try:
                content_stripped = content.strip()
                # Try direct parse first
                try:
                    final_attempt = json.loads(content_stripped)
                except json.JSONDecodeError:
                    # Try sanitizing control characters
                    try:
                        sanitized = _sanitize_json_control_chars(content_stripped)
                        final_attempt = json.loads(sanitized)
                    except json.JSONDecodeError:
                        # Try repair
                        try:
                            repaired = _repair_json(content_stripped)
                            if repaired != content_stripped:
                                final_attempt = json.loads(repaired)
                                logger.info("Successfully parsed JSON on final attempt after repair")
                            else:
                                # Try repair on sanitized
                                sanitized = _sanitize_json_control_chars(content_stripped)
                                repaired = _repair_json(sanitized)
                                if repaired != sanitized:
                                    final_attempt = json.loads(repaired)
                                    logger.info("Successfully parsed JSON on final attempt after sanitization and repair")
                                else:
                                    raise json.JSONDecodeError("Repair failed", content_stripped, 0)
                        except json.JSONDecodeError as repair_error:
                            if not parse_error_details:
                                parse_error_details = str(repair_error)
                            raise
                
                if isinstance(final_attempt, dict):
                    logger.info("Successfully parsed JSON on final attempt")
                    return _format_parsed_response(final_attempt, sql_query, results)
            except json.JSONDecodeError as e:
                if not parse_error_details:
                    parse_error_details = str(e)
        
        # All strategies failed
        logger.warning(
            "Could not parse JSON from response after trying multiple strategies",
            extra={
                "component": "viz",
                "strategies_tried": len(candidates),
                "content_preview": content[:1000] if content else 'Empty',
                "event": "json_parse_failed"
            }
        )
        preview = content[:MAX_ERROR_PREVIEW_LENGTH] if len(content) > MAX_ERROR_PREVIEW_LENGTH else content
        if len(content) > MAX_ERROR_PREVIEW_LENGTH:
            preview += f"\n... (truncated, total length: {len(content)} chars)"
        
        return _create_error_response(
            sql_query, results,
            "Failed to parse agent response as JSON",
            raw_response=preview,
            content_length=len(content),
            parse_error=parse_error_details if parse_error_details else "Unknown parsing error"
        )
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        return _create_error_response(sql_query, results, f"Failed to process visualization: {str(e)}")


def _invoke_viz_agent(enhanced_message: str, system_prompt: str) -> Tuple[str, Any, Dict[str, Any]]:
    """
    Invoke Claude using Strands Agent for visualization generation.
    
    Returns:
        Tuple of (text_content, raw_response, metrics_dict)
        - text_content: Extracted JSON text content
        - raw_response: Raw AgentResult object
        - metrics_dict: Extracted metrics from AgentResult
    """
    try:
        agent = _create_viz_agent()
        response = agent(enhanced_message)
        content = _extract_content_from_response(response)
        text_content = _extract_json_from_content(content)
        
        # Extract metrics from AgentResult
        metrics_dict = {}
        if extract_agent_metrics:
            metrics_dict = extract_agent_metrics(response)
        else:
            logger.warning("Shared metrics utility not available for Viz Agent")
        
        return text_content or "", response, metrics_dict
    except Exception as e:
        logger.error(
            "Error in _invoke_viz_agent",
            extra={
                "component": "viz",
                "error": str(e),
                "error_type": type(e).__name__,
                "event": "viz_agent_invoke_failed"
            },
            exc_info=True
        )
        raise


def _build_enhanced_message(sql_query: str, result_json: str, row_count: int, row_count_note: str, heuristics_context: str) -> str:
    """Build enhanced message for Claude based on prompt version."""
    if PROMPT_VERSION == 'v4':
        message = f"""SQL Query:
{sql_query}

Query Results ({row_count} rows{row_count_note}):
{result_json}"""
        if heuristics_context:
            message += f"\n\nData Analysis Context:\n{heuristics_context}"
        message += "\n\nGenerate the visualization JSON following the structure and guidelines in your system prompt."
    else:
        message = f"""Analyze the following SQL query results and generate a complete visualization.

SQL Query:
{sql_query}

Query Results ({row_count} rows{row_count_note}):
{result_json}"""
        if heuristics_context:
            message += f"\n\nData Analysis Context:\n{heuristics_context}"
        message += """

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
    return message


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
        parent_span: Parent Langfuse span for distributed tracing (optional)
        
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
                logger.info(
                    "Parsed results from JSON string",
                    extra={
                        "component": "viz",
                        "results_length": len(results),
                        "event": "results_parsed"
                    }
                )
            except json.JSONDecodeError as e:
                logger.error(
                    "Failed to parse results JSON string",
                    extra={
                        "component": "viz",
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "event": "results_parse_failed"
                    },
                    exc_info=True
                )
                raise ValueError(f"results must be a valid JSON string or list: {str(e)}")
        
        # Parse metadata if it's a JSON string
        parsed_metadata = metadata
        if metadata is not None and isinstance(metadata, str):
            try:
                parsed_metadata = json.loads(metadata)
                logger.info("Parsed metadata from JSON string")
            except json.JSONDecodeError as e:
                logger.warning(
                    "Failed to parse metadata JSON string, using as-is",
                    extra={
                        "component": "viz",
                        "error": str(e),
                        "event": "metadata_parse_failed"
                    }
                )
                parsed_metadata = metadata
        
        # Initialize variables for error handling
        original_result_count = len(parsed_results) if parsed_results else 0
        
        logger.info(
            "Visualization agent tool invoked",
            extra={
                "component": "viz",
                "query_length": len(sql_query) if sql_query else 0,
                "rows_count": len(parsed_results) if parsed_results else 0,
                "event": "viz_agent_invoked"
            }
        )
        
        # Validate inputs
        if not sql_query:
            raise ValueError("Missing required parameter: sql_query")
        if not parsed_results:
            raise ValueError("Missing required parameter: results")
        if not isinstance(parsed_results, list):
            raise ValueError("results must be a list of dictionaries (or a JSON string representing a list)")
        
        # Pass all data to agent - no truncation
        result_json = json.dumps(parsed_results, default=str)
        logger.info(
            "Passing full dataset to visualization agent",
            extra={
                "component": "viz",
                "rows_count": len(parsed_results),
                "json_size_chars": len(result_json),
                "event": "dataset_passed_to_agent"
            }
        )
        
        # Step 2: Apply heuristics layer for pre-computed analysis
        with _child_span(obs, "viz_heuristics_analysis", span_type="generation") as heuristics_span:
            heuristics_context = ""
            try:
                if heuristics_span:
                    heuristics_span.update(
                        input={
                            "result_count": len(parsed_results),
                            "sql_query": sql_query[:200]
                        }
                    )
                
                if ENABLE_HEURISTICS and parsed_results and isinstance(parsed_results, list):
                    heuristics_context = analyze_data(parsed_results, sql_query)
                    logger.info(
                        "Heuristics applied successfully",
                        extra={
                            "component": "viz",
                            "heuristics_length": len(heuristics_context),
                            "event": "heuristics_applied"
                        }
                    )
                else:
                    logger.info("Heuristics layer disabled via ENABLE_VIZ_HEURISTICS configuration")
                    
                if heuristics_span:
                    heuristics_span.update(
                        output={
                            "heuristics_length": len(heuristics_context),
                            "heuristics_preview": heuristics_context[:200] if heuristics_context else ""
                        }
                    )
            except Exception as e:
                logger.warning(
                    "Heuristics layer failed, continuing without",
                    extra={
                        "component": "viz",
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "event": "heuristics_failed"
                    }
                )
                # Industry standard: Update span with error status
                if heuristics_span:
                    _update_span_with_error(
                        heuristics_span,
                        error=e,
                        error_message=f"Heuristics layer failed: {str(e)}",
                        error_category="heuristics"
                    )
        
        # Step 3: Prepare payload for agent
        with _child_span(obs, "viz_prepare_payload", span_type="generation") as prepare_span:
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
                logger.debug(
                    "Could not extract system prompt from agent, using empty string",
                    extra={
                        "component": "viz",
                        "error": str(e),
                        "event": "system_prompt_extraction_failed"
                    }
                )
                system_prompt = ""
            
            # Build enhanced message using helper function
            row_count_note = ""
            enhanced_message = _build_enhanced_message(sql_query, result_json, original_result_count, row_count_note, heuristics_context)
            
            if prepare_span:
                prepare_span.update(
                    input={
                        "result_count": len(parsed_results),
                        "has_heuristics": bool(heuristics_context)
                    },
                    output={
                        "message_length": len(enhanced_message),
                        "message_preview": enhanced_message[:300]
                    }
                )
        
        # Log request
        try:
            truncated_msg = enhanced_message[:10000] + "... [truncated]" if len(enhanced_message) > 100000 else enhanced_message
            log_entry = {
                "event_type": "viz_agent_invocation",
                "timestamp": time.time(),
                "sql_query": sql_query,
                "result_count": original_result_count,
                "enhanced_message": truncated_msg,
                "enhanced_message_length": len(enhanced_message),
                "metadata": parsed_metadata,
                "model_id": CLAUDE_MODEL_ID,
                "prompt_version": PROMPT_VERSION
            }
            logger.info(
                "VIZ_AGENT_REQUEST",
                extra={
                    "component": "viz",
                    "event": "viz_agent_request",
                    **log_entry
                }
            )
        except Exception:
            logger.info(
                "VIZ_AGENT_REQUEST (simplified)",
                extra={
                    "component": "viz",
                    "event": "viz_agent_invocation",
                    "result_count": original_result_count
                }
            )
        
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
            with _child_span(executing_span, "Claude Generation - Visualization", span_type="generation") as claude_span:
                try:
                    if claude_span:
                        claude_span.update(
                            input=enhanced_message,  # Actual prompt text for token calculation
                            metadata={"model": CLAUDE_MODEL_ID}  # Model name for tokenizer
                        )
                    
                    logger.info(
                        "Invoking Claude agent",
                        extra={
                            "component": "viz",
                            "message_length": len(enhanced_message),
                            "event": "claude_agent_invoked"
                        }
                    )
                    claude_start = time.time()
                    text_content, raw_response, agent_metrics = _invoke_viz_agent(
                        enhanced_message, system_prompt
                    )
                    claude_duration = time.time() - claude_start
                    
                    # Log metrics for observability
                    if agent_metrics:
                        logger.info(
                            "[METRICS] Viz Agent - duration=%.3fs, cycles=%d, tokens=%d (in=%d, out=%d), latency=%.1fms",
                            agent_metrics.get('total_duration', claude_duration),
                            agent_metrics.get('cycle_count', 0),
                            agent_metrics.get('tokens', {}).get('total', 0),
                            agent_metrics.get('tokens', {}).get('input', 0),
                            agent_metrics.get('tokens', {}).get('output', 0),
                            agent_metrics.get('latency_ms', 0)
                        )
                    
                    # Validate response
                    if not text_content:
                        error_msg = "Empty response from Claude agent - no text content extracted"
                        logger.error(
                            "Empty text content from Claude invocation",
                            extra={
                                "component": "viz",
                                "response_type": str(type(raw_response)),
                                "has_content": hasattr(raw_response, 'content') if raw_response else False,
                                "event": "empty_response"
                            }
                        )
                        # Industry standard: Update span with error status
                        if claude_span:
                            _update_span_with_error(
                                claude_span,
                                error=ValueError(error_msg),
                                error_message=error_msg,
                                duration_seconds=claude_duration,
                                response_type=str(type(raw_response))
                            )
                        # Raise an error to be caught by outer handler
                        raise ValueError(error_msg)
                    
                    if claude_span:
                        # Calculate usage and cost for Langfuse tracking
                        # Reference: https://langfuse.com/docs/observability/features/token-and-cost-tracking
                        try:
                            from agents.queryexec.query_executor import _calculate_usage_and_cost
                            usage_cost = _calculate_usage_and_cost(agent_metrics, CLAUDE_MODEL_ID)
                            
                            # Update span with usage and cost details
                            update_kwargs = {
                                "output": text_content,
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
                                    "component": "viz",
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
                                output=text_content,
                                metadata=span_metadata
                            )
                        
                except Exception as invoke_error:
                    error_msg = f"Error invoking Claude: {str(invoke_error)}"
                    logger.error(
                        "Error invoking Claude",
                        extra={
                            "component": "viz",
                            "error": str(invoke_error),
                            "error_type": type(invoke_error).__name__,
                            "event": "claude_invocation_failed"
                        },
                        exc_info=True
                    )
                    # Industry standard: Update span with error status
                    if claude_span:
                        claude_duration = time.time() - claude_start if 'claude_start' in locals() else 0
                        _update_span_with_error(
                            claude_span,
                            error=invoke_error,
                            error_message=error_msg,
                            duration_seconds=claude_duration
                        )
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
                logger.info(
                    "VIZ_AGENT_RESPONSE",
                    extra={
                        "component": "viz",
                        "event": "viz_agent_response",
                        **response_log_entry
                    }
                )
            except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
                logger.warning(
                    "Failed to log response (non-fatal)",
                    extra={
                        "component": "viz",
                        "error": str(log_error),
                        "error_type": type(log_error).__name__,
                        "event": "response_log_failed"
                    }
                )
                # Log at least basic info even if full logging fails
                logger.info(
                    "VIZ_AGENT_RESPONSE (simplified)",
                    extra={
                        "component": "viz",
                        "event": "viz_agent_response",
                        "text_length": len(text_content) if text_content else 0
                    }
                )
            except Exception as log_error:
                logger.warning(
                    "Failed to log response (non-fatal)",
                    extra={
                        "component": "viz",
                        "error": str(log_error),
                        "error_type": type(log_error).__name__,
                        "event": "response_log_failed"
                    }
                )
            
            # Step 5: Parse response (within executing span)
            with _child_span(executing_span, "viz_parse_response", span_type="generation") as parse_span:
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
                
                # Add agent metrics to the response (will be extracted by supervisor)
                if agent_metrics:
                    try:
                        result_dict = json.loads(result)
                        result_dict["_agent_metrics"] = {
                            "agent_name": "viz",
                            "duration": agent_metrics.get('total_duration', 0),
                            "cycles": agent_metrics.get('cycle_count', 0),
                            "tokens": agent_metrics.get('tokens', {}),
                            "latency_ms": agent_metrics.get('latency_ms', 0)
                        }
                        result = json.dumps(result_dict, default=str, indent=2)
                    except json.JSONDecodeError:
                        # If result is not valid JSON, skip adding metrics
                        pass
                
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
        error_msg = f"Validation error: {str(e)}"
        logger.error(
            "Validation error in visualization agent tool",
            extra={
                "component": "viz",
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
        
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": error_msg
            }
        }
        # Industry standard: Flush with timeout before returning
        _flush_langfuse_with_timeout(timeout=2.0)
        return json.dumps(error_response, default=str, indent=2)
    except Exception as e:
        error_message = str(e)
        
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
            logger.warning(
                "Max tokens error detected",
                extra={
                    "component": "viz",
                    "dataset_size_rows": original_result_count if 'original_result_count' in locals() else 0,
                    "event": "max_tokens_error"
                }
            )
        
        error_msg = f"Visualization generation failed: {error_message}"
        logger.error(
            "Error in visualization agent tool",
            extra={
                "component": "viz",
                "error": error_message,
                "error_type": type(e).__name__,
                "is_max_tokens_error": is_max_tokens_error,
                "event": "visualization_generation_failed"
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
                    error_category="execution",
                    is_max_tokens_error=is_max_tokens_error
                )
            except Exception:
                pass  # Don't fail on span update error
        
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": error_msg
            }
        }
        # Industry standard: Flush with timeout before returning
        _flush_langfuse_with_timeout(timeout=2.0)
        return json.dumps(error_response, default=str, indent=2)
