"""
Visualization Agent Tool

Implements the Visualization Agent as a callable tool function for the Supervisor Agent.
Uses the Strands Agents SDK "Agents as Tools" pattern to provide visualization
generation capabilities.

The tool analyzes SQL query results and generates Recharts-compatible visualizations
with KPIs, insights, and recommendations using Claude 3 Sonnet (current) or Claude 3.5 Sonnet (future).

Supports two thinking capture methods:
1. Prompt-based thinking (current - Claude 3 Sonnet)
2. API-based extended thinking (future - Claude 3.5 Sonnet)
"""

import json
import logging
import re
import os
import time
import boto3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from strands import Agent, tool
    from strands.models import BedrockModel
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

try:
    from agents.viz.heuristics import analyze_data
except ImportError:
    from .heuristics import analyze_data

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration: Feature flags and model settings
USE_EXTENDED_THINKING_API = os.getenv('USE_EXTENDED_THINKING_API', 'false').lower() == 'true'
CLAUDE_MODEL_ID = os.getenv('CLAUDE_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')
BEDROCK_REGION = os.getenv('BEDROCK_REGION', 'us-west-2')

# Singleton agent instance for performance optimization
_viz_agent_singleton = None


def _create_viz_agent() -> Agent:
    """
    Create and initialize Strands Agent for visualization generation.
    
    Implements singleton pattern for performance. Agent is configured with
    Claude 3 Sonnet (current) or Claude 3.5 Sonnet (future) and loads system prompt from file.
    
    Returns:
        Initialized Strands Agent instance (singleton)
        
    Raises:
        Exception: If agent initialization fails
    """
    global _viz_agent_singleton
    
    if _viz_agent_singleton is None:
        logger.info("Initializing Visualization Agent (singleton)")
        logger.info(f"Model: {CLAUDE_MODEL_ID}, Extended Thinking API: {USE_EXTENDED_THINKING_API}")
        try:
            # Try multiple paths: Docker container path, then relative paths for local development
            prompt_paths = [
                Path('/app/prompts/viz/system.md'),  # Docker container path
            ]
            
            # Add path relative to this file location
            try:
                tool_file = Path(__file__).resolve()
                relative_path = tool_file.parent.parent.parent / 'prompts' / 'viz' / 'system.md'
                prompt_paths.append(relative_path)
                logger.debug("Trying relative path from tool.py: %s", relative_path)
            except Exception as e:
                logger.debug("Could not resolve path from __file__: %s", str(e))
            
            # Add paths relative to current working directory
            prompt_paths.extend([
                Path('prompts/viz/system.md'),
                Path('./prompts/viz/system.md')
            ])
            
            # Try to load system prompt from file
            system_prompt = None
            loaded = False
            for prompt_path in prompt_paths:
                try:
                    if prompt_path.exists() and prompt_path.is_file():
                        with open(prompt_path, 'r', encoding='utf-8') as f:
                            system_prompt = f.read()
                        logger.info("Loaded system prompt from file: %s", prompt_path)
                        loaded = True
                        break
                except Exception as e:
                    logger.debug("Failed to load prompt from %s: %s", prompt_path, str(e))
                    continue
            
            # If not loaded, use default prompt
            if not loaded or not system_prompt:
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
            
            # Load fewshots examples
            fewshots_prompt = None
            fewshots_paths = []
            
            # Try multiple paths for fewshots.md
            try:
                tool_file = Path(__file__).resolve()
                relative_fewshots_path = tool_file.parent.parent.parent / 'prompts' / 'viz' / 'fewshots.md'
                fewshots_paths.append(relative_fewshots_path)
            except Exception as e:
                logger.debug("Could not resolve fewshots path from __file__: %s", str(e))
            
            # Add Docker and relative paths
            fewshots_paths.extend([
                Path('/app/prompts/viz/fewshots.md'),  # Docker container path
                Path('prompts/viz/fewshots.md'),
                Path('./prompts/viz/fewshots.md')
            ])
            
            # Try to load fewshots from file
            for fewshots_path in fewshots_paths:
                try:
                    if fewshots_path.exists() and fewshots_path.is_file():
                        with open(fewshots_path, 'r', encoding='utf-8') as f:
                            fewshots_prompt = f.read()
                        logger.info("Loaded fewshots from file: %s", fewshots_path)
                        break
                except Exception as e:
                    logger.debug("Failed to load fewshots from %s: %s", fewshots_path, str(e))
                    continue
            
            # Append fewshots to system prompt if loaded
            if fewshots_prompt:
                system_prompt = system_prompt + "\n\n" + fewshots_prompt
                logger.info("Fewshots examples appended to system prompt")
            else:
                logger.warning("Fewshots file not found in any location - continuing without examples")
            
            # Create agent - use BedrockModel if extended thinking is enabled and model supports it
            if USE_EXTENDED_THINKING_API and 'claude-3-5-sonnet' in CLAUDE_MODEL_ID:
                logger.info("Using BedrockModel for extended thinking API support")
                bedrock_model = BedrockModel(model_id=CLAUDE_MODEL_ID)
                _viz_agent_singleton = Agent(
                    model=bedrock_model,
                    name="quinsight_viz_agent",
                    description="Visualization Agent - Generates charts and insights from query results",
                    system_prompt=system_prompt
                )
            else:
                logger.info("Using standard Agent initialization (prompt-based thinking)")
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


