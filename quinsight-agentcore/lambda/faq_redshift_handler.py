"""
Single Lambda that:
1. Reads SQL template from DynamoDB using question_id
2. Executes the SQL against Redshift Serverless (Data API)
3. Returns the query result rows

Expected event (API Gateway proxy style):
{
  "body": "{\"question_id\": \"123\"}"
}
"""

import os
import time
import json
import logging

import boto3

# AWS clients
_dynamodb = boto3.resource("dynamodb")
_redshift_data = boto3.client("redshift-data")
_bedrock_agent_runtime = boto3.client("bedrock-agent-runtime", region_name="us-west-2")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("FAQ_TABLE", "quinstreet_query_cache")
REDSHIFT_WORKGROUP = os.getenv("REDSHIFT_WORKGROUP", "quinstreet-redshift-serverless-workgroup")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "dev")
VIZ_AGENT_ENDPOINT_ID = os.getenv("VIZ_AGENT_ENDPOINT_ID", "")  # Set by CDK

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)


def lambda_handler(event, context):
    logger.info("API request received: %s", json.dumps(event))

    question_id = _extract_question_id(event)
    if not question_id:
        logger.warning("Missing question_id in request")
        return _response(400, {"error": "Missing question_id"})

    logger.info("Resolved question_id=%s", question_id)

    try:
        sql_query = _get_sql_query(question_id)
        if not sql_query:
            logger.warning("No SQL found in DynamoDB for question_id=%s", question_id)
            return _response(404, {"error": "Question not found"})

        logger.info(
            "Fetched SQL from DynamoDB for question_id=%s:\n%s",
            question_id,
            sql_query,
        )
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
        
        # Generate visualization via AgentCore
        logger.info("Invoking Viz Agent via AgentCore for question_id=%s", question_id)
        try:
            visualization = _invoke_viz_agent_agentcore(
                question_id=question_id,
                sql_query=sql_query,
                rows=rows
            )
            logger.info("Visualization generated successfully via AgentCore for question_id=%s", question_id)
        except Exception as viz_error:
            logger.exception("Error invoking viz agent for question_id=%s", question_id)
            # Fallback: Return data without visualization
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
    if not isinstance(event, dict):
        return None
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    return path_params.get("question_id") or query_params.get("question_id")


def _get_sql_query(question_id):
    response = _faq_table.get_item(Key={"question_id": str(question_id)})
    item = response.get("Item")
    return item.get("sql_query") if item else None


def _run_redshift_query(sql):
    response = _redshift_data.execute_statement(
        WorkgroupName=REDSHIFT_WORKGROUP,
        Database=REDSHIFT_DATABASE,
        Sql=sql,
    )
    statement_id = response["Id"]

    while True:
        status_resp = _redshift_data.describe_statement(Id=statement_id)
        status = status_resp["Status"]
        if status == "FINISHED":
            break
        if status in ("FAILED", "ABORTED"):
            raise RuntimeError(status_resp.get("Error", f"Query {status}"))
        time.sleep(2)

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
    for key in ("stringValue", "longValue", "doubleValue", "booleanValue"):
        if key in field:
            return field[key]
    if field.get("isNull"):
        return None
    return None


def _records_to_dicts(records, columns):
    return [
        dict(zip(columns, [_field_value(field) for field in record]))
        for record in records
    ]


def _invoke_viz_agent_agentcore(
    question_id: str,
    sql_query: str,
    rows: list
) -> dict:
    """
    Invoke Visualization Agent via Bedrock AgentCore.
    
    Args:
        question_id: FAQ question ID
        sql_query: SQL query that was executed
        rows: Query results from Redshift
        
    Returns:
        Visualization specification from viz agent
    """
    if not VIZ_AGENT_ENDPOINT_ID:
        logger.warning("VIZ_AGENT_ENDPOINT_ID not configured, skipping visualization")
        return {
            "status": "skipped",
            "message": "Visualization agent not configured"
        }
    
    # Prepare request for viz agent
    viz_request = {
        "action": "generate_visualization",
        "question_id": question_id,
        "sql_query": sql_query,
        "result": rows,
        "metadata": {
            "source": "faq_path",
            "row_count": len(rows),
            "columns": list(rows[0].keys()) if rows else []
        }
    }
    
    logger.info("Calling AgentCore runtime: %s", VIZ_AGENT_ENDPOINT_ID)
    
    # Invoke AgentCore runtime using invoke_agent with runtime ID
    # For BedrockAgentCore Runtimes, use runtime ID as agentId and DRAFT as alias
    response = _bedrock_agent_runtime.invoke_agent(
        agentId=VIZ_AGENT_ENDPOINT_ID,  # Runtime ID (e.g., viz_runtime-8zM1ns8v0c)
        agentAliasId="DRAFT",  # Use DRAFT alias for runtime endpoints
        sessionId=f"faq-session-{question_id}",
        inputText=json.dumps(viz_request),
        enableTrace=False,
        endSession=False
    )
    
    # Parse AgentCore streaming response
    result_text = ""
    if "completion" in response:
        for event in response["completion"]:
            if "chunk" in event:
                chunk = event["chunk"]
                if "bytes" in chunk:
                    result_text += chunk["bytes"].decode("utf-8")
    
    # Parse visualization spec from response
    try:
        viz_output = json.loads(result_text)
        return viz_output
    except json.JSONDecodeError:
        logger.error("Failed to parse viz agent response as JSON: %s", result_text[:500])
        return {
            "status": "error",
            "error": "Failed to parse visualization response",
            "raw_response": result_text[:1000]
        }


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
