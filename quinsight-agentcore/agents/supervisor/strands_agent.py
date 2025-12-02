"""
Supervisor Agent - Central Orchestration Component

The Supervisor Agent serves as the primary entry point for all user interactions in the
Quinstreet data analytics platform. It implements a routing and orchestration pattern
that coordinates multiple specialized agents and tools to provide comprehensive data
analytics capabilities.

ARCHITECTURE OVERVIEW:
---------------------
The Supervisor Agent operates within the AWS Bedrock AgentCore Runtime framework, receiving
HTTP POST requests and routing them through two distinct execution paths:

1. FAQ Path (Pre-configured Queries):
   - Input: question_id (e.g., "faq_001")
   - Flow: Supervisor → FAQ Lambda → DynamoDB (SQL template) → Redshift (execution) → Viz Agent → Response
   - Use Case: Fast retrieval of pre-validated SQL queries with known results structure

2. Non-FAQ Path (Natural Language Queries):
   - Input: question (natural language, e.g., "Show me top 10 vendors by revenue")
   - Flow: Supervisor → Metadata Agent → Grounding Payload → QueryExec Agent → Lambda → Redshift → Viz Agent → Response
   - Use Case: Dynamic SQL generation from natural language with schema discovery and authorization

AGENT COORDINATION PATTERN:
---------------------------
The Supervisor implements the "Agents as Tools" pattern using the Strands Agents SDK:
- Metadata Agent: Converts NL questions to structured grounding payloads (schema discovery)
- QueryExec Agent: Generates SQL from grounding payloads, validates, and executes
- Viz Agent: Generates visualizations, KPIs, and insights from query results

Each agent is implemented as a callable tool function, allowing the Supervisor to invoke
them programmatically rather than relying on LLM tool selection.

DATA FLOW:
----------
Non-FAQ Path (Complete Flow):
1. User Question → Supervisor receives natural language question
2. Metadata Agent → Analyzes question, discovers relevant tables/columns from schema
3. Grounding Payload → Structured JSON with tables, columns, filters, aggregations
4. QueryExec Agent → Generates SQL, performs authorization checks
5. QueryExec Lambda → Executes SQL on Redshift (shared service)
6. Query Results → Returns structured data with metadata
7. Viz Agent → Generates visualizations, KPIs, insights
8. Supervisor → Combines query, data, and visualization into final response

ERROR HANDLING STRATEGY:
------------------------
The Supervisor implements graceful degradation at each step:
- Metadata Agent failure → Return error with grounding payload attempt
- QueryExec Agent failure → Return error with grounding payload (backward compatible)
- QueryExec unavailable → Return grounding payload only (Harsha's behavior)
- Viz Agent failure → Return query results without visualization
- All errors are logged with request_id for traceability

PERFORMANCE OPTIMIZATIONS:
--------------------------
- Lazy initialization of AWS clients (Lambda, DynamoDB)
- Singleton pattern for agent instances (Metadata, QueryExec, Viz)
- Cached prompts and configurations
- Truncated visualization_data (15 rows) for Viz Agent to avoid token limits
- Full data returned to client in final response

Version: 1.3.0 - Complete Non-FAQ Path Implementation
"""

from strands import Agent, tool
from strands.models import BedrockModel
from typing import Dict, Any, Optional
from pathlib import Path
import json
import boto3
import os
import logging
import time
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Import specialized agent tools using "Agents as Tools" pattern
# Each agent is implemented as a callable tool function that can be invoked directly
# by the Supervisor without relying on LLM tool selection

# Visualization Agent Tool: Generates Recharts-compatible visualizations, KPIs, and insights
# from SQL query results. Uses Claude 3 Sonnet with heuristics-based data analysis.
try:
    from agents.viz import visualization_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import visualization_agent_tool: {e}")
    visualization_agent_tool = None

# Query Execution Agent Tool: Generates SQL from natural language, performs authorization,
# and executes queries on Redshift via shared Lambda function. Implements hybrid authorization
# (Python rules + LLM semantic validation).
try:
    from agents.queryexec import query_exec_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import query_exec_agent_tool: {e}")
    query_exec_agent_tool = None

# Metadata Agent Tool: Converts natural language questions to structured grounding payloads
# by analyzing the question and discovering relevant tables/columns from schema metadata.
# Loads instructions from DynamoDB and combines with system prompt for context-aware grounding.
try:
    from agents.metadata import metadata_agent_tool
