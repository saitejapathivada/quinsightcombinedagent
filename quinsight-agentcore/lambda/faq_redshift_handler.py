"""
FAQ Lambda Handler - Executes FAQ queries and generates visualizations.

This Lambda function:
1. Receives question_id from API Gateway
2. Retrieves SQL template from DynamoDB
3. Executes SQL query on Redshift Serverless
4. Invokes Viz Agent via Bedrock AgentCore API
5. Returns query results with Claude-generated visualizations

Architecture:
    API Gateway → Lambda → DynamoDB (SQL template)
                         → Redshift (execute query)
                         → Bedrock AgentCore API (generate visualization)
                         → Return combined response

Expected API Gateway event:
    GET /faq/{question_id}

Returns:
    {
        "query": "SELECT ...",
        "result": [{...}],
        "visualization": {
            "status": "complete",
            "kpis": [...],
            "visualization": {...},
            "insights": {...}
        }
    }
"""

import os
import time
import json
import logging

import boto3

# AWS clients
_dynamodb = boto3.resource("dynamodb", region_name="us-west-2")
_redshift_data = boto3.client("redshift-data", region_name="us-west-2")
# Note: Using bedrock-agent-runtime client (standard agents) 
# AgentCore may need different client or updated boto3
_bedrock_agent_runtime = boto3.client("bedrock-agent-runtime", region_name="us-west-2")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("DYNAMODB_TABLE", "quinstreet_FAQ")
REDSHIFT_WORKGROUP = os.getenv("REDSHIFT_WORKGROUP", "quinstreet-redshift-serverless-workgroup")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "dev")
VIZ_AGENT_RUNTIME_ID = os.getenv("VIZ_AGENT_RUNTIME_ID", "")  # Set by CDK

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)

logger.info(f"Configuration: VIZ_AGENT_RUNTIME_ID={VIZ_AGENT_RUNTIME_ID}")


def lambda_handler(event, context):
    """
    Main Lambda handler for FAQ queries with visualization generation.
    
    Process:
        1. Extract question_id from API Gateway event
        2. Fetch SQL template from DynamoDB
        3. Execute SQL on Redshift Data API
        4. Invoke Viz Agent via Bedrock AgentCore
        5. Return combined results + visualization
    
    Args:
        event: API Gateway proxy event
        context: Lambda context object
        
    Returns:
        API Gateway response with statusCode, headers, and body
    """
    logger.info("API request received: %s", json.dumps(event))

    question_id = _extract_question_id(event)
    if not question_id:
        logger.warning("Missing question_id in request")
        return _response(400, {"error": "Missing question_id"})

    logger.info("Resolved question_id=%s", question_id)

    try:
        # Step 1: Fetch SQL template from DynamoDB
        sql_query = _get_sql_query(question_id)
        if not sql_query:
            logger.warning("No SQL found in DynamoDB for question_id=%s", question_id)
            return _response(404, {"error": "Question not found"})

        logger.info(
            "Fetched SQL from DynamoDB for question_id=%s:\n%s",
            question_id,
            sql_query,
        )
        
        # Step 2: Execute SQL on Redshift
        logger.info("Invoking Redshift Data API for question_id=%s", question_id)
        rows = _run_redshift_query(sql_query)
        
        if not rows:
            logger.info(
                "Redshift returned no rows for question_id=%s",
                question_id,
            )
            return _response(200, {"query": sql_query, "result": []})

        logger.info(
            "Redshift returned %s rows for question_id=%s",
            len(rows),
            question_id,
        )
        
        # Step 3: Generate visualization via Bedrock AgentCore
        logger.info("Invoking Viz Agent via Bedrock AgentCore for question_id=%s", question_id)
        try:
            visualization = _invoke_viz_agent_via_agentcore_api(
                question_id=question_id,
                sql_query=sql_query,
                rows=rows
            )
            logger.info("Visualization generated successfully via AgentCore for question_id=%s", question_id)
        except Exception as viz_error:
            logger.exception("Error invoking viz agent for question_id=%s", question_id)
            visualization = {
                "status": "error",
                "error": str(viz_error),
                "data": {"columns": list(rows[0].keys()) if rows else [], "rows": rows}
            }
        
        return _response(200, {
            "query": sql_query,
            "result": rows,
            "visualization": visualization
        })

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Error handling question_id=%s", question_id)
        return _response(500, {"error": str(exc)})