def _load_thinking_instructions() -> Optional[str]:
    """
    Load thinking instructions from separate file.
    
    This file can be easily deleted later without modifying the main system prompt.
    
    Returns:
        Thinking instructions string, or None if file not found
    """
    thinking_paths = []
    
    # Try multiple paths for thinking_instructions.md
    try:
        tool_file = Path(__file__).resolve()
        relative_thinking_path = tool_file.parent.parent.parent / 'prompts' / 'viz' / 'thinking_instructions.md'
        thinking_paths.append(relative_thinking_path)
    except Exception as e:
        logger.debug("Could not resolve thinking instructions path from __file__: %s", str(e))
    
    # Add Docker and relative paths
    thinking_paths.extend([
        Path('/app/prompts/viz/thinking_instructions.md'),  # Docker container path
        Path('prompts/viz/thinking_instructions.md'),
        Path('./prompts/viz/thinking_instructions.md')
    ])
    
    # Try to load thinking instructions from file
    for thinking_path in thinking_paths:
        try:
            if thinking_path.exists() and thinking_path.is_file():
                with open(thinking_path, 'r', encoding='utf-8') as f:
                    thinking_instructions = f.read()
                logger.info("Loaded thinking instructions from file: %s", thinking_path)
                return thinking_instructions
        except Exception as e:
            logger.debug("Failed to load thinking instructions from %s: %s", thinking_path, str(e))
            continue
    
    # File not found - this is OK, thinking instructions are optional
    logger.debug("Thinking instructions file not found - continuing without thinking instructions")
    return None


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


def _extract_thinking_and_json(content: str) -> Tuple[Optional[str], str]:
    """
    Extract thinking and JSON sections from Claude's response (prompt-based).
    
    Used when Claude includes thinking in [THINKING]...[/THINKING] tags.
    
    Args:
        content: Raw response content from Claude
        
    Returns:
        Tuple of (thinking_content, json_content)
        thinking_content will be None if no [THINKING] tags found
    """
    thinking_content = None
    json_content = ""
    
    # Extract [THINKING]...[/THINKING] section (case-insensitive)
    thinking_match = re.search(
        r'\[THINKING\](.*?)\[/THINKING\]', 
        content, 
        re.DOTALL | re.IGNORECASE
    )
    if thinking_match:
        thinking_content = thinking_match.group(1).strip()
    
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
    
    return thinking_content, json_content


