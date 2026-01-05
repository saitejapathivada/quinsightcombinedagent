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

# Configure boto3 default session to use correct region for Bedrock
# This ensures Strands Agent's BedrockModel uses the correct region
# Get region from environment variables (set by CDK stack)
bedrock_region = os.getenv('BEDROCK_REGION', os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', 'us-west-2')))
if bedrock_region:
    # Set default region for boto3 session (used by Strands Agent's BedrockModel)
    boto3.setup_default_session(region_name=bedrock_region)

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

# Configure boto3 default session to use correct region for Bedrock
# This ensures Strands Agent's BedrockModel uses the correct region
# Get region from environment variables (set by CDK stack)
bedrock_region = os.getenv('BEDROCK_REGION', os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', 'us-west-2')))
if bedrock_region:
    # Set default region for boto3 session (used by Strands Agent's BedrockModel)
    boto3.setup_default_session(region_name=bedrock_region)
    logger.info(f"Configured boto3 default session with region: {bedrock_region}")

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
# Load visualization model from config file (shared/model_config.py)
try:
    from shared.model_config import get_visualization_model, get_viz_heuristics_enabled
    CLAUDE_MODEL_ID = get_visualization_model()
    ENABLE_HEURISTICS = get_viz_heuristics_enabled()
    logger.info(f"Loaded visualization model from config: {CLAUDE_MODEL_ID}")
    logger.info(f"Heuristics layer enabled: {ENABLE_HEURISTICS}")
except Exception as e:
    logger.warning(f"Failed to load model config: {e}, using fallback")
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
                logger.info(f"Loaded {filename} from file: {file_path}")
                return content
        except Exception as e:
            logger.debug(f"Failed to load {filename} from {file_path}: {str(e)}")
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
        logger.info(f"Model: {CLAUDE_MODEL_ID}")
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
            
            logger.info(f"Using prompt version: {PROMPT_VERSION} (system: {prompt_filename}, fewshots: {fewshots_filename})")
            
            _viz_agent_singleton = Agent(
                model=CLAUDE_MODEL_ID,
                name="quinsight_viz_agent",
                description="Visualization Agent - Generates charts and insights from query results",
                system_prompt=system_prompt
            )
            logger.info("Visualization Agent initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize Visualization Agent: %s", str(e))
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
    
    logger.error(f"Could not extract content from response. Type: {type(response)}")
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
        logger.debug(f"Error during JSON repair: {str(e)}, returning original")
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
        logger.debug(f"JSON repair attempt failed: {str(e)}")
    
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
            logger.warning(f"Parsed JSON appears to be a data row. Keys: {list(parsed.keys())}")
            return _create_error_response(
                sql_query, results,
                f"Agent returned a data row instead of visualization object. Keys: {list(parsed.keys())}",
                raw_response_preview=json.dumps(parsed, default=str)[:500]
            )
        else:
            logger.warning(f"Unexpected format, treating as visualization. Keys: {list(parsed.keys())}")
            # Treat unexpected format as visualization object
            return json.dumps({"visualization": parsed}, default=str, indent=2)
    
    logger.warning(f"Parsed JSON is not a dict (type: {type(parsed).__name__})")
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
            logger.debug(f"Initial parse attempt failed: {parse_error_details}")
        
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
                                logger.info(f"Repaired JSON using {strategy}")
                        except json.JSONDecodeError:
                            if not parse_error_details:
                                parse_error_details = str(e)
                            continue
                
                if parsed and isinstance(parsed, dict):
                    has_viz_structure = any(k in parsed for k in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    is_data_row = len(parsed) <= 5 and not has_viz_structure
                    
                    if has_viz_structure or not is_data_row:
                        logger.info(f"Extracted JSON using {strategy}")
                        return _format_parsed_response(parsed, sql_query, results)
            except json.JSONDecodeError as e:
                if not parse_error_details:
                    parse_error_details = str(e)
                continue
            except Exception as e:
                logger.debug(f"Error processing candidate from {strategy}: {str(e)}")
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
        logger.warning(f"Could not parse JSON from response after trying {len(candidates)} strategies")
        logger.warning(f"Content preview (first 1000 chars): {content[:1000] if content else 'Empty'}")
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
        logger.error(f"Error in _invoke_viz_agent: {str(e)}")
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
        
        # Pass all data to agent - no truncation
        result_json = json.dumps(parsed_results, default=str)
        logger.info(f"Passing full dataset to visualization agent: {len(parsed_results)} rows, JSON size: {len(result_json)} chars")
        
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
                    logger.info("Heuristics applied successfully: added %d characters", len(heuristics_context))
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
                logger.warning("Heuristics layer failed, continuing without: %s", str(e))
                if heuristics_span:
                    heuristics_span.update(output={"error": str(e)})
        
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
                logger.debug(f"Could not extract system prompt from agent: {str(e)}, using empty string")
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
            logger.info(f"VIZ_AGENT_REQUEST: {json.dumps(log_entry, default=str, ensure_ascii=False)}")
        except Exception:
            logger.info(f"VIZ_AGENT_REQUEST (simplified): event=viz_agent_invocation, result_count={original_result_count}")
        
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
                    
                    logger.info("Invoking Claude agent (message length=%d)", len(enhanced_message))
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
                        logger.error("Empty text content from Claude invocation - no response received")
                        logger.error(f"Response details: type={type(raw_response)}, has_content={hasattr(raw_response, 'content') if raw_response else False}")
                        # Raise an error to be caught by outer handler
                        raise ValueError("Empty response from Claude agent - no text content extracted")
                    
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
                            logger.warning(f"Failed to update Langfuse generation with usage/cost: {update_err}")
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
                    logger.error(f"Error invoking Claude: {str(invoke_error)}", exc_info=True)
                    if claude_span:
                        claude_duration = time.time() - claude_start if 'claude_start' in locals() else 0
                        claude_span.update(output={"error": str(invoke_error), "duration_seconds": claude_duration})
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
            logger.warning(f"Max tokens error detected. Dataset size: {original_result_count} rows")
        
        logger.exception("Error in visualization agent tool: %s", error_message)
        
        # Error will be recorded by supervisor's span
        
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": f"Visualization generation failed: {error_message}"
            }
        }
        return json.dumps(error_response, default=str, indent=2)
