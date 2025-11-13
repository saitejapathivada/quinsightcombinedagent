"""
Visualization Agent - Claude-Driven Visualization Generation

Generates data visualizations using Claude via Strands Agent framework.

Architecture:
    Runs in Docker container as Bedrock AgentCore runtime.
    Invoked by Lambda via Bedrock AgentCore API.

Process:
    1. Initialize agent with Claude 3 Sonnet and structured output model
    2. Claude analyzes data and patterns
    3. Generate complete JSON visualization with Pydantic validation
    4. Return structured output to Lambda
    
Performance Optimizations:
    - Direct Claude generation without intermediate tools
    - Streamlined prompt for faster processing
    - Singleton agent pattern for request reuse
    - Target latency: < 20 seconds
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

from pydantic import ValidationError
from strands import Agent

from .schema import VisualizationOutput

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def generate_visualization_with_agent(
    query: str,
    result: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate visualization using Strands Agent with Claude.
    
    Main implementation that uses Strands Agent framework to create intelligent,
    context-aware visualizations. Claude analyzes the data and generates all
    visualization details.
    
    Process:
        1. Initialize Strands Agent with Claude + structured output
        2. Claude directly analyzes patterns and data structure (no tools)
        3. Claude selects optimal chart type
        4. Claude generates Chart.js-formatted data
        5. Claude creates KPIs, insights, and recommendations
        6. Pydantic validates response via structured_output_model
    
    Args:
        query: SQL query that generated the results
        result: List of row dictionaries from query execution
        metadata: Optional metadata (question_id, source, etc.)
        
    Returns:
        Complete visualization specification:
            {
                "status": "complete",
                "kpis": [...],
                "data": {"columns": [...], "rows": [...]},
                "visualization": {...},
                "insights": {...},
                "metadata": {...}
            }
            
    Raises:
        RuntimeError: If Strands SDK not available
        Exception: If visualization generation fails
    """
    try:
        from strands import Agent
        
        logger.info("Generating visualization for %d rows", len(result))
        
        # Handle empty results
        if not result:
            return _empty_visualization_response()
        
        # Prepare data for agent
        result_json = json.dumps(result, default=str)
        columns = list(result[0].keys())
        
        # Load system prompt from external file
        prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'viz' / 'system.md'
        system_prompt = ""
        if prompt_path.exists():
            with open(prompt_path, 'r') as f:
                system_prompt = f.read()
        else:
            # Fallback inline prompt if file not found
            system_prompt = """You are a data visualization expert. Analyze SQL results and return Chart.js visualization.
Generate: chart type, Chart.js data, KPIs, findings, recommendations. Return ONLY JSON."""
        
        # Initialize agent with structured output for automatic validation
        agent = Agent(
            model="anthropic.claude-3-sonnet-20240229-v1:0",
            name="viz_agent",
            structured_output_model=VisualizationOutput,
            system_prompt=system_prompt
        )
        
        # Construct user message with data and metadata
        user_message = f"""Analyze this query result and create a complete visualization specification.

SQL Query:
{query[:500]}

Data ({len(result)} rows):
Columns: {', '.join(columns)}
Full Data:
{json.dumps(result, indent=2, default=str)}

Metadata: {json.dumps(metadata or {}, default=str)}

Generate a complete visualization with KPIs, Chart.js-formatted chart data, 
business insights with specific numbers, and actionable recommendations."""

        # Invoke agent asynchronously with structured output
        import asyncio
        import time
        
        start_time = time.time()
        logger.info("Invoking Strands Agent...")
        
        try:
            response = asyncio.run(agent.invoke_async(user_message))
            
            elapsed = time.time() - start_time
            logger.info(f"Agent completed in {elapsed:.2f} seconds")
            
            # Extract structured output from Strands response
            if hasattr(response, 'structured_output') and response.structured_output:
                logger.info("Structured output received and validated")
                viz_spec = response.structured_output.dict()
                logger.info(f"Generated visualization: status={viz_spec.get('status')}, type={viz_spec.get('visualization', {}).get('type')}")
            else:
                logger.warning("No structured output, attempting manual parsing")
                viz_spec = _parse_agent_response(response, result, query, metadata)
                
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            logger.info("Attempting fallback parsing")
            try:
                viz_spec = _parse_agent_response(response, result, query, metadata)
            except Exception as fallback_error:
                logger.exception("Fallback parsing failed")
                raise ValueError(f"Output validation failed: {e}") from e
                
        except Exception as e:
            logger.error(f"Agent invocation error: {e}")
            logger.info("Attempting fallback parsing")
            try:
                viz_spec = _parse_agent_response(response, result, query, metadata)
            except Exception as fallback_error:
                logger.exception("Fallback parsing failed")
                raise ValueError(f"Agent invocation failed: {e}") from e
        
        total_time = time.time() - start_time
        logger.info(f"Visualization generated in {total_time:.2f} seconds")
        return viz_spec
        
    except ImportError as e:
        logger.error("Strands SDK not available: %s", str(e))
        raise RuntimeError("Strands SDK is required. Ensure strands-agents is installed in container.") from e
    except Exception as e:
        logger.exception("Error in visualization generation")
        raise


