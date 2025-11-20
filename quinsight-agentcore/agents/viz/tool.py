"""
Visualization Agent Tool

Implements the Visualization Agent as a callable tool function for the Supervisor Agent.
Uses the Strands Agents SDK "Agents as Tools" pattern to provide visualization
generation capabilities.

The tool analyzes SQL query results and generates Recharts-compatible visualizations
with KPIs, insights, and recommendations using Claude 3.5 Sonnet v2.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from strands import Agent, tool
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

# Singleton agent instance for performance optimization
_viz_agent_singleton = None


def _create_viz_agent() -> Agent:
    """
    Create and initialize Strands Agent for visualization generation.
    
    Implements singleton pattern for performance. Agent is configured with
    Claude 3.5 Sonnet v2 and loads system prompt from file.
    
    Returns:
        Initialized Strands Agent instance (singleton)
        
    Raises:
        Exception: If agent initialization fails
    """
    global _viz_agent_singleton
    
    if _viz_agent_singleton is None:
        logger.info("Initializing Visualization Agent (singleton)")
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
            
            _viz_agent_singleton = Agent(
                # Using Claude 3 Sonnet (February 2024) - original stable model, standard Bedrock (no Marketplace needed)
                # Note: This is the original Claude 3 Sonnet, guaranteed to work without Marketplace subscription
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                name="quinsight_viz_agent",
                description="Visualization Agent - Generates charts and insights from query results",
                system_prompt=system_prompt
            )
            
            logger.info("Visualization Agent initialized successfully (singleton)")
            
        except Exception as e:
            logger.error("Failed to initialize Visualization Agent: %s", str(e))
            raise
    
    return _viz_agent_singleton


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
            
        except json.JSONDecodeError:
            # Content is not JSON, try to extract JSON from text
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    
                    # Check if combined format
                    if isinstance(parsed, dict) and 'query' in parsed and 'result' in parsed and 'visualization' in parsed:
                        logger.info("Extracted combined format from text")
                        return json.dumps(parsed, default=str, indent=2)
                    
                    # Check if visualization only
                    elif isinstance(parsed, dict) and ('status' in parsed or 'visualization' in parsed):
                        logger.info("Extracted visualization from text, combining with query and result")
                        combined_response = {
                            "query": sql_query,
                            "result": results,
                            "visualization": parsed
                        }
                        return json.dumps(combined_response, default=str, indent=2)
                    
                    return json.dumps(parsed, default=str, indent=2)
                except json.JSONDecodeError:
                    pass
            
            # If we can't parse JSON, return error response
            logger.warning("Could not parse JSON from response, returning error format")
            error_response = {
                "query": sql_query,
                "result": results,
                "visualization": {
                    "status": "error",
                    "error": "Failed to parse agent response as JSON",
                    "raw_response": content[:500] if len(content) > 500 else content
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
    KPIs, insights, and recommendations using Claude 3.5 Sonnet v2.
    
    Args:
        sql_query: The SQL query that generated the results
        results: List of dictionaries representing query results
        metadata: Optional metadata dictionary
        
    Returns:
        JSON string with format:
        {
            "query": "<original SQL query>",
            "result": [<query results array>],
            "visualization": {
                "status": "complete",
                "kpis": [...],
                "data": {...},
                "visualization": {...},
                "insights": {...},
                "metadata": {...}
            }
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
        
        # Build enhanced message for Claude
        result_json = json.dumps(results, default=str)
        enhanced_message = f"""Analyze the following SQL query results and generate a complete visualization.

SQL Query:
{sql_query}

Query Results ({len(results)} rows):
{result_json}"""
        
        if heuristics_context:
            enhanced_message += f"\n\nData Analysis Context:\n{heuristics_context}"
        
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
        
        # Get or create the visualization agent
        agent = _create_viz_agent()
        
        # Invoke the agent
        logger.info("Invoking Claude with enhanced message (length=%d)", len(enhanced_message))
        response = agent(enhanced_message)
        
        # Log response type for debugging
        logger.info(f"Agent response type: {type(response)}, has message: {hasattr(response, 'message') if response else False}")
        
        # Parse and format the response
        result = _parse_agent_response(response, sql_query, results, metadata)
        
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
            }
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
            }
        }
        return json.dumps(error_response, default=str, indent=2)