except ImportError as e:
    logging.warning(f"Failed to import metadata_agent_tool: {e}")
    metadata_agent_tool = None

# Configure logging to output to stdout for CloudWatch Logs integration
# All log entries are automatically captured by CloudWatch when running in AgentCore Runtime
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Log startup for deployment verification
logger.info("Supervisor Agent initializing")

# Initialize BedrockAgentCoreApp - required entry point for AgentCore Runtime
# This app handles HTTP request/response conversion and async streaming support
app = BedrockAgentCoreApp()

# Environment variables loaded from CDK stack configuration
# FAQ_LAMBDA_ARN: ARN of the FAQ Lambda function for pre-configured query execution
FAQ_LAMBDA_ARN = os.environ.get('FAQ_LAMBDA_ARN', '')

# AWS clients initialized lazily to avoid module-level failures during import
# Lambda client is created on first use to support both local development and Docker deployment
_lambda_client = None

def get_lambda_client():
    """
    Get or create AWS Lambda client using lazy initialization pattern.
    
    Lazy initialization ensures the client is only created when needed, avoiding
    module-level initialization failures in environments where AWS credentials
    may not be immediately available (e.g., during import in local development).
    
    Returns:
        boto3 Lambda client instance (singleton pattern)
    """
    global _lambda_client
    if _lambda_client is None:
        # Get region from environment variable or default to us-west-2
        # Supports both AWS_REGION and AWS_DEFAULT_REGION for compatibility
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client


@tool
def fetch_faq_data(question_id: str) -> Dict[str, Any]:
    """
    Fetch FAQ data from DynamoDB and execute SQL query on Redshift.
    
    This tool implements the FAQ path execution flow. It invokes a dedicated Lambda
    function that handles the complete FAQ query lifecycle:
    1. Retrieves pre-configured SQL template from DynamoDB using question_id
    2. Executes SQL query on Redshift provisioned cluster via direct connection
    3. Returns query and results (visualization is handled separately by Supervisor)
    
    ARCHITECTURE:
    The FAQ Lambda function is a shared service that:
    - Accesses DynamoDB table (quinstreet_FAQ) to retrieve SQL templates
    - Connects directly to Redshift using redshift-connector library
    - Executes queries with proper error handling and result formatting
    - Returns structured response with query and data
    
    The Supervisor calls this tool when question_id is provided, indicating a
    pre-configured FAQ query rather than a dynamic natural language question.
    
    Args:
        question_id: The FAQ question identifier (e.g., "faq_001")
                   Used as partition key in DynamoDB to retrieve SQL template
        
    Returns:
        Dictionary containing:
        {
            "sql_query": str,           # SQL query executed on Redshift
            "results": List[Dict],      # Query results as list of dictionaries
            "question_id": str          # Original question_id for reference
        }
        
        On error, returns:
        {
            "error": str                # Error message describing failure
        }
    """
    start_time = time.time()
    try:
        logger.info(f"Tool invoked: fetch_faq_data, question_id={question_id}")
        
        # Invoke FAQ Lambda function synchronously
        # RequestResponse invocation type ensures we wait for the Lambda to complete
        # before proceeding. The Lambda handles DynamoDB lookup and Redshift execution.
        lambda_start = time.time()
        response = get_lambda_client().invoke(
            FunctionName=FAQ_LAMBDA_ARN,
            InvocationType='RequestResponse',  # Synchronous invocation - wait for result
            Payload=json.dumps({
                'question_id': question_id  # Pass question_id to Lambda for DynamoDB lookup
            })
        )
        lambda_duration = time.time() - lambda_start
        
        # Parse Lambda response payload
        # Lambda responses are returned as bytes in the Payload field
        payload_str = response['Payload'].read().decode('utf-8')
        payload = json.loads(payload_str)
        
        # Check Lambda invocation status code
        # StatusCode 200 indicates successful invocation (not necessarily successful query execution)
        status_code = response['StatusCode']
        logger.info(f"Lambda responded: status={status_code}, duration={lambda_duration:.2f}s")
        
        if status_code != 200:
            # Lambda invocation failed (e.g., function not found, timeout, etc.)
            error_msg = payload.get('errorMessage', 'Unknown error')
            logger.error(f"Lambda invocation failed: status={status_code}, error={error_msg}")
            return {
                "error": f"Lambda invocation failed: {error_msg}"
            }
        
        # Handle Lambda proxy response format (if Lambda is behind API Gateway)
        # Direct Lambda invocation may return payload directly or wrapped in 'body' field
        if 'body' in payload:
            # API Gateway proxy format - body contains the actual response
            body = json.loads(payload['body']) if isinstance(payload['body'], str) else payload['body']
        else:
            # Direct Lambda response format
            body = payload
        
        # Check for application-level errors in Lambda response
        # Lambda may return 200 status but include error in response body
        if 'error' in body:
            logger.error(f"FAQ Lambda returned error: {body['error']}")
            return {"error": body['error']}
        
        # Extract SQL query and results from Lambda response
        # FAQ Lambda returns: {"query": "...", "result": [...]}
        sql_query = body.get("query", "")
        results = body.get("result", [])
        row_count = len(results)
        
        total_duration = time.time() - start_time
        logger.info(f"FAQ data fetched successfully: question_id={question_id}, rows={row_count}, total_duration={total_duration:.2f}s")
        
        # Return structured response for Supervisor to process
        # Supervisor will call Viz Agent with these results if visualization is needed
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