def _parse_agent_response(
    response: Any,
    result: List[Dict[str, Any]],
    query: str,
    metadata: Optional[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Parse and validate Claude's response from Strands Agent.
    
    Handles different response formats and ensures output matches the expected
    visualization schema. Fills in any missing fields with defaults.
    
    Args:
        response: Response from Strands Agent (format varies)
        result: Original query results
        query: Original SQL query
        metadata: Request metadata
        
    Returns:
        Validated visualization specification dictionary
        
    Raises:
        ValueError: If response cannot be parsed
    """
    try:
        # Simple and clean: Extract text from AgentResult
        response_text = ""
        
        if hasattr(response, 'message') and hasattr(response.message, 'content'):
            # AgentResult.message.content is a list of ContentBlock objects
            content_list = response.message.content
            
            # Each ContentBlock has a 'text' attribute
            for block in content_list:
                if isinstance(block, dict):
                    response_text += block.get('text', '')
                elif hasattr(block, 'text'):
                    response_text += block.text
            
            logger.info(f"Extracted {len(response_text)} characters from Claude")
        
        elif isinstance(response, dict):
            # Already a dict
            viz_data = response
            return viz_data
        
        elif isinstance(response, str):
            response_text = response
        
        else:
            raise ValueError(f"Unexpected response type: {type(response)}")
        
        # Clean up the text
        response_text = response_text.strip()
        
        # Remove markdown code blocks if present
        import re
        response_text = re.sub(r'```json\s*', '', response_text)
        response_text = re.sub(r'```\s*$', '', response_text)
        response_text = response_text.strip()
        
        logger.info(f"Text to parse (first 200 chars): {response_text[:200]}")
        
        # Parse the JSON
        try:
            viz_data = json.loads(response_text)
            logger.info("✅ Successfully parsed Claude's JSON response")
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing failed: {e}")
            logger.error(f"Problematic text: {response_text[:500]}")
            
            # Try to find JSON within the text
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                viz_data = json.loads(json_match.group(0))
                logger.info("✅ Extracted and parsed JSON from within text")
            else:
                raise ValueError(f"Cannot parse JSON: {e}")
        
        # Validate and fill in missing pieces
        if "status" not in viz_data:
            viz_data["status"] = "complete"
        
        if "data" not in viz_data:
            viz_data["data"] = {
                "columns": list(result[0].keys()) if result else [],
                "rows": result
            }
        
        if "metadata" not in viz_data or not viz_data["metadata"]:
            viz_data["metadata"] = {
                "row_count": len(result),
                "column_count": len(result[0].keys()) if result else 0,
                "columns": list(result[0].keys()) if result else [],
                **(metadata or {})
            }
        
        # Ensure visualization has config and alternative_views
        if "visualization" in viz_data:
            if "config" not in viz_data["visualization"]:
                viz_data["visualization"]["config"] = _generate_default_config(
                    viz_data["visualization"].get("type", "table")
                )
            if "alternative_views" not in viz_data["visualization"]:
                viz_data["visualization"]["alternative_views"] = []
        
        return viz_data
        
    except Exception as e:
        logger.exception("Error parsing agent response")
        # Return a basic fallback structure
    return {
            "status": "error",
            "error": f"Failed to parse agent response: {str(e)}",
            "data": {
                "columns": list(result[0].keys()) if result else [],
        "rows": result
            },
            "visualization": {
                "type": "table",
                "title": "Query Results",
                "chart_data": {"columns": list(result[0].keys()), "rows": result},
                "config": {},
                "alternative_views": []
            },
            "insights": {
                "key_findings": ["Agent response parsing failed"],
                "recommendations": []
            },
            "metadata": metadata or {}
        }


def _generate_default_config(chart_type: str) -> Dict[str, Any]:
    """
    Generate default Chart.js configuration for a chart type.
    
    Used as fallback if Claude doesn't provide complete config.
    Provides responsive design, dark theme styling, and appropriate scales.
    
    Args:
        chart_type: Type of chart (line_chart, bar_chart, etc.)
        
    Returns:
        Chart.js configuration dictionary
    """
    config = {
        "responsive": True,
        "maintainAspectRatio": False,
        "interaction": {
            "mode": "index",
            "intersect": False
        }
    }
    
    if chart_type in ["bar_chart", "line_chart", "grouped_bar_chart"]:
        config["scales"] = {
            "x": {
                "title": {"display": True, "text": "X Axis", "color": "#9CA3AF"},
                "grid": {"color": "rgba(75, 85, 99, 0.3)", "borderDash": [5, 5]},
                "ticks": {"color": "#9CA3AF"}
            },
            "y": {
                "title": {"display": True, "text": "Y Axis", "color": "#9CA3AF"},
                "beginAtZero": True,
                "grid": {"color": "rgba(75, 85, 99, 0.3)", "borderDash": [5, 5]},
                "ticks": {"color": "#9CA3AF"}
            }
        }
        config["plugins"] = {
            "legend": {"display": True, "labels": {"color": "#9CA3AF"}},
            "tooltip": {
                "backgroundColor": "rgba(17, 24, 39, 0.9)",
                "titleColor": "#fff",
                "bodyColor": "#fff"
            }
        }
    
    return config


def generate_visualization(
    query: str,
    result: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate visualization using Strands Agent with Claude.
    
    Public API wrapper that calls the Strands Agent implementation.
    This is the main entry point used by app.py.
    
    Args:
        query: SQL query that generated the results
        result: List of row dictionaries
        metadata: Optional metadata
        
    Returns:
        Complete visualization specification generated by Claude
    """
    return generate_visualization_with_agent(query, result, metadata)


def _empty_visualization_response() -> Dict[str, Any]:
    """
    Return visualization response for empty query results.
    
    Returns:
        Minimal visualization response indicating no data available
    """
    return {
        "status": "empty",
        "kpis": [],
        "data": {"columns": [], "rows": []},
        "visualization": {
            "type": "empty",
            "title": "No Data Available",
            "chart_data": {},
            "config": {},
            "alternative_views": []
        },
        "insights": {
            "key_findings": ["No data returned from the query"],
            "recommendations": []
        },
        "metadata": {"row_count": 0, "column_count": 0}
    }
