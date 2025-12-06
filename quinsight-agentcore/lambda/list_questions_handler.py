"""
Lambda function that:
1. Scans DynamoDB table to retrieve all questions
2. Returns formatted list of questions with id and question text

Expected event (API Gateway proxy style):
GET /questions?activeRole=Credit

Note: JWT token validation is handled by API Gateway authorizer BEFORE
this Lambda is invoked. If this Lambda runs, the token is already validated.
"""

import os
import json
import logging

import boto3
from botocore.exceptions import ClientError

# AWS clients
_dynamodb = boto3.resource("dynamodb")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("FAQ_TABLE_NAME")

if not FAQ_TABLE_NAME:
    logger.error("FAQ_TABLE_NAME environment variable is not set")
    raise ValueError("FAQ_TABLE_NAME environment variable must be set")

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)


def lambda_handler(event, context):
    """
    Lambda handler to retrieve all questions from DynamoDB.
    
    Note: JWT token validation is handled by API Gateway authorizer.
    If this Lambda is invoked, the token has already been validated.
    
    Args:
        event: API Gateway event
        context: Lambda context
        
    Returns:
        API Gateway response with list of questions
    """
    logger.info("List questions request received")
    logger.debug("Event: %s", json.dumps(event))

    try:
        # Extract activeRole from query parameters
        query_params = event.get("queryStringParameters") or {}
        active_role = query_params.get("activeRole") if query_params else None
        
        if active_role:
            logger.info("Request received with activeRole: %s", active_role)
            # The role is passed from frontend, you can use it for filtering or authorization
            # For now, we'll just log it and return all questions
            # Future: Filter questions based on role if needed
        
        questions = _get_all_questions()
        logger.info("Retrieved %d questions from DynamoDB", len(questions))
        
        response_body = {
            "queries": questions,
            "activeRole": active_role  # Echo back the role for debugging
        }
        
        return _response(200, response_body)
        
    except ClientError as exc:
        logger.error("DynamoDB error: %s", str(exc), exc_info=True)
        return _response(500, {"error": "Failed to retrieve questions from database", "details": str(exc)})
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error retrieving questions: %s", str(exc))
        return _response(500, {"error": "Internal server error", "details": str(exc)})


def _get_all_questions():
    """
    Scan DynamoDB table to retrieve all questions.
    
    Returns:
        List of dictionaries with 'id' and 'question' keys
    """
    logger.info("Scanning DynamoDB table: %s", FAQ_TABLE_NAME)
    
    questions = []
    last_evaluated_key = None
    
    while True:
        scan_kwargs = {
            "ProjectionExpression": "question_id, question_text"
        }
        
        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
        try:
            response = _faq_table.scan(**scan_kwargs)
            logger.debug("Scan response items count: %d", len(response.get("Items", [])))
            
            items = response.get("Items", [])
            for item in items:
                question_id = item.get("question_id")
                question = item.get("question_text")
                
                if question_id and question:
                    questions.append({
                        "id": str(question_id),
                        "question": str(question)
                    })
                else:
                    logger.warning("Skipping item with missing question_id or question_text: %s", item)
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
                
            logger.debug("Pagination: LastEvaluatedKey exists, continuing scan")
            
        except ClientError as exc:
            logger.error("DynamoDB scan failed: %s", str(exc), exc_info=True)
            raise
    
    logger.info("Total questions retrieved: %d", len(questions))
    return questions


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
