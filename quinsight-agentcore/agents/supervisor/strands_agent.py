"""
Supervisor Agent - Entry point for all user interactions

This agent:
1. Receives user requests (question_id OR question)
2. Routes to appropriate path:
   - FAQ path: If question_id is provided
   - Non-FAQ path: If question is provided (future)
3. Coordinates with tools/Lambda for data operations

Architecture:
    POST → Supervisor AgentCore Runtime (HTTPS)
    ↓
    Supervisor Agent (this file)
    ↓
    FAQ Tool (Lambda) → DynamoDB + Redshift

Version: 1.2.0 - Testing 
"""

from strands import Agent, tool
from strands.models import BedrockModel
from typing import Dict, Any, Optional
from pathlib import Path
import json
import re
import boto3
import os
import logging
import time
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Import visualization agent tool
try:
    from agents.viz import visualization_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import visualization_agent_tool: {e}")
    visualization_agent_tool = None

# Import query execution agent tool
try:
    from agents.queryexec import query_exec_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import query_exec_agent_tool: {e}")
    query_exec_agent_tool = None

# Import metadata agent tool
try:
    from agents.metadata import metadata_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import metadata_agent_tool: {e}")
    metadata_agent_tool = None

# Configure logging to output to stdout (for CloudWatch)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Log startup
logger.info("Supervisor Agent initializing")

# Initialize BedrockAgentCoreApp
app = BedrockAgentCoreApp()

# Environment variables
FAQ_LAMBDA_ARN = os.environ.get('FAQ_LAMBDA_ARN', '')

# AWS clients (initialized lazily to avoid module-level failures)
_lambda_client = None

def get_lambda_client():
    global _lambda_client
    if _lambda_client is None:
        # Get region from environment variable or default to us-west-2
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client


@tool
def fetch_faq_data(question_id: str) -> Dict[str, Any]:
    """
    Fetch FAQ data from DynamoDB and execute SQL query on Redshift.
    
    This tool invokes a Lambda function that:
    1. Retrieves SQL template from DynamoDB using question_id
    2. Executes SQL query on Redshift provisioned cluster
    3. Returns only query and data (no visualization)
    
    Args:
        question_id: The FAQ question identifier
        
    Returns:
        Dictionary containing:
        {
            "sql_query": str,
            "results": List[Dict],
            "question_id": str
        }
    """
    start_time = time.time()
    try:
        logger.info(f"Tool invoked: fetch_faq_data, question_id={question_id}")
        
        # Invoke FAQ Lambda
        lambda_start = time.time()
        response = get_lambda_client().invoke(
            FunctionName=FAQ_LAMBDA_ARN,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'question_id': question_id
            })
        )
        lambda_duration = time.time() - lambda_start
        
        # Parse response
        payload_str = response['Payload'].read().decode('utf-8')
        payload = json.loads(payload_str)
        
        status_code = response['StatusCode']
        logger.info(f"Lambda responded: status={status_code}, duration={lambda_duration:.2f}s")
        
        if status_code != 200:
            error_msg = payload.get('errorMessage', 'Unknown error')
            logger.error(f"Lambda invocation failed: status={status_code}, error={error_msg}")
            return {
                "error": f"Lambda invocation failed: {error_msg}"
            }
        
        # Extract body if it's a Lambda proxy response
        if 'body' in payload:
            body = json.loads(payload['body']) if isinstance(payload['body'], str) else payload['body']
        else:
            body = payload
        
        # Check for errors in body
        if 'error' in body:
            logger.error(f"FAQ Lambda returned error: {body['error']}")
            return {"error": body['error']}
        
        # Extract data
        sql_query = body.get("query", "")
        results = body.get("result", [])
        row_count = len(results)
        
        total_duration = time.time() - start_time
        logger.info(f"FAQ data fetched successfully: question_id={question_id}, rows={row_count}, total_duration={total_duration:.2f}s")
        
        return {
            "sql_query": sql_query,
            "results": results,
            "question_id": question_id
        }
        
    except Exception as e:
        total_duration = time.time() - start_time
        logger.error(f"Error fetching FAQ data: question_id={question_id}, error={str(e)}, duration={total_duration:.2f}s", exc_info=True)
        return {
            "error": f"Failed to fetch FAQ data: {str(e)}"
        }


