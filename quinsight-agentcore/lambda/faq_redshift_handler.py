"""
FAQ Lambda Handler - Executes FAQ queries and Saved Queries on Redshift.

This Lambda function:
1. Receives question_id from Supervisor Agent (via tool invocation)
2. Routes based on question_id format:
   - If question_id starts with "faq_": Retrieves SQL from FAQ DynamoDB table
   - If question_id starts with "saved_": Retrieves SQL from Saved Queries DynamoDB table (requires user_id and business_unit)
3. Executes SQL query on Redshift provisioned cluster (via direct connection)
4. Returns query results (no visualization)

Architecture:
    Supervisor Agent → Lambda (tool) → DynamoDB (SQL template)
                                    → Redshift (execute query via redshift_connector)
                                    → Return results

Expected input (from Supervisor Agent):
    FAQ: {
        "question_id": "faq_001"
    }
    
    Saved Query: {
        "question_id": "saved_uuid-here",
        "user_id": "user-123",
        "business_unit": "Credit"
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
from botocore.exceptions import ClientError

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
SAVED_QUERIES_TABLE_NAME = os.getenv("SAVED_QUERIES_TABLE_NAME", "quinstreet_saved_queries_V2")
# Note: Redshift connection details are now loaded by shared.redshift module

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)
_saved_queries_table = _dynamodb.Table(SAVED_QUERIES_TABLE_NAME) if SAVED_QUERIES_TABLE_NAME else None


def lambda_handler(event, context):
    """
    Main Lambda handler for FAQ queries and Saved Queries.
    
    Routing logic:
    - If question_id starts with "faq_": Route to FAQ table
    - If question_id starts with "saved_": Route to Saved Queries table (requires user_id and business_unit)
    
    Process:
        1. Extract question_id from event
        2. Determine routing based on question_id format
        3. Fetch SQL from appropriate DynamoDB table
        4. Execute SQL on Redshift provisioned cluster (direct connection)
        5. Return query and results
    
    Args:
        event: Lambda event (direct invocation from Supervisor Agent)
        context: Lambda context object
        
    Returns:
        Dictionary with "query" and "result" keys
    """
    # Track overall execution time
    lambda_start = time.time()
    component_times = {}
    
    logger.info("[PERF] FAQ/Saved Query Lambda invoked: %s", json.dumps(event))

    question_id = _extract_question_id(event)
    if not question_id:
        logger.warning("Missing question_id in request")
        return {"error": "Missing question_id"}

    logger.info("[PERF] Resolved question_id=%s", question_id)

    try:
        # Determine routing based on question_id format
        is_faq_query = question_id.startswith("faq_")
        is_saved_query = question_id.startswith("saved_")
        
        if is_faq_query:
            # Route to FAQ table
            logger.info("[PERF] Routing to FAQ table - question_id=%s", question_id)
            dynamodb_start = time.time()
            sql_query = _get_sql_query_from_faq(question_id)
            component_times["dynamodb_fetch"] = time.time() - dynamodb_start
            
            if not sql_query:
                logger.warning("FAQ question not found - question_id=%s", question_id)
                return {"error": "FAQ question not found"}
                
        elif is_saved_query:
            # Route to Saved Queries table
            # Strip "saved_" prefix to get actual UUID stored in DynamoDB
            actual_question_id = question_id[6:]  # Remove "saved_" prefix (6 characters)
            
            user_id = event.get("user_id")
            business_unit = event.get("business_unit")
            
            if not user_id or not business_unit:
                logger.warning("Saved query requires user_id and business_unit - question_id=%s", question_id)
                return {"error": "Saved query requires user_id and business_unit"}
            
            logger.info("[PERF] Routing to Saved Queries table - question_id=%s (actual_id=%s), user_id=%s, business_unit=%s", 
                       question_id, actual_question_id, user_id, business_unit)
            dynamodb_start = time.time()
            sql_query = _get_sql_query_from_saved_queries(actual_question_id, user_id, business_unit)
            component_times["dynamodb_fetch"] = time.time() - dynamodb_start
            
            if not sql_query:
                logger.warning("Saved query not found or access denied - question_id=%s, user_id=%s, business_unit=%s", 
                             question_id, user_id, business_unit)
                return {"error": "Saved query not found or access denied"}
        else:
            # Invalid format
            logger.warning("Invalid question_id format - question_id=%s", question_id)
            return {"error": f"Invalid question_id format: {question_id}. Must start with 'faq_' or 'saved_'"}
        
        logger.info(
            "[PERF] Fetched SQL from DynamoDB - question_id=%s, dynamodb_time=%.3fs, sql_length=%d",
            question_id, component_times["dynamodb_fetch"], len(sql_query)
        )
        
        # Execute SQL on Redshift using shared module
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
            "[PERF] FAQ/Saved Query Lambda complete - question_id=%s, rows=%d, dynamodb_time=%.3fs, "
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


def _get_sql_query_from_faq(question_id):
    """
    Retrieve SQL query template from FAQ DynamoDB table.
    
    Args:
        question_id: The FAQ question identifier (must start with "faq_")
        
    Returns:
        SQL query string or None if not found
    """
    try:
        response = _faq_table.get_item(Key={"question_id": str(question_id)})
        item = response.get("Item")
        return item.get("sql_query") if item else None
    except ClientError as exc:
        logger.error("Error fetching from FAQ table: %s", str(exc))
        return None


def _get_sql_query_from_saved_queries(question_id: str, user_id: str, business_unit: str):
    """
    Retrieve SQL query from Saved Queries DynamoDB table.
    
    Validates that:
    1. The query exists
    2. The query belongs to the user
    3. The query's business_unit matches the requested business_unit
    
    Args:
        question_id: The saved query identifier (UUID format, without "saved_" prefix)
        user_id: User ID who owns the saved query
        business_unit: Business unit to validate access against
        
    Returns:
        SQL query string or None if not found or access denied
    """
    if not _saved_queries_table:
        logger.warning("Saved queries table not configured")
        return None
    
    try:
        response = _saved_queries_table.get_item(
            Key={
                "user_id": user_id,
                "question_id": question_id
            }
        )
        
        if "Item" not in response:
            logger.warning("Saved query not found - user_id=%s, question_id=%s", user_id, question_id)
            return None
        
        item = response["Item"]
        
        # Validate business_unit matches
        item_business_unit = item.get("business_unit")
        if item_business_unit != business_unit:
            logger.warning(
                "Business unit mismatch - user_id=%s, question_id=%s, expected=%s, found=%s",
                user_id, question_id, business_unit, item_business_unit
            )
            return None
        
        # Extract SQL query
        sql_query = item.get("sql_query")
        if not sql_query:
            logger.warning("SQL query not found in saved query - user_id=%s, question_id=%s", 
                         user_id, question_id)
            return None
        
        logger.info(
            "Successfully retrieved saved query - user_id=%s, question_id=%s, business_unit=%s",
            user_id, question_id, business_unit
        )
        
        return sql_query
        
    except ClientError as exc:
        logger.error("Error fetching from saved queries table: %s", str(exc), exc_info=True)
        return None