# Load system prompt from file for Supervisor Agent
# The system prompt defines the Supervisor's role, available tools, and routing logic
# Path resolution supports both Docker container (/app/prompts/...) and local development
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

# Collect tools list for Supervisor Agent
# Tools are registered with the Strands Agent so they can be invoked by the LLM
# Note: Metadata agent is called directly in handler (not via LLM tool selection) for deterministic routing
_tools = [fetch_faq_data]

# Visualization Agent Tool: Registered as tool for LLM to invoke when visualization is needed
# However, Supervisor calls it directly in handler for deterministic flow control
if visualization_agent_tool:
    _tools.append(visualization_agent_tool)
    logger.info("Visualization agent tool added to supervisor tools")
else:
    logger.warning("Visualization agent tool not available - supervisor will work without visualization capability")

# Query Execution Agent Tool: Registered as tool but called directly in handler for non-FAQ path
# This ensures deterministic routing without relying on LLM tool selection
if query_exec_agent_tool:
    _tools.append(query_exec_agent_tool)
    logger.info("Query execution agent tool added to supervisor tools")
else:
    logger.warning("Query execution agent tool not available - supervisor will work without query execution capability")

# Metadata Agent Tool: NOT added to _tools list - called directly in handler for automatic routing
# This ensures deterministic routing of natural language questions without LLM tool selection
# The Supervisor handler explicitly calls metadata_agent_tool when question (not question_id) is provided
if metadata_agent_tool:
    logger.info("Metadata agent tool available - will be used for automatic routing of natural language questions")
else:
    logger.warning("Metadata agent tool not available - supervisor will not be able to process natural language questions")

# Initialize BedrockModel and Supervisor Agent
# Model ID is loaded from configuration file (env/dev.json) to support environment-specific model selection
# This allows different models for dev/staging/prod without code changes
_config_path = Path(__file__).parent.parent.parent / 'env' / 'dev.json'
model_id = "anthropic.claude-3-sonnet-20240229-v1:0"  # Default fallback model