# Load system prompt from file
# In Docker: /app/agents/supervisor/strands_agent.py -> /app/prompts/supervisor/system.md
_prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'supervisor' / 'system.md'
_system_prompt = ""
if _prompt_path.exists():
    logger.info(f"Loading system prompt from: {_prompt_path}")
    with open(_prompt_path, 'r') as f:
        _system_prompt = f.read()
else:
    logger.warning(f"System prompt file not found at: {_prompt_path}, using default prompt")
    _system_prompt = """You are the Supervisor Agent for Quinstreet data analytics platform.

Available Tools:
1. fetch_faq_data: Fetch FAQ data from DynamoDB and execute SQL query on Redshift
   - Use when: question_id is provided
   - Returns: {"sql_query": str, "results": List[Dict], "question_id": str}

2. visualization_agent_tool: Generate visualizations, charts, KPIs, and insights from query results
   - Use when: You have SQL query results that need visualization
   - Returns: JSON string with {"query": str, "result": List[Dict], "visualization": Dict}

3. query_exec_agent_tool: Generate SQL from natural language and execute on Redshift
   - Use when: User asks a natural language question about data (when question_id is NOT provided)
   - Args: user_question (required), metadata_context (optional), execution_context (optional)
   - Returns: JSON string with query execution results including SQL, data, and status

Workflow for FAQ Path:
1. When question_id is provided:
   - Call fetch_faq_data(question_id) to get SQL query and results
   - If results are returned successfully, call visualization_agent_tool(sql_query, results, {"question_id": question_id})
   - Return the visualization response

Workflow for Custom Data Questions:
1. When question is provided (without question_id):
   - Call query_exec_agent_tool(user_question=question, metadata_context={...}, execution_context={...})
   - The tool will generate SQL, authorize it, and execute if authorized
   - Optionally call visualization_agent_tool if visualization is needed
   - Return the structured response with query results
"""

# Collect tools list
_tools = [fetch_faq_data]
if visualization_agent_tool:
    _tools.append(visualization_agent_tool)
    logger.info("Visualization agent tool added to supervisor tools")
else:
    logger.warning("Visualization agent tool not available - supervisor will work without visualization capability")

# Query execution agent tool - activated
if query_exec_agent_tool:
    _tools.append(query_exec_agent_tool)
    logger.info("Query execution agent tool added to supervisor tools")
else:
    logger.warning("Query execution agent tool not available - supervisor will work without query execution capability")

# Metadata agent tool - activated
if metadata_agent_tool:
    _tools.append(metadata_agent_tool)
    logger.info("Metadata agent tool added to supervisor tools")
else:
    logger.warning("Metadata agent tool not available - supervisor will work without metadata discovery capability")

# Initialize BedrockModel and Agent
# Using Claude 3 Sonnet (February 2024) - original stable model, standard Bedrock (no Marketplace needed)
# Note: This is the original Claude 3 Sonnet, guaranteed to work without Marketplace subscription
model_id = "anthropic.claude-3-sonnet-20240229-v1:0"

# Log model ID prominently for verification
logger.info("=" * 80)
logger.info(f"SUPERVISOR AGENT STARTING - Bedrock Model: {model_id}")
logger.info("=" * 80)
import os
if os.getenv("IMAGE_VERSION"):
    logger.info(f"Docker Image Version: {os.getenv('IMAGE_VERSION')}")
logger.info("=" * 80)

model = BedrockModel(model_id=model_id)
logger.info(f"BedrockModel initialized successfully with model_id: {model_id}")

logger.info(f"Initializing Supervisor Agent with tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in _tools]}")
supervisor_agent = Agent(
    model=model,
    name="supervisor_agent",
    system_prompt=_system_prompt,
    tools=_tools,
    callback_handler=None
)

logger.info("Supervisor Agent initialization complete")


