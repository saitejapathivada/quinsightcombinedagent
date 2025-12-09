"""
FAQ Lambda Handler - Executes FAQ queries on Redshift.

This Lambda function:
1. Receives question_id from Supervisor Agent (via tool invocation)
2. Retrieves SQL template from DynamoDB
3. Executes SQL query on Redshift provisioned cluster (via direct connection)
4. Returns query results (no visualization)

Architecture:
    Supervisor Agent → Lambda (tool) → DynamoDB (SQL template)
                                    → Redshift (execute query via redshift_connector)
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
import json
import logging
import time

import boto3

# Import shared Redshift module for consistent database access
try:
    from shared.redshift import execute_query
except ImportError:
    # Fallback for Lambda deployment environment
    import sys
    from pathlib import Path
    # Add quinsight-agentcore to path if needed
    if 'quinsight-agentcore' not in str(Path(__file__).parent):
        sys.path.insert(0, str(Path(__file__).parent.parent))
    from shared.redshift import execute_query

# AWS clients
_dynamodb = boto3.resource("dynamodb", region_name="us-west-2")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("DYNAMODB_TABLE", "quinstreet_FAQ")
# Note: Redshift connection details are now loaded by shared.redshift module

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)


def lambda_handler(event, context):
    """
    Main Lambda handler for FAQ queries.
    
    Process:
        1. Extract question_id from event
        2. Fetch SQL template from DynamoDB
        3. Execute SQL on Redshift provisioned cluster (direct connection)
        4. Return query and results
    
    Args:
        event: Lambda event (direct invocation from Supervisor Agent)
        context: Lambda context object
        
    Returns:
        Dictionary with "query" and "result" keys
    """
    # Track overall execution time
    lambda_start = time.time()
    component_times = {}
    
    logger.info("[PERF] FAQ Lambda invoked: %s", json.dumps(event))

    question_id = _extract_question_id(event)
    if not question_id:
        logger.warning("Missing question_id in request")
        return {"error": "Missing question_id"}

    logger.info("[PERF] Resolved question_id=%s", question_id)

    try:
        # Step 1: Fetch SQL template from DynamoDB
        dynamodb_start = time.time()
        sql_query = _get_sql_query(question_id)
        component_times["dynamodb_fetch"] = time.time() - dynamodb_start
        
        if not sql_query:
            logger.warning("No SQL found in DynamoDB for question_id=%s", question_id)
            return {"error": "Question not found"}

        logger.info(
            "[PERF] Fetched SQL from DynamoDB - question_id=%s, dynamodb_time=%.3fs, sql_length=%d",
            question_id, component_times["dynamodb_fetch"], len(sql_query)
        )
        
        # Step 2: Execute SQL on Redshift using shared module
        redshift_start = time.time()
        logger.info("[PERF] Executing SQL on Redshift for question_id=%s", question_id)
        rows = execute_query(sql_query)
        component_times["redshift_execution"] = time.time() - redshift_start
        
        if not rows:
            total_time = time.time() - lambda_start
            logger.info(
                "[PERF] Redshift returned no rows - question_id=%s, redshift_time=%.3fs, total_time=%.3fs",
                question_id, component_times["redshift_execution"], total_time
            )
            return {"query": sql_query, "result": []}

        total_time = time.time() - lambda_start
        logger.info(
            "[PERF] FAQ Lambda complete - question_id=%s, rows=%d, dynamodb_time=%.3fs, "
            "redshift_time=%.3fs, total_time=%.3fs",
            question_id, len(rows), component_times["dynamodb_fetch"],
            component_times["redshift_execution"], total_time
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




