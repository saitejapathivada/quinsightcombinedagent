"""
FAQ Lambda Handler - Executes FAQ queries on Redshift.

This Lambda function:
1. Receives question_id from Supervisor Agent (via tool invocation)
2. Retrieves SQL template from DynamoDB
3. Executes SQL query on Redshift Serverless
4. Returns query results (no visualization)

Architecture:
    Supervisor Agent → Lambda (tool) → DynamoDB (SQL template)
                                    → Redshift (execute query)
                                    → Return results

Expected input (from Supervisor Agent):
    {
        "question_id": "faq_001"
    }

Returns:
    {
        "query": "SELECT ...",
        "result": [{...}]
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

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("DYNAMODB_TABLE", "quinstreet_FAQ")
REDSHIFT_WORKGROUP = os.getenv("REDSHIFT_WORKGROUP", "quinstreet-redshift-serverless-workgroup")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "dev")

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)


def lambda_handler(event, context):
    """
    Main Lambda handler for FAQ queries.
    
    Process:
        1. Extract question_id from event
        2. Fetch SQL template from DynamoDB
        3. Execute SQL on Redshift Data API
        4. Return query and results
    
    Args:
        event: Lambda event (direct invocation from Supervisor Agent)
        context: Lambda context object
        
    Returns:
        Dictionary with "query" and "result" keys
    """
    logger.info("FAQ Lambda invoked: %s", json.dumps(event))

    question_id = _extract_question_id(event)
    if not question_id:
        logger.warning("Missing question_id in request")
        return {"error": "Missing question_id"}

    logger.info("Resolved question_id=%s", question_id)

    try:
        # Step 1: Fetch SQL template from DynamoDB
        sql_query = _get_sql_query(question_id)
        if not sql_query:
            logger.warning("No SQL found in DynamoDB for question_id=%s", question_id)
            return {"error": "Question not found"}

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
            return {"query": sql_query, "result": []}

        logger.info(
            "Redshift returned %s rows for question_id=%s",
            len(rows),
            question_id,
        )
        
        # Return only query and results (no visualization)
        return {
            "query": sql_query,
            "result": rows
        }

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Error handling question_id=%s", question_id)
        return {"error": str(exc)}


def _extract_question_id(event):
    """
    Extract question_id from event.
    Checks: direct event (Lambda-to-Lambda invocation from Supervisor Agent).
    """
    if not isinstance(event, dict):
        return None
    
    # Direct event (for Lambda-to-Lambda invocation from Supervisor Agent)
    if "question_id" in event:
        return event.get("question_id")
    
    # Fallback: check if it's a string JSON
    if isinstance(event, str):
        try:
            event = json.loads(event)
            return event.get("question_id")
        except:
            return None
    
    return None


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