@app.entrypoint
async def handler(payload: Dict[str, Any]):
    """
    Handler for AgentCore Runtime (ASYNC required for streaming).
    
    Handles both payload formats:
    - Direct: {"question_id": "...", "question": "..."}
    - AWS SDK: {"input": {"question_id": "...", "question": "..."}}
    
    Expected input:
    {
        "question_id": "faq_001",  # For FAQ path
        "question": null
    }
    OR
    {
        "question_id": null,
        "question": "What is our revenue trend?",  # For QueryExec path
        "grounding": {  # Optional: Grounding payload from metadata agent
            "allowed_tables": [...],
            "semantic_context": {...},
            "constraints": {...}
        }
    }
    
    Yields:
        Dict[str, Any] - Response dictionary (BedrockAgentCoreApp handles JSON encoding)
    """
    request_start = time.time()
    request_id = f"req-{int(request_start * 1000)}"
    
    try:
        logger.info(f"Request received: id={request_id}")
        
        # Handle string payload
        if isinstance(payload, str):
            logger.debug(f"Parsing string payload: id={request_id}")
            payload = json.loads(payload)
        
        # Handle AWS SDK format: {"input": {...}} or direct format: {...}
        if isinstance(payload, dict) and "input" in payload:
            logger.debug(f"Extracting payload from SDK wrapper: id={request_id}")
            payload = payload["input"]
        
        # Extract request parameters
        question_id = payload.get('question_id')
        question = payload.get('question')
        grounding = payload.get('grounding')  # Grounding payload from metadata agent
        
        logger.info(f"Request parsed: id={request_id}, question_id={question_id}, has_question={bool(question)}, has_grounding={bool(grounding)}")
        
        # Route based on input
        if question_id:
            # FAQ Path - fetch data and return structured response
            logger.info(f"Routing decision: FAQ path selected for question_id={question_id}, id={request_id}")
            
            # Directly call tool to get data
            faq_result = fetch_faq_data(question_id)
            
            # Check for errors
            if "error" in faq_result:
                logger.error(f"FAQ processing failed: id={request_id}, error={faq_result['error']}")
                result = {
                    "query": None,
                    "data": [],
                    "error": faq_result["error"]
                }
            else:
                sql_query = faq_result.get("sql_query", "")
                results = faq_result.get("results", [])
                row_count = len(results)
                query_length = len(sql_query)
                logger.info(f"FAQ processing succeeded: id={request_id}, rows={row_count}, query_length={query_length}")
                
                # Step 2: Generate visualization if we have data and visualization tool is available
                if results and visualization_agent_tool:
                    try:
                        logger.info(f"Generating visualization: id={request_id}, rows={row_count}")
                        viz_start = time.time()
                        
                        # Call visualization tool with SQL query and results
                        metadata = {"question_id": question_id, "source": "faq_path"}
                        viz_response_str = visualization_agent_tool(
                            sql_query=sql_query,
                            results=results,
                            metadata=metadata
                        )
                        
                        viz_duration = time.time() - viz_start
                        logger.info(f"Visualization generated: id={request_id}, duration={viz_duration:.2f}s")
                        
                        # Validate response before parsing
                        if not viz_response_str or not isinstance(viz_response_str, str):
                            logger.error(f"Visualization agent returned invalid response: type={type(viz_response_str)}, value={viz_response_str}")
                            raise ValueError(f"Visualization agent returned empty or invalid response: {type(viz_response_str)}")
                        
                        # Parse visualization response
                        try:
                            viz_response = json.loads(viz_response_str)
                            # Return the full visualization response (includes query, data, visualization, and agent_thinking)
                            # Ensure all required fields are present for frontend compatibility
                            viz_obj = viz_response.get("visualization", {})
                            result = {
                                "query": viz_response.get("query", sql_query),
                                "data": viz_response.get("result", results),
                                "visualization": viz_obj,
                                "agent_thinking": viz_response.get("agent_thinking", None)  # Always include, even if None
                            }
                            
                            # Log detailed thinking content for analysis (if present)
                            agent_thinking = result.get("agent_thinking")
                            if agent_thinking:
                                try:
                                    # Truncate very long thinking content to avoid log overflow
                                    thinking_for_log = agent_thinking
                                    if len(agent_thinking) > 20000:
                                        thinking_for_log = agent_thinking[:20000] + "... [truncated]"
                                        logger.debug(f"Thinking content truncated for logging (original length: {len(agent_thinking)})")
                                    
                                    thinking_log_entry = {
                                        "event_type": "supervisor_received_thinking",
                                        "timestamp": time.time(),
                                        "request_id": request_id,
                                        "question_id": question_id,
                                        "thinking": thinking_for_log,
                                        "thinking_length": len(agent_thinking)
                                    }
                                    logger.info(f"SUPERVISOR_RECEIVED_THINKING: {json.dumps(thinking_log_entry, default=str, ensure_ascii=False)}")
                                except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
                                    logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                                    # Log at least basic info even if full logging fails
                                    logger.info(f"SUPERVISOR_RECEIVED_THINKING (simplified): event=supervisor_received_thinking, request_id={request_id}, thinking_length={len(agent_thinking) if agent_thinking else 0}")
                                except Exception as log_error:
                                    logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                            else:
                                logger.warning(f"Visualization response missing agent_thinking field: id={request_id}")
                        except (json.JSONDecodeError, ValueError, TypeError) as e:
                            logger.error(f"Failed to parse visualization response: id={request_id}, error={str(e)}, response_type={type(viz_response_str)}, response_preview={str(viz_response_str)[:200] if viz_response_str else 'None'}")
                            # Fallback to basic response
                            result = {
                                "query": sql_query,
                                "data": results
                            }
                    except Exception as e:
                        logger.error(f"Visualization generation failed: id={request_id}, error={str(e)}", exc_info=True)
                        # Fallback to basic response without visualization
                        result = {
                            "query": sql_query,
                            "data": results
                        }
                else:
                    # No data or visualization tool not available - return basic response
                    if not results:
                        logger.warning(f"No results returned from FAQ query: id={request_id}")
                    if not visualization_agent_tool:
                        logger.warning(f"Visualization tool not available: id={request_id}")
                    
                    result = {
                        "query": sql_query,
                        "data": results
                    }
            
            # Return as dict (BedrockAgentCoreApp will handle JSON encoding)
            response_size = len(json.dumps(result))
            total_duration = time.time() - request_start
            logger.info(f"Request completed: id={request_id}, path=faq, duration={total_duration:.2f}s, response_size={response_size} bytes")
            yield result
            
        elif question:
            # Non-FAQ Path - Complete flow: Supervisor → Metadata → Supervisor → QueryExec → Supervisor → Viz → Supervisor
            logger.info(f"Routing decision: Non-FAQ path selected, id={request_id}, question='{question[:50]}...'")
            
            try:
                # Build message for supervisor agent
                # The supervisor agent will orchestrate the complete flow:
                # 1. Call metadata_agent_tool to get grounding payload
                # 2. Call query_exec_agent_tool with grounding payload
                # 3. Call visualization_agent_tool with query results
                # 4. Return complete response
                
                if grounding:
                    # Grounding payload already provided (e.g., from external metadata agent)
                    # Supervisor can skip metadata_agent_tool and go directly to query_exec_agent_tool
                    grounding_json = json.dumps(grounding)
                    agent_message = f"""User Question: {question}

CRITICAL: You MUST actually call the tools - do NOT describe what they would do. Execute the tools and use their real responses.

You have received a grounding payload. Follow the Non-FAQ path flow:

1. ACTUALLY CALL query_exec_agent_tool(user_question="{question}", grounding={grounding_json})
   - DO NOT describe what it would return - actually call it and get the real response
   - Pass the grounding payload as a JSON string - the tool handles all parsing/normalization internally
   - The tool returns a JSON string - extract fields directly from the JSON string (query, status, data, columns, visualization_data)
   - Check status field - if not "SUCCESS", return error and stop

2. If status is "SUCCESS" and data is returned:
   - Extract query, columns, data, and visualization_data from the JSON string response
   - IMPORTANT: Use the "visualization_data" field (already truncated to 50 rows) instead of the full "data" field
   - ACTUALLY CALL visualization_agent_tool(sql_query=query, results=visualization_data_json_string, metadata=metadata_json_string)
   - Pass visualization_data as a JSON string (extract the visualization_data field from the response)
   - Pass metadata as a JSON string (the tool will parse it internally)
   - The tool returns a JSON string - extract the visualization response

3. Return the complete response as a JSON object with fields: query, data (use the full "data" field, not visualization_data), visualization

IMPORTANT: 
- YOU MUST ACTUALLY CALL THE TOOLS - do NOT describe hypothetical tool outputs
- All tools return JSON strings - pass JSON strings directly between tools (the tools handle parsing internally)
- Do NOT try to execute Python code like json.loads() - just pass JSON strings directly
- Return the final response as a JSON object with fields: query, data, visualization - NOT as text describing what would happen"""
                    logger.info(f"Non-FAQ path with pre-provided grounding: id={request_id}, tables={len(grounding.get('allowed_tables', []))}")
                else:
                    # No grounding provided - supervisor must call metadata_agent_tool first
                    agent_message = f"""User Question: {question}

CRITICAL: You MUST actually call the tools - do NOT describe what they would do. Execute the tools and use their real responses.

Follow the complete Non-FAQ path flow (Supervisor → Metadata → Supervisor → QueryExec → Supervisor → Viz → Supervisor):

1. ACTUALLY CALL metadata_agent_tool(question="{question}") to get the grounding payload
   - DO NOT describe what it would return - actually call it and get the real response
   - The tool returns a JSON string - pass this JSON string directly to query_exec_agent_tool
   - The query_exec_agent_tool will parse it internally - you do NOT need to parse it
   - Check if the response contains "error" - if present, return error to user and stop

2. ACTUALLY CALL query_exec_agent_tool(user_question="{question}", grounding=<grounding_json_string_from_metadata_agent>)
   - DO NOT describe what it would return - actually call it and get the real response
   - Pass the JSON string from metadata_agent_tool directly as the grounding parameter
   - The tool handles all parsing/normalization internally - just pass the JSON string as-is
   - The tool returns a JSON string - extract fields directly from the JSON string (query, status, data, columns, visualization_data)
   - Check status field - if not "SUCCESS", return error and stop

3. If status is "SUCCESS" and data is returned:
   - Extract query, columns, data, and visualization_data from the JSON string response
   - IMPORTANT: Use the "visualization_data" field (already truncated to 50 rows) instead of the full "data" field
   - ACTUALLY CALL visualization_agent_tool(sql_query=query, results=visualization_data_json_string, metadata=metadata_json_string)
   - Pass visualization_data as a JSON string (extract the visualization_data field from the response)
   - Pass metadata as a JSON string (the tool will parse it internally)
   - The tool returns a JSON string - extract the visualization response

4. Return the complete response as a JSON object with fields: query, data (use the full "data" field, not visualization_data), visualization

IMPORTANT: 
- YOU MUST ACTUALLY CALL THE TOOLS - do NOT describe hypothetical tool outputs
- All tools return JSON strings - pass JSON strings directly between tools (the tools handle parsing internally)
- Do NOT try to execute Python code like json.loads() - just pass JSON strings directly
- Return the final response as a JSON object with fields: query, data, visualization - NOT as text describing what would happen"""
                    logger.info(f"Non-FAQ path - will call metadata agent first: id={request_id}")
                
                # Call the supervisor agent with the question (and grounding context if available)
                agent_start = time.time()
                agent_response = supervisor_agent(agent_message)
                agent_duration = time.time() - agent_start
                
                # Extract the text response from the agent
                response_text = agent_response.message['content'][0]['text']
                logger.info(f"Agent responded successfully: id={request_id}, agent_duration={agent_duration:.2f}s, response_length={len(response_text)}")
                
                # Try to parse JSON response if the agent returned structured data
                # The agent should return JSON with query, data, and visualization
                try:
                    # Check if response contains JSON
                    if '{' in response_text and '}' in response_text:
                        # Try to extract JSON from response
                        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                        if json_match:
                            parsed_response = json.loads(json_match.group())
                            result = parsed_response
                        else:
                            # Response is text, wrap it
                            result = {
                                "query": None,
                                "data": [],
                                "message": response_text
                            }
                    else:
                        result = {
                            "query": None,
                            "data": [],
                            "message": response_text
                        }
                except (json.JSONDecodeError, ValueError) as parse_error:
                    logger.warning(f"Could not parse agent response as JSON: {parse_error}, using text response")
                    result = {
                        "query": None,
                        "data": [],
                        "message": response_text
                    }
                
            except Exception as e:
                logger.error(f"Agent invocation failed: id={request_id}, error={str(e)}", exc_info=True)
                result = {
                    "query": None,
                    "data": [],
                    "message": "I apologize, but I encountered an error processing your question. Please try again or use a question_id for FAQ queries.",
                    "error": str(e)
                }
            
            total_duration = time.time() - request_start
            logger.info(f"Request completed: id={request_id}, path=queryexec, duration={total_duration:.2f}s")
            yield result
        else:
            logger.error(f"Request validation failed: id={request_id}, reason=missing_parameters")
            result = {
                "query": None,
                "data": [],
                "error": "Either question_id or question must be provided"
            }
            
            total_duration = time.time() - request_start
            logger.info(f"Request completed: id={request_id}, path=error, duration={total_duration:.2f}s")
            yield result
        
    except Exception as e:
        total_duration = time.time() - request_start
        logger.error(f"Request failed: id={request_id}, duration={total_duration:.2f}s, error={str(e)}", exc_info=True)
        result = {
            "query": None,
            "data": [],
            "error": f"Supervisor agent error: {str(e)}"
        }
        yield result



if __name__ == "__main__":
    # Run the BedrockAgentCoreApp server
    app.run()

