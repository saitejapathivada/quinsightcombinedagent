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

# Configuration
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


def _create_error_response(sql_query: str, results: List[Dict], error: str, **kwargs) -> str:
    """Create standardized error response."""
    error_response = {
        "query": sql_query if sql_query else "",
        "result": results if results else [],
        "visualization": {
            "status": "error",
            "error": error,
            **kwargs
        }
    }
    return json.dumps(error_response, default=str, indent=2)


def _try_parse_json(content: str) -> Optional[Dict]:
    """Try to parse JSON with multiple strategies."""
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
                        return json.loads(_sanitize_json_control_chars(unquoted))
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
    """Format parsed JSON into standardized response format."""
    if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
        logger.info("Agent returned combined format")
        return json.dumps(parsed, default=str, indent=2)
    
    if isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
        logger.info("Agent returned visualization only, combining with query and result")
        return json.dumps({
            "query": sql_query,
            "result": results,
            "visualization": parsed
        }, default=str, indent=2)
    
    if isinstance(parsed, dict):
        has_viz_structure = any(k in parsed for k in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
        is_data_row = len(parsed) <= 5 and not has_viz_structure
        
        if has_viz_structure:
            return json.dumps({
                "query": sql_query,
                "result": results,
                "visualization": parsed
            }, default=str, indent=2)
        elif is_data_row:
            logger.warning(f"Parsed JSON appears to be a data row. Keys: {list(parsed.keys())}")
            return _create_error_response(
                sql_query, results,
                f"Agent returned a data row instead of visualization object. Keys: {list(parsed.keys())}",
                raw_response_preview=json.dumps(parsed, default=str)[:500]
            )
        else:
            logger.warning(f"Unexpected format, returning anyway. Keys: {list(parsed.keys())}")
            return json.dumps(parsed, default=str, indent=2)
    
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
                try:
                    parsed = json.loads(candidate_clean)
                except json.JSONDecodeError as e:
                    if "control character" in str(e).lower():
                        parsed = json.loads(_sanitize_json_control_chars(candidate_clean))
                    else:
                        if not parse_error_details:
                            parse_error_details = str(e)
                        continue
                
                if isinstance(parsed, dict):
                    has_viz_structure = any(k in parsed for k in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    is_data_row = len(parsed) <= 5 and not has_viz_structure
                    
                    if has_viz_structure or not is_data_row:
                        logger.info(f"Extracted JSON using {strategy}")
                        return _format_parsed_response(parsed, sql_query, results)
            except json.JSONDecodeError as e:
                if not parse_error_details:
                    parse_error_details = str(e)
                continue
        
        # Final attempt with full content
        if content.strip().startswith('{') and content.strip().endswith('}'):
            try:
                sanitized = _sanitize_json_control_chars(content.strip())
                final_attempt = json.loads(sanitized)
                if isinstance(final_attempt, dict):
                    logger.info("Successfully parsed JSON on final attempt")
                    # Handle case where final_attempt has 'visualization' key but not 'query'/'result'
                    if 'visualization' in final_attempt and 'query' not in final_attempt:
                        combined = {
                            "query": sql_query,
                            "result": results,
                            "visualization": final_attempt.get('visualization', final_attempt)
                        }
                        return json.dumps(combined, default=str, indent=2)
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


def _invoke_viz_agent(enhanced_message: str, system_prompt: str) -> Tuple[str, Any]:
    """Invoke Claude using Strands Agent for visualization generation."""
    try:
        agent = _create_viz_agent()
        response = agent(enhanced_message)
        content = _extract_content_from_response(response)
        text_content = _extract_json_from_content(content)
        return text_content or "", response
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
def visualization_agent_tool(sql_query: str, results: Any, metadata: Optional[Dict[str, Any]] = None) -> str:
    """Generate data visualizations from SQL query results."""
    # Parse inputs
    parsed_results = results
    if isinstance(results, str):
        try:
            parsed_results = json.loads(results)
            logger.info("Parsed results from JSON string (length=%d)", len(results))
        except json.JSONDecodeError as e:
            raise ValueError(f"results must be a valid JSON string or list: {str(e)}")
    
    parsed_metadata = metadata
    if metadata is not None and isinstance(metadata, str):
        try:
            parsed_metadata = json.loads(metadata)
        except json.JSONDecodeError:
            parsed_metadata = metadata
    
    try:
        logger.info("Visualization agent tool invoked: query_length=%d, rows=%d", 
                   len(sql_query) if sql_query else 0, len(parsed_results) if parsed_results else 0)
        
        if not sql_query:
            raise ValueError("Missing required parameter: sql_query")
        if not parsed_results:
            raise ValueError("Missing required parameter: results")
        if not isinstance(parsed_results, list):
            raise ValueError("results must be a list of dictionaries")
        
        original_result_count = len(parsed_results)
        result_json = json.dumps(parsed_results, default=str)
        logger.info(f"Passing full dataset: {original_result_count} rows, JSON size: {len(result_json)} chars")
        
        # Apply heuristics (if enabled)
        heuristics_context = ""
        if ENABLE_HEURISTICS:
            try:
                if parsed_results:
                    heuristics_context = analyze_data(parsed_results, sql_query)
                    logger.info("Heuristics applied: added %d characters", len(heuristics_context))
            except Exception as e:
                logger.warning("Heuristics layer failed: %s", str(e))
        else:
            logger.info("Heuristics layer disabled via ENABLE_VIZ_HEURISTICS configuration")
        
        # Build message
        row_count_note = ""
        enhanced_message = _build_enhanced_message(sql_query, result_json, original_result_count, row_count_note, heuristics_context)
        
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
        
        # Invoke agent
        try:
            logger.info("Invoking Claude agent (message length=%d)", len(enhanced_message))
            text_content, raw_response = _invoke_viz_agent(enhanced_message, "")
            
            if not text_content:
                raise ValueError("Empty response from Claude agent")
        except Exception as e:
            logger.error(f"Error invoking Claude: {str(e)}", exc_info=True)
            raise
        
        # Log response
        try:
            if isinstance(raw_response, dict):
                response_str = json.dumps(raw_response, default=str)
                raw_response_for_log = raw_response if len(response_str) <= MAX_LOG_RESPONSE_LENGTH else {"error": "Response too large", "size": len(response_str)}
            else:
                response_str = str(raw_response)
                raw_response_for_log = response_str if len(response_str) <= MAX_LOG_RESPONSE_LENGTH else f"[Response too large: {len(response_str)} chars]"
            
            logger.info(f"VIZ_AGENT_RESPONSE: {json.dumps({'event_type': 'viz_agent_response', 'timestamp': time.time(), 'raw_response': raw_response_for_log, 'text_length': len(text_content)}, default=str, ensure_ascii=False)}")
        except Exception:
            logger.info(f"VIZ_AGENT_RESPONSE (simplified): text_length={len(text_content) if text_content else 0}")
        
        # Parse response
        result = _parse_agent_response(text_content, sql_query, parsed_results, parsed_metadata)
        logger.info("Visualization generation complete")
        return result
        
    except ValueError as e:
        logger.error("Validation error: %s", str(e))
        return _create_error_response(sql_query if sql_query else "", results if results else [], f"Validation error: {str(e)}")
    except Exception as e:
        error_message = str(e)
        is_max_tokens = (MaxTokensReachedException and isinstance(e, MaxTokensReachedException)) or \
                       "max_tokens" in error_message.lower() or \
                       "MaxTokensReached" in str(type(e).__name__)
        
        if is_max_tokens:
            error_message = f"Dataset too large for visualization generation. Consider reducing rows/columns. Original: {error_message}"
            logger.warning(f"Max tokens error. Dataset size: {len(parsed_results) if parsed_results else 0} rows")
        
        logger.exception("Error in visualization agent tool: %s", error_message)
        return _create_error_response(sql_query if sql_query else "", results if results else [], f"Visualization generation failed: {error_message}")