try:
    if _config_path.exists():
        with open(_config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            model_id = config.get("bedrock_model_id", model_id)
            logger.info(f"Loaded model ID from config: {model_id}")
    else:
        logger.warning(f"Config file not found at {_config_path}, using default model ID: {model_id}")
except Exception as e:
    logger.warning(f"Failed to load config, using default model ID: {model_id}, error: {str(e)}")

# Log model ID prominently for deployment verification and debugging
# This helps verify the correct model is being used in production
logger.info("=" * 80)
logger.info(f"SUPERVISOR AGENT STARTING - Bedrock Model: {model_id}")
logger.info("=" * 80)
if os.getenv("IMAGE_VERSION"):
    logger.info(f"Docker Image Version: {os.getenv('IMAGE_VERSION')}")
logger.info("=" * 80)

# Initialize BedrockModel with configured model ID
# BedrockModel is the Strands SDK wrapper for AWS Bedrock model invocation
model = BedrockModel(model_id=model_id)
logger.info(f"BedrockModel initialized successfully with model_id: {model_id}")

# Initialize Supervisor Agent with tools and system prompt
# The Agent instance handles LLM interactions and tool invocation
# Note: While tools are registered, the handler calls them directly for deterministic routing
logger.info(f"Initializing Supervisor Agent with tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in _tools]}")
supervisor_agent = Agent(
    model=model,
    name="supervisor_agent",
    system_prompt=_system_prompt,
    tools=_tools,
    callback_handler=None  # No custom callback handler - using direct tool invocation
)

logger.info("Supervisor Agent initialization complete")


@app.entrypoint
async def handler(payload: Dict[str, Any]):
    """
    Main request handler for AgentCore Runtime.
    
    This is the entry point for all HTTP POST requests to the Supervisor Agent.
    The handler implements deterministic routing based on request parameters:
    - question_id present → FAQ path (pre-configured queries)
    - question present → Non-FAQ path (natural language queries with full flow)
    
    REQUEST FORMATS SUPPORTED:
    --------------------------
    The handler supports multiple payload formats for compatibility:
    1. Direct format: {"question_id": "...", "question": "..."}
    2. AWS SDK wrapper: {"input": {"question_id": "...", "question": "..."}}
    3. String JSON: '{"question_id": "...", "question": "..."}'
    
    ROUTING LOGIC:
    --------------
    FAQ Path (question_id provided):
    - Calls fetch_faq_data tool to retrieve SQL from DynamoDB and execute on Redshift
    - Calls visualization_agent_tool with query results
    - Returns: {query, data, visualization}
    
    Non-FAQ Path (question provided):
    - Calls metadata_agent_tool to generate grounding payload
    - Calls query_exec_agent_tool with grounding payload
    - QueryExec agent generates SQL, validates, executes via Lambda
    - Calls visualization_agent_tool with query results
    - Returns: {query, data, visualization}
    
    ERROR HANDLING:
    --------------
    All errors are caught and returned as structured error responses with request_id
    for traceability. Errors are logged to CloudWatch with full context.
    
    Args:
        payload: Request payload dictionary or string containing:
            - question_id (optional): FAQ question identifier
            - question (optional): Natural language question
    
    Yields:
        Dict[str, Any]: Response dictionary with structure:
            - Success: {query: str, data: List[Dict], visualization: Dict}
            - Error: {query: None, data: [], error: str, ...}
        
        BedrockAgentCoreApp automatically handles JSON encoding of yielded dictionaries.
    """
    request_start = time.time()
    # Generate unique request ID for traceability across all log entries
    request_id = f"req-{int(request_start * 1000)}"
    
    try:
        logger.info(f"Request received: id={request_id}")
        
        # Handle string payload (JSON string format)
        if isinstance(payload, str):
            logger.debug(f"Parsing string payload: id={request_id}")
            payload = json.loads(payload)
        
        # Handle AWS SDK format: {"input": {...}} or direct format: {...}
        # AWS SDK may wrap the actual payload in an "input" field
        if isinstance(payload, dict) and "input" in payload:
            logger.debug(f"Extracting payload from SDK wrapper: id={request_id}")
            payload = payload["input"]
        
        # Extract request parameters for routing decision
        # question_id indicates FAQ path, question indicates non-FAQ path
        question_id = payload.get('question_id')
        question = payload.get('question')
        
        logger.info(f"Request parsed: id={request_id}, question_id={question_id}, has_question={bool(question)}")
        
        # Route based on input parameters
        # FAQ path takes precedence if question_id is provided
        if question_id:
            # FAQ Path - Pre-configured query execution flow
            # This path handles pre-validated SQL queries stored in DynamoDB
            # Flow: Supervisor → FAQ Lambda → DynamoDB (SQL template) → Redshift → Viz Agent → Response
            logger.info(f"Routing decision: FAQ path selected for question_id={question_id}, id={request_id}")
            
            # Step 1: Fetch FAQ data by invoking FAQ Lambda
            # The Lambda retrieves SQL template from DynamoDB and executes on Redshift
            faq_result = fetch_faq_data(question_id)
            
            # Check for errors in FAQ Lambda response
            if "error" in faq_result:
                logger.error(f"FAQ processing failed: id={request_id}, error={faq_result['error']}")
                result = {
                    "query": None,
                    "data": [],
                    "error": faq_result["error"]
                }
            else:
                # Extract SQL query and results from FAQ Lambda response
                sql_query = faq_result.get("sql_query", "")
                results = faq_result.get("results", [])
                row_count = len(results)
                query_length = len(sql_query)
                logger.info(f"FAQ processing succeeded: id={request_id}, rows={row_count}, query_length={query_length}")
                
                # Step 2: Generate visualization if we have data and visualization tool is available
                # Visualization agent generates Recharts-compatible charts, KPIs, and insights
                if results and visualization_agent_tool:
                    try:
                        logger.info(f"Generating visualization: id={request_id}, rows={row_count}")
                        viz_start = time.time()
                        
                        # Call visualization agent tool with SQL query and results
                        # The viz agent analyzes the data and generates Recharts-compatible visualizations
                        # Metadata includes question_id and source path for context
                        metadata = {"question_id": question_id, "source": "faq_path"}
                        viz_response_str = visualization_agent_tool(
                            sql_query=sql_query,
                            results=results,
                            metadata=metadata
                        )
                        
                        viz_duration = time.time() - viz_start
                        logger.info(f"Visualization generated: id={request_id}, duration={viz_duration:.2f}s")
                        
                        # Validate visualization agent response before parsing
                        # Response must be a JSON string for parsing
                        if not viz_response_str or not isinstance(viz_response_str, str):
                            logger.error(f"Visualization agent returned invalid response: type={type(viz_response_str)}, value={viz_response_str}")
                            raise ValueError(f"Visualization agent returned empty or invalid response: {type(viz_response_str)}")
                        
                        # Parse visualization response JSON
                        try:
                            viz_response = json.loads(viz_response_str)
                            
                            # Extract visualization object from response
                            # The viz agent returns: {query, result, visualization, agent_thinking}
                            # We extract visualization and query, but exclude agent_thinking from client response
                                                    viz_obj = viz_response.get("visualization", {}) or {}
                                                    
                                                    # Enrich visualization metadata with row counts
                                                    if isinstance(viz_obj, dict):
                                                        viz_metadata = viz_obj.setdefault("metadata", {})
                                                        viz_metadata.setdefault("total_rows", row_count)
                                                        viz_metadata.setdefault("visualization_rows", len(visualization_data))
                                                    
                                                    # Extract agent_thinking for CloudWatch logging only
                            # agent_thinking contains the agent's reasoning process but is not included
                            # in the JSON response to clients (only logged for analysis)
                            agent_thinking = viz_response.get("agent_thinking")
                            
                            # Build final response without agent_thinking field
                            # Client receives: {query, data, visualization}
                            result = {
                                "query": viz_response.get("query", sql_query),
                                                        "data": full_data,
                                "visualization": viz_obj
                            }
                            
                            # Log agent thinking content to CloudWatch for analysis and debugging
                            # Thinking content is truncated to 20,000 characters to avoid log overflow
                            if agent_thinking:
                                try:
                                    # Truncate very long thinking content to avoid CloudWatch log overflow
                                    # Full thinking is valuable for analysis but can be extremely long
                                    thinking_for_log = agent_thinking
                                    if len(agent_thinking) > 20000:
                                        thinking_for_log = agent_thinking[:20000] + "... [truncated]"
                                        logger.debug(f"Thinking content truncated for logging (original length: {len(agent_thinking)})")
                                    
                                    # Create structured log entry for CloudWatch
                                    # This enables easy filtering and analysis of agent reasoning patterns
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
                                    # Non-fatal logging error - continue with simplified log entry
                                    logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                                    # Log at least basic info even if full logging fails
                                    logger.info(f"SUPERVISOR_RECEIVED_THINKING (simplified): event=supervisor_received_thinking, request_id={request_id}, thinking_length={len(agent_thinking) if agent_thinking else 0}")
                                except Exception as log_error:
                                    # Catch-all for any other logging errors
                                    logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                            # Note: agent_thinking is logged to CloudWatch but NOT included in JSON response to client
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
            # Non-FAQ Path - Natural language query with complete execution flow
            # This path implements the full agent orchestration: Metadata → QueryExec → Lambda → Viz
            # Flow: Supervisor → Metadata Agent → Grounding Payload → QueryExec Agent → Lambda → Redshift → Viz Agent → Response
            logger.info(f"Routing decision: Non-FAQ path selected, id={request_id}, question='{question[:50]}...'")
            
            try:
                # Step 1: Validate metadata agent tool availability
                # Metadata agent is required for non-FAQ path to convert NL question to grounding payload
                if not metadata_agent_tool:
                    logger.error(f"Metadata agent tool not available: id={request_id}")
                    result = {
                        "query": None,
                        "data": [],
                        "grounding_payload": None,
                        "error": "Metadata agent tool not available"
                    }
                    total_duration = time.time() - request_start
                    logger.info(f"Request completed: id={request_id}, path=non-faq, duration={total_duration:.2f}s, status=error")
                    yield result
                    return
                
                # Step 1: Call metadata agent to convert natural language question to grounding payload
                # The metadata agent analyzes the question and discovers relevant tables/columns from schema
                # It loads metadata instructions from DynamoDB and combines with system prompt
                metadata_start = time.time()
                logger.info(f"Calling metadata agent tool: id={request_id}, question_length={len(question)}")
                
                # For MVP: use default instructions_type
                # Future: instructions_type will be role-based (e.g., "admin", "user") determined from JWT token
                instructions_type = "default"
                grounding_payload_json = metadata_agent_tool(question, instructions_type=instructions_type)
                
                metadata_duration = time.time() - metadata_start
                logger.info(f"Metadata agent responded: id={request_id}, duration={metadata_duration:.2f}s, payload_length={len(grounding_payload_json)}")
                
                # Parse grounding payload JSON response from metadata agent
                # Grounding payload structure: {tables, columns, joins, filters, group_by, aggregations, formulas, order_by, limit, having, question}
                try:
                    grounding_payload = json.loads(grounding_payload_json)
                    
                    # Check for errors in metadata agent response
                    # Metadata agent may return error if instructions not found or parsing fails
                    if "error" in grounding_payload:
                        logger.error(f"Metadata agent returned error: id={request_id}, error={grounding_payload['error']}")
                        result = {
                            "query": None,
                            "data": [],
                            "grounding_payload": grounding_payload,
                            "error": grounding_payload.get("error", "Unknown error from metadata agent")
                        }
                    else:
                        # Grounding payload generated successfully - proceed to QueryExec agent
                        logger.info(f"Grounding payload generated successfully: id={request_id}, tables={len(grounding_payload.get('tables', []))}, columns={len(grounding_payload.get('columns', []))}")
                        
                        # Step 2: Call QueryExec agent with grounding payload for SQL generation and execution
                        # QueryExec agent normalizes the grounding payload, generates SQL, validates, and executes
                        if query_exec_agent_tool:
                            try:
                                query_exec_start = time.time()
                                logger.info(f"Calling QueryExec agent: id={request_id}, grounding_tables={len(grounding_payload.get('tables', []))}")
                                
                                # Call QueryExec agent with grounding payload
                                # The QueryExec agent handles:
                                # 1. Normalization of grounding payload (Harsha's format → QueryExec internal format)
                                # 2. SQL generation from natural language using Claude 3 Sonnet
                                # 3. Hybrid authorization (Python rules + LLM semantic validation)
                                # 4. Query execution via shared Lambda function on Redshift
                                # Grounding payload is passed as dict - tool handles all parsing/normalization internally
                                query_exec_result_json = query_exec_agent_tool(
                                    user_question=question,
                                    grounding=grounding_payload  # Pass as dict - tool handles normalization internally
                                )
                                
                                query_exec_duration = time.time() - query_exec_start
                                logger.info(f"QueryExec agent responded: id={request_id}, duration={query_exec_duration:.2f}s, response_length={len(query_exec_result_json)}")
                                
                                # Parse QueryExec agent response JSON
                                # Response structure: {user_question, query, status, authorized, rows_returned, columns, data, visualization_data, ...}
                                try:
                                    query_exec_result = json.loads(query_exec_result_json)
                                    
                                    # Check query execution status
                                    # Status can be: SUCCESS, UNAUTHORIZED, FAILED, ERROR
                                    status = query_exec_result.get("status", "UNKNOWN")
                                    if status != "SUCCESS":
                                        # Query execution failed or was unauthorized
                                        # Extract error message from response (may be in error or authorization_message field)
                                        error_msg = query_exec_result.get("error") or query_exec_result.get("authorization_message", "Query execution failed")
                                        logger.error(f"QueryExec agent returned error: id={request_id}, status={status}, error={error_msg}")
                                        result = {
                                            "query": query_exec_result.get("query"),
                                            "data": [],
                                            "grounding_payload": grounding_payload,
                                            "error": error_msg,
                                            "status": status
                                        }
                                    else:
                                        # QueryExec succeeded - extract SQL query and results
                                        sql_query = query_exec_result.get("query", "")
                                        
                                        # Extract data arrays
                                        # full_data: Complete dataset for final client response
                                        # visualization_data: Truncated dataset (max 10 rows) for Viz Agent to avoid token limits
                                        # The Viz Agent receives truncated data but client gets full dataset
                                        full_data = query_exec_result.get("data", [])
                                        visualization_data = query_exec_result.get("visualization_data", full_data[:10] if len(full_data) > 10 else full_data)
                                        columns = query_exec_result.get("columns", [])
                                        row_count = len(full_data)
                                        
                                        logger.info(f"Query executed successfully: id={request_id}, rows={row_count}, query_length={len(sql_query)}, viz_data_rows={len(visualization_data)}")
                                        
                                        # Step 3: Call Viz agent with query results for visualization generation
                                        # Viz agent generates Recharts-compatible charts, KPIs, and insights
                                        # Only proceed if we have data and visualization tool is available
                                        if visualization_agent_tool and visualization_data:
                                            try:
                                                viz_start = time.time()
                                                logger.info(f"Generating visualization: id={request_id}, viz_rows={len(visualization_data)}, total_rows={row_count}")
                                                
                                                # Call visualization agent tool with SQL query and truncated results
                                                # Truncation to 15 rows prevents token limit issues when passing large datasets to Viz Agent
                                                # The Viz Agent receives visualization_data (truncated) but client gets full_data in final response
                                                metadata = {"source": "non_faq_path", "request_id": request_id}
                                                viz_response_str = visualization_agent_tool(
                                                    sql_query=sql_query,
                                                    results=visualization_data,  # Truncated data (max 15 rows) to avoid token limits
                                                    metadata=metadata
                                                )
                                                
                                                viz_duration = time.time() - viz_start
                                                logger.info(f"Visualization generated: id={request_id}, duration={viz_duration:.2f}s")
                                                
                                                # Validate visualization agent response before parsing
                                                # Response must be a valid JSON string
                                                if not viz_response_str or not isinstance(viz_response_str, str):
                                                    logger.error(f"Visualization agent returned invalid response: type={type(viz_response_str)}, value={viz_response_str}")
                                                    raise ValueError(f"Visualization agent returned empty or invalid response: {type(viz_response_str)}")
                                                
                                                # Parse visualization response JSON
                                                try:
                                                    viz_response = json.loads(viz_response_str)
                                                    
                                                    # Extract visualization object from response
                                                    # Viz agent returns: {query, result, visualization, agent_thinking}
                                                    # We extract visualization and query, exclude agent_thinking from client response
                                                    viz_obj = viz_response.get("visualization", {})
                                                    
                                                    # Extract agent_thinking for CloudWatch logging only
                                                    # agent_thinking contains reasoning but is not included in JSON response
                                                    agent_thinking = viz_response.get("agent_thinking")
                                                    
                                                    # Build final response without agent_thinking field
                                                    # Client receives: {query, data (full), visualization}
                                                    result = {
                                                        "query": viz_response.get("query", sql_query),
                                                        "data": full_data,  # Use full dataset in final response, not truncated visualization_data
                                                        "visualization": viz_obj
                                                    }
                                                    
                                                    # Log agent thinking content to CloudWatch for analysis
                                                    # Thinking content is truncated to 20,000 characters to avoid log overflow
                                                    if agent_thinking:
                                                        try:
                                                            # Truncate very long thinking content to avoid CloudWatch log overflow
                                                            # Full thinking is valuable for analysis but can be extremely long
                                                            thinking_for_log = agent_thinking
                                                            if len(agent_thinking) > 20000:
                                                                thinking_for_log = agent_thinking[:20000] + "... [truncated]"
                                                                logger.debug(f"Thinking content truncated for logging (original length: {len(agent_thinking)})")
                                                            
                                                            # Create structured log entry for CloudWatch analysis
                                                            # This enables easy filtering and analysis of agent reasoning patterns
                                                            thinking_log_entry = {
                                                                "event_type": "supervisor_received_thinking",
                                                                "timestamp": time.time(),
                                                                "request_id": request_id,
                                                                "question": question[:100] if question else None,
                                                                "thinking": thinking_for_log,
                                                                "thinking_length": len(agent_thinking)
                                                            }
                                                            logger.info(f"SUPERVISOR_RECEIVED_THINKING: {json.dumps(thinking_log_entry, default=str, ensure_ascii=False)}")
                                                        except (json.JSONEncodeError, TypeError, UnicodeEncodeError) as log_error:
                                                            # Non-fatal logging error - continue with simplified log entry
                                                            logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                                                            logger.info(f"SUPERVISOR_RECEIVED_THINKING (simplified): event=supervisor_received_thinking, request_id={request_id}, thinking_length={len(agent_thinking) if agent_thinking else 0}")
                                                        except Exception as log_error:
                                                            # Catch-all for any other logging errors
                                                            logger.warning(f"Failed to log thinking (non-fatal): {str(log_error)}")
                                                    # Note: agent_thinking is logged to CloudWatch but NOT included in JSON response to client
                                                        
                                                except (json.JSONDecodeError, ValueError, TypeError) as e:
                                                    logger.error(f"Failed to parse visualization response: id={request_id}, error={str(e)}, response_type={type(viz_response_str)}, response_preview={str(viz_response_str)[:200] if viz_response_str else 'None'}")
                                                    # Fallback to basic response without visualization
                                                    result = {
                                                        "query": sql_query,
                                                        "data": full_data  # Use full data in fallback response
                                                    }
                                                    
                                            except Exception as e:
                                                logger.error(f"Visualization generation failed: id={request_id}, error={str(e)}", exc_info=True)
                                                # Fallback to basic response without visualization
                                                result = {
                                                    "query": sql_query,
                                                    "data": full_data  # Use full data in fallback response
                                                }
                                        else:
                                            # No data or visualization tool not available - return query results only
                                            if not full_data:
                                                logger.warning(f"No results returned from query: id={request_id}")
                                            if not visualization_agent_tool:
                                                logger.warning(f"Visualization tool not available: id={request_id}")
                                            
                                            result = {
                                                "query": sql_query,
                                                "data": full_data,  # Use full data in response
                                                "columns": columns
                                            }
                                        
                                except json.JSONDecodeError as e:
                                    logger.error(f"Failed to parse QueryExec response JSON: id={request_id}, error={str(e)}")
                                    result = {
                                        "query": None,
                                        "data": [],
                                        "grounding_payload": grounding_payload,
                                        "error": f"Failed to parse QueryExec response: {str(e)}",
                                        "raw_response": query_exec_result_json[:500] if len(query_exec_result_json) > 500 else query_exec_result_json
                                    }
                                    
                            except Exception as e:
                                # QueryExec agent invocation failed (exception during tool call)
                                # Fallback: return grounding payload only for backward compatibility
                                # This matches Harsha's original behavior where only grounding payload was returned
                                logger.error(f"QueryExec agent invocation failed: id={request_id}, error={str(e)}", exc_info=True)
                                result = {
                                    "query": None,
                                    "data": [],
                                    "grounding_payload": grounding_payload,
                                    "message": "Grounding payload generated successfully. Query execution failed - returning grounding payload only.",
                                    "error": f"QueryExec agent failed: {str(e)}"
                                }
                        else:
                            # QueryExec agent tool not available (not imported or failed to initialize)
                            # Fallback: return grounding payload only (Harsha's original behavior)
                            # This allows the system to work in degraded mode where only metadata grounding is available
                            logger.warning(f"QueryExec agent tool not available: id={request_id}, returning grounding payload only")
                            result = {
                                "query": None,
                                "data": [],
                                "grounding_payload": grounding_payload,
                                "message": "Grounding payload generated successfully. Query execution will be handled separately."
                            }
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse grounding payload JSON: id={request_id}, error={str(e)}")
                    result = {
                        "query": None,
                        "data": [],
                        "grounding_payload": None,
                        "error": f"Failed to parse grounding payload: {str(e)}",
                        "raw_payload": grounding_payload_json[:500] if len(grounding_payload_json) > 500 else grounding_payload_json
                    }
                
            except Exception as e:
                logger.error(f"Metadata agent invocation failed: id={request_id}, error={str(e)}", exc_info=True)
                result = {
                    "query": None,
                    "data": [],
                    "grounding_payload": None,
                    "error": f"Metadata agent failed: {str(e)}"
                }
            
            total_duration = time.time() - request_start
            logger.info(f"Request completed: id={request_id}, path=non-faq, duration={total_duration:.2f}s")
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

