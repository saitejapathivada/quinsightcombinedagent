"""
Visualization Agent - Bedrock AgentCore Entry Point

This agent receives query results from the FAQ path and generates:
1. Dynamic KPIs
2. Chart specifications (Chart.js compatible)
3. AI-generated insights
4. Actionable recommendations

The agent has access to tools:
- query_redshift: Execute SQL queries on Redshift (via MCP)
"""
import json
import logging
import os
from typing import Any, Dict

from strands import Agent

from . import agent_graph

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for AgentCore runtime.
    
    Expected event from FAQ Lambda via AgentCore:
    {
        "question_id": "123",
        "sql_query": "SELECT vendor, revenue FROM...",
        "question_text": "Show me top vendors by revenue",
        "action": "generate_visualization"  // or "query_and_visualize"
    }
    
    Returns:
    {
        "status": "complete",
        "kpis": [...],
        "data": {...},
        "visualization": {...},
        "insights": {...}
    }
    """
    logger.info("Viz Agent invoked via AgentCore")
    logger.info(f"Event: {json.dumps(event, default=str)}")
    
    try:
        # Extract input from AgentCore event
        request_data = _parse_agentcore_event(event)
        action = request_data.get("action", "generate_visualization")
        
        if action == "query_and_visualize":
            # Viz agent queries Redshift using MCP tool, then visualizes
            return _query_and_visualize(request_data, context)
        elif action == "generate_visualization":
            # Viz agent receives pre-executed results, just visualizes
            return _generate_visualization_from_results(request_data, context)
        else:
            return {
                "status": "error",
                "error": f"Unknown action: {action}"
            }
    
    except Exception as e:
        logger.exception("Error in viz agent")
        return {
            "status": "error",
            "error": str(e),
            "details": "Visualization agent encountered an error"
        }


def _parse_agentcore_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse AgentCore event to extract request data.
    
    AgentCore may wrap the event in different formats.
    """
    # Check if it's a direct event or wrapped
    if "body" in event:
        body = event["body"]
        if isinstance(body, str):
            return json.loads(body)
        return body
    
    # Direct event
    return event


def _query_and_visualize(request_data: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Query Redshift using MCP tool, then generate visualization.
    
    This is used when the viz agent needs to execute the query itself.
    """
    logger.info("Action: query_and_visualize")
    
    sql_query = request_data.get("sql_query")
    if not sql_query:
        return {
            "status": "error",
            "error": "Missing sql_query in request"
        }
    
    # Initialize Strands agent with MCP tools
    agent = Agent(
        name="viz_agent",
        instructions="""You are a data visualization expert.
        
Your task:
1. Execute the provided SQL query using the query_redshift tool
2. Analyze the results
3. Generate a complete visualization specification

Return the visualization spec as JSON.""",
        tools=["query_redshift"]  # MCP tool configured in viz.yaml
    )
    
    try:
        # Agent uses MCP tool to query Redshift
        logger.info("Invoking agent with SQL query")
        response = agent.run(
            f"Execute this SQL query and generate a complete visualization:\n\n{sql_query}"
        )
        
        # Extract results from agent response
        # The MCP tool returns {columns, rows}
        result_data = _extract_tool_results(response)
        
        if not result_data or "rows" not in result_data:
            return {
                "status": "error",
                "error": "Failed to extract query results from agent"
            }
        
        # Generate visualization from results
        visualization = agent_graph.generate_visualization(
            query=sql_query,
            result=result_data["rows"],
            metadata={
                "question_id": request_data.get("question_id"),
                "question_text": request_data.get("question_text"),
                "source": "agentcore"
            }
        )
        
        return visualization
        
    except Exception as e:
        logger.exception("Error in query_and_visualize")
        return {
            "status": "error",
            "error": str(e)
        }


def _generate_visualization_from_results(request_data: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Generate visualization from pre-executed query results.
    
    This is used when FAQ Lambda already executed the query.
    Simpler and faster - no tool invocation needed.
    """
    logger.info("Action: generate_visualization")
    
    sql_query = request_data.get("sql_query")
    result = request_data.get("result") or request_data.get("rows")
    
    if not sql_query or not result:
        return {
            "status": "error",
            "error": "Missing sql_query or result in request"
        }
    
    try:
        # Generate visualization directly (no MCP tool needed)
        visualization = agent_graph.generate_visualization(
            query=sql_query,
            result=result,
            metadata={
                "question_id": request_data.get("question_id"),
                "question_text": request_data.get("question_text"),
                "source": "faq_path"
            }
        )
        
        logger.info("Visualization generated successfully")
        return visualization
        
    except Exception as e:
        logger.exception("Error generating visualization")
        return {
            "status": "error",
            "error": str(e)
        }


def _extract_tool_results(agent_response: Any) -> Dict[str, Any]:
    """
    Extract query results from Strands agent response.
    
    The agent may return results in various formats depending on
    how the MCP tool response is structured.
    """
    # TODO: Implement based on actual Strands SDK response format
    # This will depend on how the MCP tool returns data
    
    if isinstance(agent_response, dict):
        return agent_response
    
    if hasattr(agent_response, 'data'):
        return agent_response.data
    
    # Fallback: try to parse as JSON
    try:
        if isinstance(agent_response, str):
            return json.loads(agent_response)
    except:
        pass
    
    return {}


# For local testing
if __name__ == "__main__":
    # Test event
    test_event = {
        "action": "generate_visualization",
        "question_id": "123",
        "sql_query": "SELECT vendor_derived, SUM(revenue) as revenue FROM table GROUP BY 1 ORDER BY 2 DESC LIMIT 5",
        "question_text": "Show me top 5 vendors by revenue",
        "result": [
            {"vendor_derived": "JG Wentworth", "revenue": 6721978.56},
            {"vendor_derived": "National Debt Relief", "revenue": 4288677.82},
            {"vendor_derived": "Century", "revenue": 1660874.99},
            {"vendor_derived": "SpringLeaf", "revenue": 1284564.36},
            {"vendor_derived": "Net Credit", "revenue": 774250.0}
        ]
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))

