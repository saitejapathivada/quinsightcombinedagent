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

import boto3
import redshift_connector

# AWS clients
_dynamodb = boto3.resource("dynamodb", region_name="us-west-2")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("DYNAMODB_TABLE", "quinstreet_FAQ")
REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")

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
        logger.info("Executing SQL on Redshift for question_id=%s", question_id)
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
    Execute SQL query on Redshift provisioned cluster using direct connection (redshift_connector).
    
    Handles:
        - Direct database connection using AWS's official Redshift connector
        - Query execution and result fetching
        - Automatic conversion to Python dictionaries
        
    Args:
        sql: SQL query string to execute
        
    Returns:
        List of dictionaries representing result rows (empty list if no results)
        
    Raises:
        redshift_connector.Error: If database connection or query execution fails
    """
    if not all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
        raise ValueError("Redshift connection details are missing from environment variables")
    
    conn = None
    try:
        logger.info("Connecting to Redshift: %s:%s/%s", REDSHIFT_HOST, REDSHIFT_PORT, REDSHIFT_DATABASE)
        conn = redshift_connector.connect(
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT,
            database=REDSHIFT_DATABASE,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD,
        )
        
        # Create cursor with dictionary output
        cursor = conn.cursor()
        
        # Set search_path to include quinsight schema for easier querying
        logger.info("Setting search_path to quinsight, public")
        cursor.execute("SET search_path TO quinsight, public;")
        
        logger.info("Executing SQL query")
        cursor.execute(sql)
        
        # Fetch all results
        rows = cursor.fetchall()
        
        # Get column names from cursor description
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Convert rows to dictionaries and serialize datetime objects to strings
        result = []
        for row in rows:
            row_dict = {}
            for col_name, col_value in zip(column_names, row):
                # Convert datetime/date objects to ISO format strings for JSON serialization
                if hasattr(col_value, 'isoformat'):
                    row_dict[col_name] = col_value.isoformat()
                elif col_value is None:
                    row_dict[col_name] = None
                else:
                    row_dict[col_name] = col_value
            result.append(row_dict)
        
        logger.info("Query executed successfully, returned %d rows", len(result))
        return result
        
    except redshift_connector.Error as e:
        logger.error("Redshift database error: %s", str(e))
        raise RuntimeError(f"Redshift query failed: {str(e)}")
    except Exception as e:
        logger.error("Unexpected error executing Redshift query: %s", str(e))
        raise
    finally:
        if conn:
            conn.close()
            logger.info("Redshift connection closed")