def _invoke_with_extended_thinking_api(
    enhanced_message: str,
    system_prompt: str
) -> Tuple[Optional[str], str, Dict[str, Any]]:
    """
    Invoke Claude 3.5 Sonnet via Bedrock with extended thinking enabled (API-based).
    
    This function uses boto3 directly to enable the thinking parameter.
    Used when USE_EXTENDED_THINKING_API=true and model is Claude 3.5 Sonnet.
    
    Args:
        enhanced_message: User message to send to Claude
        system_prompt: System prompt for Claude
        
    Returns:
        Tuple of (thinking_content, text_content, raw_response_dict)
    """
    try:
        logger.info("Invoking Claude with extended thinking API")
        
        # Get Bedrock client
        try:
            bedrock = boto3.client('bedrock-runtime', region_name=BEDROCK_REGION)
        except Exception as boto_error:
            logger.error(f"Failed to create Bedrock client: {str(boto_error)}")
            raise ValueError(f"Bedrock client initialization failed: {str(boto_error)}")
        
        # Prepare request with thinking enabled
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 8192,  # Increased from 4096 to handle larger responses
            "thinking": {
                "type": "enabled",
                "budget_tokens": 2000  # Reduced from 10000 to avoid token limits - keep thinking concise
            },
            "system": system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": enhanced_message
                }
            ]
        }
        
        # Invoke model
        response = bedrock.invoke_model(
            modelId=CLAUDE_MODEL_ID,
            body=json.dumps(request_body)
        )
        
        # Parse response
        try:
            response_body = json.loads(response['body'].read())
        except (json.JSONDecodeError, KeyError) as parse_error:
            logger.error(f"Failed to parse Bedrock response: {str(parse_error)}")
            raise ValueError(f"Invalid response from Bedrock: {str(parse_error)}")
        
        # Extract thinking and text blocks
        thinking_blocks = []
        text_blocks = []
        
        content_blocks = response_body.get('content', [])
        if not isinstance(content_blocks, list):
            logger.warning(f"Unexpected content format in response: {type(content_blocks)}")
            content_blocks = []
        
        for content_block in content_blocks:
            if not isinstance(content_block, dict):
                logger.debug(f"Skipping non-dict content block: {type(content_block)}")
                continue
                
            block_type = content_block.get('type')
            if block_type == 'thinking':
                thinking_text = content_block.get('thinking', '')
                if thinking_text:
                    thinking_blocks.append(thinking_text)
            elif block_type == 'text':
                text = content_block.get('text', '')
                if text:
                    text_blocks.append(text)
        
        # Combine thinking blocks
        thinking_content = "\n\n".join(thinking_blocks) if thinking_blocks else None
        
        # Combine text blocks (this is the actual JSON response)
        text_content = "".join(text_blocks) if text_blocks else ""
        
        if not text_content:
            logger.warning("No text content found in extended thinking API response")
            text_content = ""
        
        return thinking_content, text_content, response_body
        
    except Exception as e:
        logger.error(f"Error invoking Claude with extended thinking API: {str(e)}")
        raise


def _invoke_with_prompt_thinking(
    enhanced_message: str,
    system_prompt: str
) -> Tuple[Optional[str], str, Any]:
    """
    Invoke Claude using Strands Agent with prompt-based thinking (current implementation).
    
    Used when USE_EXTENDED_THINKING_API=false or model doesn't support extended thinking.
    
    Args:
        enhanced_message: User message to send to Claude
        system_prompt: System prompt for Claude (not used directly, but agent has it)
        
    Returns:
        Tuple of (thinking_content, text_content, raw_response)
    """
    try:
        agent = _create_viz_agent()
        response = agent(enhanced_message)
        
        # Extract content and thinking
        content = _extract_content_from_response(response)
        thinking_content, text_content = _extract_thinking_and_json(content)
        
        # Ensure text_content is not None
        if not text_content:
            logger.warning("No text content extracted from agent response")
            text_content = ""
        
        return thinking_content, text_content, response
    except Exception as e:
        logger.error(f"Error in _invoke_with_prompt_thinking: {str(e)}")
        # Return empty content but still raise to be caught by caller
        raise


