"""
HTTP Server for Bedrock AgentCore Runtime.

Exposes the visualization agent as an HTTP endpoint for AgentCore invocation.
Uses singleton agent pattern for improved performance.
"""
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict, Optional
from pathlib import Path

try:
    from agents.viz import agent_graph
except ImportError:
    # If running as module
    from . import agent_graph

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Singleton agent instance for performance optimization
_agent_singleton = None

def get_or_create_agent():
    """
    Get or create singleton agent instance.
    
    Agent is initialized once on first request and reused for subsequent requests,
    avoiding initialization overhead.
    
    Returns:
        Initialized Strands Agent instance
    """
    global _agent_singleton
    
    if _agent_singleton is None:
        logger.info("Initializing singleton Strands Agent")
        try:
            from strands import Agent
            from agents.viz.schema import VisualizationOutput
            
            # Load system prompt
            prompt_path = Path('/app/prompts/viz/system.md')
            if prompt_path.exists():
                with open(prompt_path, 'r') as f:
                    system_prompt = f.read()
            else:
                system_prompt = "You are a data visualization expert. Return JSON visualization."
            
            _agent_singleton = Agent(
                model="anthropic.claude-3-sonnet-20240229-v1:0",
                name="viz_agent",
                structured_output_model=VisualizationOutput,
                system_prompt=system_prompt
            )
            logger.info("Singleton agent initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize singleton agent: {e}")
            _agent_singleton = None
            raise
    
    return _agent_singleton


class AgentCoreHandler(BaseHTTPRequestHandler):
    """
    HTTP request handler for AgentCore invocations.
    
    AgentCore sends POST requests with JSON payload to invoke the agent.
    This handler processes those requests and returns agent responses.
    """
    
    def do_POST(self):
        """Handle POST requests from AgentCore."""
        try:
            logger.info("AgentCore request received: %s", self.path)
            logger.info("Headers: %s", dict(self.headers))
            
            # Read request body
            content_length = int(self.headers.get('Content-Length', 0))
            request_body = self.rfile.read(content_length).decode('utf-8')
            
            logger.info(f"Request body length: {content_length}")
            logger.info(f"Request body: {request_body[:500]}")
            
            # Parse JSON payload
            event = json.loads(request_body)
            
            # Extract request data
            request_data = self._parse_event(event)
            action = request_data.get("action", "generate_visualization")
            
            logger.info(f"Action: {action}")
            logger.info(f"Question ID: {request_data.get('question_id', 'unknown')}")
            logger.info(f"Rows: {len(request_data.get('result', []))}")
            
            # Generate visualization using our agent
            if action == "generate_visualization":
                result = self._generate_visualization(request_data)
            else:
                result = {
                    "status": "error",
                    "error": f"Unknown action: {action}"
                }
            
            # Send JSON response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response_json = json.dumps(result)
            self.wfile.write(response_json.encode('utf-8'))
            
            logger.info("Response sent: status=%s", result.get('status'))
            
        except Exception as e:
            logger.exception("Error handling AgentCore request")
            
            # Send error response
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            error_response = {
                "status": "error",
                "error": str(e),
                "details": "Agent encountered an error"
            }
            self.wfile.write(json.dumps(error_response).encode('utf-8'))
    
    def do_GET(self):
        """Handle GET requests (health checks)."""
        if self.path == '/health' or self.path == '/ping':
            # Health check endpoint for AgentCore
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            health = {
                "status": "healthy",
                "service": "viz_agent",
                "version": "1.0"
            }
            self.wfile.write(json.dumps(health).encode('utf-8'))
            logger.info("Health check: OK")
        else:
            self.send_response(404)
            self.end_headers()
    
    def _parse_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Parse AgentCore event to extract request data."""
        # Handle wrapped events
        if "body" in event:
            body = event["body"]
            if isinstance(body, str):
                return json.loads(body)
            return body
        return event
    
    def _generate_visualization(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate visualization using singleton agent.
        
        Args:
            request_data: Request containing sql_query, result, and metadata
            
        Returns:
            Complete visualization specification dictionary
        """
        try:
            sql_query = request_data.get("sql_query", "")
            result = request_data.get("result", [])
            metadata = request_data.get("metadata", {})
            
            logger.info("Generating visualization for query (length=%d, rows=%d)", 
                       len(sql_query), len(result))
            
            try:
                agent = get_or_create_agent()
                
                # Generate with singleton agent
                import asyncio
                import time
                
                start_time = time.time()
                
                # Build message
                result_json = json.dumps(result, default=str)
                user_message = f"""Analyze this query result and create a complete visualization specification.

SQL Query:
{sql_query}

Results ({len(result)} rows):
{result_json}

Generate the complete visualization with KPIs, chart data, insights, and recommendations."""
                
                # Invoke directly
                response = asyncio.run(agent.invoke_async(user_message))
                
                # Extract structured output
                if hasattr(response, 'structured_output') and response.structured_output:
                    visualization = response.structured_output.dict()
                    
                    # Fill in data if not present
                    if "data" not in visualization:
                        visualization["data"] = {
                            "columns": list(result[0].keys()) if result else [],
                            "rows": result
                        }
                    
                    elapsed = time.time() - start_time
                    logger.info("Singleton agent completed in %.2fs", elapsed)
                else:
                    raise ValueError("No structured output")
                    
            except Exception as e:
                logger.warning("Singleton agent failed: %s, using fallback", e)
                visualization = agent_graph.generate_visualization_with_agent(
                    query=sql_query,
                    result=result,
                    metadata=metadata
                )
            
            logger.info("Visualization generated: status=%s", 
                       visualization.get('status') if isinstance(visualization, dict) else 'unknown')
            
            return visualization
            
        except Exception as e:
            logger.exception("Error generating visualization")
            return {
                "status": "error",
                "error": str(e),
                "data": {
                    "columns": list(result[0].keys()) if result else [],
                    "rows": result
                }
            }
    
    def log_message(self, format, *args):
        """Override to use our logger instead of stderr."""
        logger.info(f"{self.address_string()} - {format % args}")


def run_server(port=8080):
    """
    Start HTTP server for AgentCore.
    
    This server listens for POST requests from AgentCore and
    invokes the visualization agent logic.
    """
    server_address = ('', port)
    httpd = HTTPServer(server_address, AgentCoreHandler)
    
    logger.info("Viz Agent HTTP Server starting on port %d", port)
    logger.info("Ready for AgentCore invocations")
    
    print(f"Viz Agent Server listening on port {port}")
    print("Ready to receive AgentCore requests")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server shutting down...")
        httpd.shutdown()


if __name__ == "__main__":
    run_server(port=8080)