def _extract_question_id(event):
    """
    Extract question_id from event.
    Checks: direct event, path parameters, and query string parameters.
    """
    if not isinstance(event, dict):
        return None
    
    # Check direct event (for Lambda-to-Lambda invocation)
    if "question_id" in event:
        return event.get("question_id")
    
    # Check path parameters (for API Gateway)
    path_params = event.get("pathParameters") or {}
    if "question_id" in path_params:
        return path_params.get("question_id")
    
    # Check query string parameters (for API Gateway)
    query_params = event.get("queryStringParameters") or {}
    return query_params.get("question_id")


def _get_sql_query(question_id):
    """
    Retrieve SQL query template from DynamoDB.
    
    Args:
        question_id: The FAQ question identifier
        
    Returns:
        SQL query string or None if not found
    """
    response = _faq_table.get_item(Key={"question_id": str(question_id)})
    item = response.get("Item")
    return item.get("sql_query") if item else None


def _run_redshift_query(sql):
    """
    Execute SQL query on Redshift Serverless using Data API.
    
    Handles:
        - Async query execution with polling
        - Pagination of large result sets
        - Type conversion from Redshift Data API format to Python dicts
    
    Args:
        sql: SQL query string to execute
        
    Returns:
        List of dictionaries representing result rows
        
    Raises:
        RuntimeError: If query fails or is aborted
    """
    # Start async query execution
    response = _redshift_data.execute_statement(
        WorkgroupName=REDSHIFT_WORKGROUP,
        Database=REDSHIFT_DATABASE,
        Sql=sql,
    )
    statement_id = response["Id"]

    # Poll until query completes
    while True:
        status_resp = _redshift_data.describe_statement(Id=statement_id)
        status = status_resp["Status"]
        if status == "FINISHED":
            break
        if status in ("FAILED", "ABORTED"):
            raise RuntimeError(status_resp.get("Error", f"Query {status}"))
        time.sleep(2)

    # Fetch results with pagination support
    rows = []
    columns = None
    next_token = None

    while True:
        result = (
            _redshift_data.get_statement_result(Id=statement_id, NextToken=next_token)
            if next_token
            else _redshift_data.get_statement_result(Id=statement_id)
        )

        if columns is None:
            columns = [col["name"] for col in result["ColumnMetadata"]]

        records = result.get("Records", [])
        rows.extend(_records_to_dicts(records, columns))

        next_token = result.get("NextToken")
        if not next_token:
            break

    return rows


def _field_value(field):
    """
    Extract value from Redshift Data API field object.
    
    Redshift Data API returns values in typed format:
        {"stringValue": "foo"} or {"longValue": 123} etc.
    """
    for key in ("stringValue", "longValue", "doubleValue", "booleanValue"):
        if key in field:
            return field[key]
    if field.get("isNull"):
        return None
    return None


def _records_to_dicts(records, columns):
    """
    Convert Redshift Data API records to Python dictionaries.
    
    Args:
        records: List of record arrays from Redshift
        columns: List of column names
        
    Returns:
        List of dictionaries with column names as keys
    """
    return [
        dict(zip(columns, [_field_value(field) for field in record]))
        for record in records
    ]