def _parse_agent_response_with_thinking(
    text_content: str,
    thinking_content: Optional[str],
    sql_query: str,
    results: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Parse and format agent response into standardized JSON format.
    
    Handles various response formats and ensures output matches the expected
    visualization schema. Now includes thinking content from Claude.
    
    Args:
        text_content: Text content from Claude (should contain JSON)
        thinking_content: Thinking/reasoning content from Claude (from prompt or API)
        sql_query: Original SQL query
        results: Original query results
        metadata: Optional request metadata
        
    Returns:
        JSON string with format: {query, result, visualization, agent_thinking}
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
                },
                "agent_thinking": thinking_content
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
                    # Process JSON character by character to properly escape control chars in string values
                    sanitized = ""
                    in_string = False
                    escape_next = False
                    i = 0
                    while i < len(content):
                        char = content[i]
                        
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
                            while j >= 0 and content[j] == '\\':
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
                                    # Sanitize the inner JSON string using the same logic
                                    sanitized_inner = ""
                                    in_string = False
                                    escape_next = False
                                    i = 0
                                    while i < len(unquoted):
                                        char = unquoted[i]
                                        
                                        if escape_next:
                                            sanitized_inner += char
                                            escape_next = False
                                            i += 1
                                            continue
                                        
                                        if char == '\\':
                                            sanitized_inner += char
                                            escape_next = True
                                            i += 1
                                            continue
                                        
                                        if char == '"':
                                            backslash_count = 0
                                            j = i - 1
                                            while j >= 0 and unquoted[j] == '\\':
                                                backslash_count += 1
                                                j -= 1
                                            if backslash_count % 2 == 0:
                                                in_string = not in_string
                                            sanitized_inner += char
                                            i += 1
                                            continue
                                        
                                        if in_string:
                                            if ord(char) < 32:
                                                if char == '\n':
                                                    sanitized_inner += '\\n'
                                                elif char == '\r':
                                                    sanitized_inner += '\\r'
                                                elif char == '\t':
                                                    sanitized_inner += '\\t'
                                                else:
                                                    sanitized_inner += f'\\u{ord(char):04x}'
                                            else:
                                                sanitized_inner += char
                                        else:
                                            sanitized_inner += char
                                        
                                        i += 1
                                    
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
                    parsed['agent_thinking'] = thinking_content
                    return json.dumps(parsed, default=str, indent=2)
                
                # Check if agent returned just visualization (needs to be combined)
                elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
                    logger.info("Agent returned visualization only, combining with query and result")
                    combined_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": parsed,
                        "agent_thinking": thinking_content
                    }
                    return json.dumps(combined_response, default=str, indent=2)
                
                # Check if parsed dict looks like a visualization object (not just a data row)
                # A valid visualization should have at least one of: status, kpis, visualization, chart_type
                if isinstance(parsed, dict):
                    has_visualization_structure = any(key in parsed for key in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    # Also check if it's NOT just a data row (data rows typically have column names as keys)
                    is_data_row = len(parsed) <= 5 and not has_visualization_structure
                    
                    if has_visualization_structure:
                        # It's a valid visualization object
                        parsed['agent_thinking'] = thinking_content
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
                            },
                            "agent_thinking": thinking_content
                        }
                        return json.dumps(error_response, default=str, indent=2)
                    else:
                        # Unknown format, but might be valid - add thinking and return
                        logger.warning(f"Unexpected visualization format, but returning anyway. Keys: {list(parsed.keys())}")
                        parsed['agent_thinking'] = thinking_content
                        return json.dumps(parsed, default=str, indent=2)
                
                # If parsed is not a dict or doesn't match any pattern, wrap it in error response
                if not isinstance(parsed, dict):
                    logger.warning(f"Parsed JSON is not a dict (type: {type(parsed)}), wrapping in error response")
                    error_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": {
                            "status": "error",
                            "error": f"Agent returned unexpected format: {type(parsed).__name__}",
                            "raw_response_preview": str(parsed)[:500]
                        },
                        "agent_thinking": thinking_content
                    }
                    return json.dumps(error_response, default=str, indent=2)
                
                # If it's a dict but doesn't match expected patterns, add thinking and return
                parsed['agent_thinking'] = thinking_content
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
                        # Use the same sanitization logic
                        sanitized_candidate = ""
                        in_string = False
                        escape_next = False
                        i = 0
                        while i < len(candidate_clean):
                            char = candidate_clean[i]
                            
                            if escape_next:
                                sanitized_candidate += char
                                escape_next = False
                                i += 1
                                continue
                            
                            if char == '\\':
                                sanitized_candidate += char
                                escape_next = True
                                i += 1
                                continue
                            
                            if char == '"':
                                backslash_count = 0
                                j = i - 1
                                while j >= 0 and candidate_clean[j] == '\\':
                                    backslash_count += 1
                                    j -= 1
                                if backslash_count % 2 == 0:
                                    in_string = not in_string
                                sanitized_candidate += char
                                i += 1
                                continue
                            
                            if in_string:
                                if ord(char) < 32:
                                    if char == '\n':
                                        sanitized_candidate += '\\n'
                                    elif char == '\r':
                                        sanitized_candidate += '\\r'
                                    elif char == '\t':
                                        sanitized_candidate += '\\t'
                                    else:
                                        sanitized_candidate += f'\\u{ord(char):04x}'
                                else:
                                    sanitized_candidate += char
                            else:
                                sanitized_candidate += char
                            
                            i += 1
                        
                        # Try parsing sanitized version
                        parsed = json.loads(sanitized_candidate)
                        logger.debug(f"Successfully parsed {strategy} candidate after sanitizing control characters")
                    else:
                        # Not a control character error, re-raise
                        raise candidate_error
                if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
                    logger.info(f"Extracted combined format from text using {strategy}")
                    parsed['agent_thinking'] = thinking_content
                    return json.dumps(parsed, default=str, indent=2)
                elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
                    logger.info(f"Extracted visualization from text using {strategy}, combining with query and result")
                    combined_response = {
                        "query": sql_query,
                        "result": results,
                        "visualization": parsed,
                        "agent_thinking": thinking_content
                    }
                    return json.dumps(combined_response, default=str, indent=2)
                if isinstance(parsed, dict):
                    has_visualization_structure = any(key in parsed for key in ['status', 'kpis', 'visualization', 'chart_type', 'insights', 'metadata'])
                    is_data_row = len(parsed) <= 5 and not has_visualization_structure
                    if has_visualization_structure:
                        logger.info(f"Extracted visualization dict from text using {strategy}, combining with query and result")
                        combined_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": parsed,
                            "agent_thinking": thinking_content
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
                            "visualization": parsed,
                            "agent_thinking": thinking_content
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
                # Use the same character-by-character sanitization as before
                sanitized_content = ""
                in_string = False
                escape_next = False
                content_stripped = content.strip()
                i = 0
                while i < len(content_stripped):
                    char = content_stripped[i]
                    
                    if escape_next:
                        sanitized_content += char
                        escape_next = False
                        i += 1
                        continue
                    
                    if char == '\\':
                        sanitized_content += char
                        escape_next = True
                        i += 1
                        continue
                    
                    if char == '"':
                        # Count consecutive backslashes before this quote
                        backslash_count = 0
                        j = i - 1
                        while j >= 0 and content_stripped[j] == '\\':
                            backslash_count += 1
                            j -= 1
                        if backslash_count % 2 == 0:
                            in_string = not in_string
                        sanitized_content += char
                        i += 1
                        continue
                    
                    if in_string:
                        if ord(char) < 32:  # Control character
                            if char == '\n':
                                sanitized_content += '\\n'
                            elif char == '\r':
                                sanitized_content += '\\r'
                            elif char == '\t':
                                sanitized_content += '\\t'
                            else:
                                sanitized_content += f'\\u{ord(char):04x}'
                        else:
                            sanitized_content += char
                    else:
                        sanitized_content += char
                    
                    i += 1
                
                # Try parsing the sanitized version
                final_attempt = json.loads(sanitized_content)
                if isinstance(final_attempt, dict):
                    logger.info("Successfully parsed JSON on final attempt after sanitizing control characters")
                    # Process it as if it was parsed successfully
                    if 'query' in final_attempt and 'result' in final_attempt and 'visualization' in final_attempt:
                        final_attempt['agent_thinking'] = thinking_content
                        return json.dumps(final_attempt, default=str, indent=2)
                    elif 'visualization' in final_attempt:
                        combined = {
                            "query": sql_query,
                            "result": results,
                            "visualization": final_attempt.get('visualization', final_attempt),
                            "agent_thinking": thinking_content
                        }
                        return json.dumps(combined, default=str, indent=2)
            except json.JSONDecodeError as final_error:
                logger.debug(f"Final parse attempt also failed: {str(final_error)}")
        
        raw_response_preview = content[:2000] if content and len(content) > 2000 else (content if content else "Empty content")
        if content and len(content) > 2000:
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
            },
            "agent_thinking": thinking_content
        }
        return json.dumps(error_response, default=str, indent=2)
        
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        # Use thinking_content from outer scope if available, else None
        error_thinking = thinking_content if 'thinking_content' in locals() else None
        error_response = {
            "query": sql_query,
            "result": results,
            "visualization": {
                "status": "error",
                "error": f"Failed to process visualization: {str(e)}"
            },
            "agent_thinking": error_thinking
        }
        return json.dumps(error_response, default=str, indent=2)


def _parse_agent_response(
    response: Any,
    sql_query: str,
    results: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Parse and format agent response into standardized JSON format.
    
    Handles various response formats and ensures output matches the expected
    visualization schema. Combines query, results, and visualization.
    
    NOTE: This function is kept for backward compatibility. The new function
    _parse_agent_response_with_thinking includes thinking content.
    
    Args:
        response: Response from Strands Agent
        sql_query: Original SQL query
        results: Original query results
        metadata: Optional request metadata
        
    Returns:
        JSON string with format: {query, result, visualization}
    """
    try:
        # Extract text content from AgentResult - handle multiple response formats
        content = None
        
        # Try different response attribute patterns
        if isinstance(response, str):
            content = response
        elif isinstance(response, dict):
            # Response is already a dict, use it directly
            content = json.dumps(response, default=str)
        elif hasattr(response, 'content'):
            content = response.content
        elif hasattr(response, 'text'):
            content = response.text
        elif hasattr(response, 'message'):
            # Handle both dict and object message formats
            message = response.message
            if isinstance(message, dict):
                # Dict format: message['content'][0]['text']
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
                # Object format: message.content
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
            # Try output or result attributes
            content = getattr(response, 'output', None) or getattr(response, 'result', None)
            if content and not isinstance(content, str):
                content = json.dumps(content, default=str)
        
        # If still no content, try to convert response to string
        if not content:
            try:
                content = str(response)
                # If it's a string representation of an object, try to extract JSON
                if content.startswith('<') and content.endswith('>'):
                    # Object representation, try to get attributes
                    if hasattr(response, '__dict__'):
                        content = json.dumps(response.__dict__, default=str)
            except Exception:
                pass
        
        if not content:
            logger.error(f"Could not extract content from response. Response type: {type(response)}, attributes: {dir(response)}")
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
            
            # Check if agent already returned combined format (has query, result, visualization)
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
            
            # Return parsed JSON as-is
            logger.info("Returning parsed JSON response")
            return json.dumps(parsed, default=str, indent=2)
            
        except json.JSONDecodeError as e:
            # Content is not JSON, try to extract JSON from text with multiple strategies
            logger.debug(f"Initial JSON parse failed: {str(e)}, trying to extract JSON from text")
            
            # Try multiple extraction strategies
            json_candidates = []
            
            # Strategy 1: Look for JSON in code blocks
            code_block_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if code_block_match:
                json_candidates.append(("code_block", code_block_match.group(1)))
            
            # Strategy 2: Find balanced braces (largest JSON object)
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
            
            if best_match:
                json_candidates.append(("balanced_braces", best_match))
            
            # Strategy 3: Fallback to simple regex
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_candidates.append(("regex_match", json_match.group(0)))
            
            # Try each candidate
            for strategy, candidate_json in json_candidates:
                try:
                    parsed = json.loads(candidate_json)
                    
                    # Check if combined format
                    if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
                        logger.info(f"Extracted combined format from text using {strategy}")
                        return json.dumps(parsed, default=str, indent=2)
                    
                    # Check if visualization only
                    elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed or 'chart_type' in parsed):
                        logger.info(f"Extracted visualization from text using {strategy}, combining with query and result")
                        combined_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": parsed
                        }
                        return json.dumps(combined_response, default=str, indent=2)
                    
                    # If it's a dict, validate it's a visualization object before using it
                    if isinstance(parsed, dict):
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
                            # Continue to next candidate
                            continue
                        else:
                            # Unknown format, but might be valid - try it
                            logger.info(f"Extracted dict from text using {strategy} (unknown format), using as visualization")
                            combined_response = {
                                "query": sql_query,
                                "result": results,
                                "visualization": parsed
                            }
                            return json.dumps(combined_response, default=str, indent=2)
                except json.JSONDecodeError:
                    continue
            
            # If we can't parse JSON, return error response with more context
            logger.warning(f"Could not parse JSON from response after trying {len(json_candidates)} strategies")
            # Show more of the response for debugging (up to 2000 chars)
            raw_response_preview = content[:2000] if len(content) > 2000 else content
            if len(content) > 2000:
                raw_response_preview += f"\n... (truncated, total length: {len(content)} chars)"
            
            error_response = {
                "query": sql_query,
                "result": results,
                "visualization": {
                    "status": "error",
                    "error": "Failed to parse agent response as JSON",
                    "raw_response": raw_response_preview,
                    "content_length": len(content) if content else 0
                }
            }
            return json.dumps(error_response, default=str, indent=2)
            
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        # Return error response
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
    results: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate data visualizations from SQL query results.
    
    Analyzes query results and generates Recharts-compatible visualizations with
    KPIs, insights, and recommendations using Claude 3 Sonnet (current) or Claude 3.5 Sonnet (future).
    
    Supports two thinking capture methods:
    1. Prompt-based thinking (current - Claude 3 Sonnet)
    2. API-based extended thinking (future - Claude 3.5 Sonnet)
    
    Args:
        sql_query: The SQL query that generated the results
        results: List of dictionaries representing query results
        metadata: Optional metadata dictionary
        
    Returns:
        JSON string with format:
        {
            "query": "<original SQL query>",
            "result": [<query results array>],
            "visualization": {...},
            "agent_thinking": "<thinking/reasoning content>"
        }
        
    Raises:
        ValueError: If required parameters are missing
    """
    try:
        logger.info("Visualization agent tool invoked: query_length=%d, rows=%d", 
                   len(sql_query) if sql_query else 0, 
                   len(results) if results else 0)
        
        # Validate inputs
        if not sql_query:
            raise ValueError("Missing required parameter: sql_query")
        if not results:
            raise ValueError("Missing required parameter: results")
        if not isinstance(results, list):
            raise ValueError("results must be a list of dictionaries")
        
        # Apply heuristics layer for pre-computed analysis
        heuristics_context = ""
        try:
            if results and isinstance(results, list):
                heuristics_context = analyze_data(results, sql_query)
                logger.info("Heuristics applied successfully: added %d characters", len(heuristics_context))
        except Exception as e:
            logger.warning("Heuristics layer failed, continuing without: %s", str(e))
        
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
        
        # Build enhanced message for Claude
        result_json = json.dumps(results, default=str)
        enhanced_message = f"""Analyze the following SQL query results and generate a complete visualization.

SQL Query:
{sql_query}

Query Results ({len(results)} rows):
{result_json}"""
        
        if heuristics_context:
            enhanced_message += f"\n\nData Analysis Context:\n{heuristics_context}"
        
        # Add thinking instructions if using prompt-based thinking
        if not USE_EXTENDED_THINKING_API or 'claude-3-5-sonnet' not in CLAUDE_MODEL_ID:
            # Load thinking instructions from separate file
            thinking_instructions = _load_thinking_instructions()
            if thinking_instructions:
                enhanced_message += f"\n\n{thinking_instructions}"
                logger.info("Thinking instructions loaded from file and appended to message")
            else:
                # Fallback if file doesn't exist - use inline instructions
                logger.warning("Thinking instructions file not found, using fallback inline instructions")
                enhanced_message += """

**MANDATORY**: You MUST include a [THINKING]...[/THINKING] block before the [JSON] block. This is required and cannot be omitted.

IMPORTANT: Document your reasoning briefly before generating JSON. Keep thinking concise (under 200 words).

Your response MUST follow this exact structure:

[THINKING]
Briefly note:
1. Data pattern type (temporal/categorical/numerical)
2. Chart choice and reason
3. Key metrics to highlight

Keep this section under 200 words and be concise.
[/THINKING]

[JSON]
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
[/JSON]

**CRITICAL REQUIREMENTS**:
- The [THINKING] section is MANDATORY and must always be included
- The [JSON] section must follow immediately after [THINKING]
- Keep thinking under 200 words
- Both sections must be present in every response"""
        else:
            # For extended thinking API, just request JSON (thinking comes from API)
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
        if len(enhanced_message) > 10000:
            truncated_message = enhanced_message[:10000] + "... [truncated]"
            logger.debug(f"Enhanced message truncated for logging (original length: {len(enhanced_message)})")
        
        try:
            log_entry = {
                "event_type": "viz_agent_invocation",
                "timestamp": time.time(),
                "sql_query": sql_query,
                "result_count": len(results),
                "enhanced_message": truncated_message,
                "enhanced_message_length": len(enhanced_message),
                "metadata": metadata,
                "use_extended_thinking_api": USE_EXTENDED_THINKING_API,
                "model_id": CLAUDE_MODEL_ID
            }
            logger.info(f"VIZ_AGENT_REQUEST: {json.dumps(log_entry, default=str, ensure_ascii=False)}")
        except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
            logger.warning(f"Failed to log request (non-fatal): {str(log_error)}")
            # Log at least basic info even if full logging fails
            logger.info(f"VIZ_AGENT_REQUEST (simplified): event=viz_agent_invocation, sql_query_length={len(sql_query)}, result_count={len(results)}")
        except Exception as log_error:
            logger.warning(f"Failed to log request (non-fatal): {str(log_error)}")
        
        # Invoke Claude with appropriate method
        try:
            if USE_EXTENDED_THINKING_API and 'claude-3-5-sonnet' in CLAUDE_MODEL_ID:
                logger.info("Invoking Claude with extended thinking API (message length=%d)", len(enhanced_message))
                thinking_content, text_content, raw_response = _invoke_with_extended_thinking_api(
                    enhanced_message, system_prompt
                )
            else:
                logger.info("Invoking Claude with prompt-based thinking (message length=%d)", len(enhanced_message))
                thinking_content, text_content, raw_response = _invoke_with_prompt_thinking(
                    enhanced_message, system_prompt
                )
            
            # Validate response
            if not text_content:
                logger.warning("Empty text content from Claude invocation, this may cause JSON parsing to fail")
                text_content = ""
                
        except Exception as invoke_error:
            logger.error(f"Error invoking Claude: {str(invoke_error)}", exc_info=True)
            # Re-raise to be caught by outer exception handler
            raise
        
        # Log the full response from Claude (Level 2 logging)
        # Handle large responses safely
        try:
            raw_response_for_log = raw_response
            if isinstance(raw_response, dict):
                # Truncate very large raw responses
                raw_response_str = json.dumps(raw_response, default=str)
                if len(raw_response_str) > 50000:
                    raw_response_for_log = {"error": "Response too large for logging", "size": len(raw_response_str)}
                else:
                    raw_response_for_log = raw_response
            else:
                raw_response_str = str(raw_response)
                if len(raw_response_str) > 50000:
                    raw_response_for_log = f"[Response too large for logging: {len(raw_response_str)} chars]"
                else:
                    raw_response_for_log = raw_response_str
            
            response_log_entry = {
                "event_type": "viz_agent_response",
                "timestamp": time.time(),
                "raw_response": raw_response_for_log,
                "has_thinking": thinking_content is not None,
                "text_length": len(text_content) if text_content else 0,
                "thinking_length": len(thinking_content) if thinking_content else 0
            }
            logger.info(f"VIZ_AGENT_RESPONSE: {json.dumps(response_log_entry, default=str, ensure_ascii=False)}")
        except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
            logger.warning(f"Failed to log response (non-fatal): {str(log_error)}")
            # Log at least basic info even if full logging fails
            logger.info(f"VIZ_AGENT_RESPONSE (simplified): event=viz_agent_response, has_thinking={thinking_content is not None}, text_length={len(text_content) if text_content else 0}")
        except Exception as log_error:
            logger.warning(f"Failed to log response (non-fatal): {str(log_error)}")
        
        # Log thinking content separately for easy analysis (Level 2 logging)
        if thinking_content:
            try:
                # Truncate very long thinking content to avoid log overflow
                thinking_for_log = thinking_content
                if len(thinking_content) > 20000:
                    thinking_for_log = thinking_content[:20000] + "... [truncated]"
                    logger.debug(f"Thinking content truncated for logging (original length: {len(thinking_content)})")
                
                thinking_log_entry = {
                    "event_type": "viz_agent_thinking",
                    "timestamp": time.time(),
                    "thinking": thinking_for_log,
                    "thinking_length": len(thinking_content),
                    "sql_query": sql_query,
                    "metadata": metadata
                }
                logger.info(f"VIZ_AGENT_THINKING: {json.dumps(thinking_log_entry, default=str, ensure_ascii=False)}")
            except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
                logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                # Log at least basic info even if full logging fails
                logger.info(f"VIZ_AGENT_THINKING (simplified): event=viz_agent_thinking, thinking_length={len(thinking_content)}")
            except Exception as log_error:
                logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
        
        # Parse and format the response
        result = _parse_agent_response_with_thinking(
            text_content,
            thinking_content,
            sql_query,
            results,
            metadata
        )
        
        logger.info("Visualization generation complete")
        return result
        
    except ValueError as e:
        logger.error("Validation error in visualization agent tool: %s", str(e))
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": f"Validation error: {str(e)}"
            },
            "agent_thinking": None
        }
        return json.dumps(error_response, default=str, indent=2)
    except Exception as e:
        logger.exception("Error in visualization agent tool: %s", str(e))
        error_response = {
            "query": sql_query if sql_query else "",
            "result": results if results else [],
            "visualization": {
                "status": "error",
                "error": f"Visualization generation failed: {str(e)}"
            },
            "agent_thinking": None
        }
        return json.dumps(error_response, default=str, indent=2)