def _invoke_viz_agent_via_agentcore_api(
    question_id: str,
    sql_query: str,
    rows: list
) -> dict:
    """
    Invoke Visualization Agent via Bedrock AgentCore Runtime.
    
    Uses official AWS boto3 client method per AWS Support guidance.
    This is the correct method as of AgentCore GA (October 2025).
    
    Method: boto3.client('bedrock-agentcore').invoke_agent_runtime()
    
    Authentication:
        - Lambda execution role credentials (automatic)
        - No manual SigV4 signing needed (boto3 handles it)
    
    IAM Required:
        - bedrock-agentcore:InvokeAgentRuntime
    
    Configuration:
        - Runtime ID from environment variable (CDK sets this)
        - Region from Lambda environment (automatic)
        - Account ID from STS (automatic)
        - All values dynamic, no hardcoding
    
    Args:
        question_id: FAQ question ID
        sql_query: SQL query that was executed
        rows: Query results from Redshift
        
    Returns:
        Visualization specification generated by Claude in AgentCore container
        
    Raises:
        ValueError: If VIZ_AGENT_RUNTIME_ID not configured
        Exception: If invocation fails
    """
    if not VIZ_AGENT_RUNTIME_ID:
        raise ValueError("VIZ_AGENT_RUNTIME_ID not configured. Runtime must be deployed.")
    
    import time
    
    # Prepare request payload for viz agent
    viz_request = {
        "action": "generate_visualization",
        "question_id": question_id,
        "sql_query": sql_query,
        "result": rows,
        "metadata": {
            "source": "faq_path_agentcore",
            "row_count": len(rows),
            "columns": list(rows[0].keys()) if rows else []
        }
    }
    
    # Get AWS context (automatic - no hardcoding)
    region = os.environ.get('AWS_REGION', 'us-west-2')
    account_id = boto3.client('sts').get_caller_identity()['Account']
    
    # Build full runtime ARN (required by API - per AWS Support)
    runtime_arn = f"arn:aws:bedrock-agentcore:{region}:{account_id}:runtime/{VIZ_AGENT_RUNTIME_ID}"
    
    # Generate unique session ID (required per AWS Support)
    # Must be at least 33 characters (AWS validation requirement)
    import uuid
    runtime_session_id = f"faq-{question_id}-{int(time.time())}-{str(uuid.uuid4())}"
    
    # Encode payload as binary (required per AWS Support)
    payload = json.dumps(viz_request).encode('utf-8')
    
    logger.info(f"Invoking AgentCore Runtime via boto3 client")
    logger.info(f"Runtime ARN: {runtime_arn}")
    logger.info(f"Session ID: {runtime_session_id}")
    logger.info(f"Request: question_id={question_id}, rows={len(rows)}")
    
    try:
        # Create bedrock-agentcore client (per AWS Support guidance)
        agent_core_client = boto3.client('bedrock-agentcore', region_name=region)
        
        # Invoke agent runtime using correct method (per AWS Support)
        response = agent_core_client.invoke_agent_runtime(
            agentRuntimeArn=runtime_arn,
            runtimeSessionId=runtime_session_id,
            payload=payload
        )
        
        logger.info(f"AgentCore response received: {response.keys()}")
        logger.info(f"Content type: {response.get('contentType', 'unknown')}")
        
        # Process streaming response (per AWS Documentation)
        # Reference: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html
        content_type = response.get('contentType', '')
        
        if "text/event-stream" in content_type:
            # Handle streaming response (per AWS docs)
            logger.info("Processing text/event-stream response")
            content = []
            for line in response["response"].iter_lines(chunk_size=10):
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        line = line[6:]
                    logger.debug(f"Stream line: {line[:100]}")
                    content.append(line)
            
            # Combine and parse
            full_response = "\n".join(content)
            logger.info(f"Received {len(content)} lines from stream")
            
            if full_response:
                viz_output = json.loads(full_response)
                logger.info("✅ Visualization generated successfully by Claude via AgentCore")
                return viz_output
            else:
                logger.error("Empty streaming response from AgentCore")
                raise Exception("Empty response from AgentCore runtime")
                
        elif content_type == "application/json":
            # Handle standard JSON response (per AWS docs)
            logger.info("Processing application/json response")
            content = []
            for chunk in response.get("response", []):
                content.append(chunk.decode('utf-8'))
            
            full_response = ''.join(content)
            logger.info(f"Received JSON response: {len(full_response)} bytes")
            
            if full_response:
                viz_output = json.loads(full_response)
                logger.info("✅ Visualization generated successfully by Claude via AgentCore")
                return viz_output
            else:
                logger.error("Empty JSON response from AgentCore")
                raise Exception("Empty response from AgentCore runtime")
        else:
            logger.error(f"Unexpected content type: {content_type}")
            logger.error(f"Response keys: {response.keys()}")
            logger.error(f"Full response: {str(response)[:500]}")
            raise Exception(f"Unexpected content type from AgentCore: {content_type}")
            
    except Exception as e:
        logger.exception(f"Failed to invoke AgentCore runtime: {str(e)}")
        logger.error(f"Exception type: {type(e).__name__}")
        raise


def _response(status, body):
    """
    Create API Gateway response with CORS headers.
    
    Args:
        status: HTTP status code
        body: Response body as dictionary
        
    Returns:
        API Gateway response format
    """
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Max-Age": "86400"
        },
        "body": json.dumps(body),
    }
