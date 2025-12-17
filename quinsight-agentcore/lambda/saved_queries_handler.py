"""
Lambda function that:
1. Validates user's role access based on Azure AD groups
2. Manages saved queries for the user (CRUD operations)
3. Enforces limit of 100 saved queries per user per role
4. Case-insensitive deduplication (updates existing query if duplicate found)
5. Executes saved queries against Redshift and returns results

Expected events (API Gateway proxy style):
- GET /saved-queries?activeRole=Credit
- GET /saved-queries/{question_id}/execute?activeRole=Credit
- POST /saved-queries?activeRole=Credit
- DELETE /saved-queries/{question_id}?activeRole=Credit

Note: JWT token validation is handled by API Gateway authorizer BEFORE
this Lambda is invoked. If this Lambda runs, the token is already validated.

Role mappings are configured via the ROLE_MAPPINGS_JSON environment variable
as a JSON string, e.g.: {"Credit": ["group-id-1"], "Personal Loans": ["group-id-2"]}
"""

import os
import json
import logging
import time
import uuid
from typing import Dict, List, Optional
from datetime import datetime, timezone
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
_dynamodb = boto3.resource("dynamodb")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
SAVED_QUERIES_TABLE_NAME = os.getenv("SAVED_QUERIES_TABLE_NAME")
ROLE_MAPPINGS_JSON = os.getenv("ROLE_MAPPINGS_JSON", "{}")
MAX_SAVED_QUERIES = int(os.getenv("MAX_SAVED_QUERIES", "100"))

if not SAVED_QUERIES_TABLE_NAME:
    logger.error("SAVED_QUERIES_TABLE_NAME environment variable is not set")
    raise ValueError("SAVED_QUERIES_TABLE_NAME environment variable must be set")

_saved_queries_table = _dynamodb.Table(SAVED_QUERIES_TABLE_NAME)

# Parse role mappings from environment variable (JSON string)
_role_mappings: Dict[str, List[str]] = {}
try:
    _role_mappings = json.loads(ROLE_MAPPINGS_JSON) if ROLE_MAPPINGS_JSON else {}
    logger.info("Loaded %d role mappings from environment variable", len(_role_mappings))
    for role, groups in _role_mappings.items():
        logger.info("Role mapping: %s -> %d group(s): %s", role, len(groups), groups)
except (json.JSONDecodeError, TypeError) as e:
    logger.error("Failed to parse ROLE_MAPPINGS_JSON environment variable: %s", e)
    _role_mappings = {}


def lambda_handler(event, context):
    """
    Lambda handler to manage saved queries for a user.
    
    Validates that the user has access to the requested role based on their
    Azure AD groups from the authorizer context.
    
    Args:
        event: API Gateway event with authorizer context
        context: Lambda context
        
    Returns:
        API Gateway response with saved queries or operation result
    """
    request_id = context.aws_request_id if context else "unknown"
    start_time = time.time()
    
    logger.info("Saved queries request received", extra={
        "request_id": request_id,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    try:
        # Extract user information from authorizer context
        authorizer_context = event.get("requestContext", {}).get("authorizer", {})
        user_id = authorizer_context.get("user_id", "unknown")
        user_email = authorizer_context.get("email", "unknown")
        user_groups_json = authorizer_context.get("groups", "[]")
        
        try:
            user_groups = json.loads(user_groups_json) if user_groups_json else []
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning("Failed to parse user groups from authorizer context: %s", e)
            user_groups = []
        
        # Extract HTTP method and path
        http_method = event.get("httpMethod", "")
        path = event.get("path", "")
        path_parameters = event.get("pathParameters") or {}
        query_params = event.get("queryStringParameters") or {}
        body = json.loads(event.get("body", "{}")) if event.get("body") else {}
        
        # Extract activeRole from query parameters or body (maps to business_unit)
        active_role = query_params.get("activeRole") or body.get("activeRole")
        business_unit = active_role  # Map activeRole parameter to business_unit field
        
        # Log access attempt for audit
        _log_access_attempt(
            request_id=request_id,
            user_id=user_id,
            user_email=user_email,
            user_groups=user_groups,
            requested_role=active_role,
            timestamp=datetime.utcnow().isoformat()
        )
        
        # Validate activeRole is provided
        if not active_role:
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=False,
                reason="activeRole parameter is required",
                duration_ms=(time.time() - start_time) * 1000
            )
            return _response(400, {
                "error": "Bad Request",
                "message": "activeRole parameter is required"
            })
        
        # Validate that user has access to the requested role
        has_access, reason = _validate_role_access(user_groups, active_role)
        
        if not has_access:
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=False,
                reason=reason,
                duration_ms=(time.time() - start_time) * 1000
            )
            return _response(403, {
                "error": "Access Denied",
                "message": f"You do not have access to role: {active_role}",
                "reason": reason
            })
        
        # User is authorized - perform operation based on HTTP method
        duration_ms = (time.time() - start_time) * 1000
        
        if http_method == "GET":
            # Check if this is an execute request
            if "/execute" in path:
                # Execute a saved query
                question_id = path_parameters.get("question_id")
                if not question_id:
                    return _response(400, {
                        "error": "Bad Request",
                        "message": "question_id is required"
                    })
                
                execution_result = _execute_saved_query(user_id, question_id, business_unit)
                
                # Check if execution failed
                if "error" in execution_result:
                    status_code = 404 if "not found" in execution_result["error"].lower() else 500
                    _log_access_result(
                        request_id=request_id,
                        user_id=user_id,
                        requested_role=active_role,
                        authorized=True,
                        reason="User has valid group membership",
                        duration_ms=(time.time() - start_time) * 1000
                    )
                    return _response(status_code, execution_result)
                
                _log_access_result(
                    request_id=request_id,
                    user_id=user_id,
                    requested_role=active_role,
                    authorized=True,
                    reason="User has valid group membership",
                    duration_ms=(time.time() - start_time) * 1000,
                    queries_returned=len(execution_result.get("result", []))
                )
                return _response(200, execution_result)
            
            else:
                # Regular GET - get all saved queries for user filtered by business unit
                saved_queries = _get_saved_queries(user_id, business_unit)
                _log_access_result(
                    request_id=request_id,
                    user_id=user_id,
                    requested_role=active_role,
                    authorized=True,
                    reason="User has valid group membership",
                    duration_ms=duration_ms,
                    queries_returned=len(saved_queries)
                )
                return _response(200, {
                    "queries": saved_queries,
                    "activeRole": active_role,
                    "count": len(saved_queries)
                })
            
        elif http_method == "POST":
            # Save a new query (or update if duplicate)
            question_id = _save_query(user_id, body, business_unit)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            return _response(200, {
                "id": question_id,
                "message": "Query saved successfully",
                "activeRole": active_role
            })
            
        elif http_method == "DELETE":
            # Delete a saved query
            question_id = path_parameters.get("question_id")
            if not question_id:
                return _response(400, {
                    "error": "Bad Request",
                    "message": "question_id is required"
                })
            
            _delete_saved_query(user_id, question_id)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            return _response(200, {
                "message": "Query deleted successfully",
                "activeRole": active_role
            })
            
        else:
            return _response(405, {
                "error": "Method Not Allowed",
                "message": f"HTTP method {http_method} is not supported"
            })
        
    except ClientError as exc:
        logger.error("DynamoDB error", extra={
            "request_id": request_id,
            "error": str(exc),
            "error_code": exc.response.get("Error", {}).get("Code", "Unknown")
        }, exc_info=True)
        return _response(500, {
            "error": "Database Error",
            "message": "Failed to process saved queries"
        })
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error processing saved queries", extra={
            "request_id": request_id,
            "error": str(exc)
        })
        return _response(500, {
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        })


def _validate_role_access(user_groups: List[str], requested_role: str) -> tuple[bool, str]:
    """
    Validate that the user's Azure AD groups include access to the requested role.
    
    Uses role-to-group mappings from environment variables to check access.
    
    Args:
        user_groups: List of Azure AD group IDs or names from JWT token
        requested_role: The role/BU the user is requesting access to
        
    Returns:
        Tuple of (has_access: bool, reason: str)
    """
    try:
        # Check if role exists in mappings
        if requested_role not in _role_mappings:
            logger.warning("Unknown role requested: %s", requested_role)
            return False, f"Unknown role: {requested_role}"
        
        # Get allowed groups for this role
        allowed_groups = _role_mappings[requested_role]
        
        if not allowed_groups:
            logger.warning("Role %s has no associated groups configured", requested_role)
            return False, f"Role {requested_role} has no groups configured"
        
        # Normalize groups for comparison (case-insensitive, strip whitespace)
        user_group_set = {str(g).lower().strip() for g in user_groups if g}
        allowed_group_set = {str(g).lower().strip() for g in allowed_groups if g}
        
        # Check if user has any of the required groups
        has_access = bool(user_group_set & allowed_group_set)
        
        if has_access:
            matching_groups = user_group_set & allowed_group_set
            reason = f"User has matching groups: {list(matching_groups)}"
        else:
            reason = f"User groups {user_groups} do not match required groups {allowed_groups} for role {requested_role}"
        
        logger.info("Role access validation", extra={
            "requested_role": requested_role,
            "user_groups": user_groups,
            "allowed_groups": allowed_groups,
            "has_access": has_access,
            "reason": reason
        })
        
        return has_access, reason
        
    except Exception as e:
        logger.error("Error validating role access: %s", str(e), exc_info=True)
        return False, f"Error validating access: {str(e)}"


def _get_saved_queries(user_id: str, business_unit: str) -> List[Dict[str, str]]:
    """
    Get saved queries for a user filtered by business unit.
    
    Only returns queries that were saved with the specified business_unit.
    
    Args:
        user_id: User ID from JWT token
        business_unit: Business unit to filter by
        
    Returns:
        List of saved queries for the user and business unit
    """
    try:
        response = _saved_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":bu": business_unit
            },
            ScanIndexForward=False  # Most recent first
        )
        
        queries = []
        for item in response.get("Items", []):
            queries.append({
                "id": item.get("question_id"),
                "question_text": item.get("question_text"),
                "created_at": item.get("created_at")
            })
        
        logger.info("Retrieved %d saved queries for user %s, business_unit %s", len(queries), user_id, business_unit)
        return queries
        
    except ClientError as exc:
        logger.error("DynamoDB query failed: %s", str(exc), exc_info=True)
        raise


def _find_existing_saved_query(user_id: str, business_unit: str, question_text: str) -> Optional[Dict]:
    """
    Find an existing saved query with the same question_text (case-insensitive) for the user and business unit.
    
    Uses case-insensitive matching and trims whitespace before comparison.
    
    Args:
        user_id: User ID
        business_unit: Business unit to search in
        question_text: Question text to search for (will be normalized for comparison)
        
    Returns:
        Dictionary with existing query item if found, None otherwise
    """
    try:
        # Normalize question text for comparison (trim whitespace, case-insensitive)
        normalized_question_text = question_text.strip().lower()
        
        # Query all saved queries for the user filtered by business unit
        response = _saved_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":bu": business_unit
            },
            ScanIndexForward=False
        )
        
        # Find match on normalized question_text (case-insensitive)
        for item in response.get("Items", []):
            existing_text = item.get("question_text", "").strip().lower()
            if existing_text == normalized_question_text:
                logger.info("Found existing saved query for user %s, business_unit %s: question_id=%s", 
                           user_id, business_unit, item.get("question_id"))
                return item
        
        return None
        
    except ClientError as e:
        logger.error("Error finding existing saved query: %s", str(e), exc_info=True)
        return None


def _enforce_saved_queries_limit(user_id: str, business_unit: str):
    """
    Enforce the maximum number of saved queries per user for a specific business unit.
    
    If user has reached MAX_SAVED_QUERIES for this business unit, deletes the oldest saved query
    (determined by created_at timestamp) for that business unit.
    
    Args:
        user_id: User ID to check and enforce limit for
        business_unit: Business unit to enforce limit for
    """
    try:
        # Query all saved queries for the user filtered by business unit
        response = _saved_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":bu": business_unit
            },
            ScanIndexForward=True  # Oldest first
        )
        
        items = response.get("Items", [])
        current_count = len(items)
        
        logger.info("User %s has %d saved queries for business_unit %s (limit: %d)", 
                   user_id, current_count, business_unit, MAX_SAVED_QUERIES)
        
        # If user has reached or exceeded the limit, delete the oldest queries
        if current_count >= MAX_SAVED_QUERIES:
            # Calculate how many to delete (if somehow over limit, delete extras)
            num_to_delete = current_count - MAX_SAVED_QUERIES + 1  # +1 to make room for new query
            
            # Sort by created_at to find oldest (in case DynamoDB order isn't reliable)
            sorted_items = sorted(
                items,
                key=lambda x: x.get("created_at", ""),
                reverse=False  # Oldest first
            )
            
            # Delete oldest queries using batch writer
            with _saved_queries_table.batch_writer() as batch:
                for item in sorted_items[:num_to_delete]:
                    batch.delete_item(
                        Key={
                            "user_id": item["user_id"],
                            "question_id": item["question_id"]
                        }
                    )
            
            logger.info(
                "Deleted %d oldest saved queries for user %s, business_unit %s to enforce limit of %d",
                num_to_delete, user_id, business_unit, MAX_SAVED_QUERIES
            )
            
    except ClientError as e:
        logger.error("Error enforcing saved queries limit for user %s, business_unit %s: %s", 
                    user_id, business_unit, str(e), exc_info=True)
        # Don't raise - we'll try to save anyway, worst case user goes slightly over limit
    except Exception as e:
        logger.error("Unexpected error enforcing saved queries limit for user %s, business_unit %s: %s", 
                    user_id, business_unit, str(e), exc_info=True)
        # Don't raise - fail gracefully


def _save_query(user_id: str, body: Dict, business_unit: str) -> str:
    """
    Save a query for a user with the specified business unit.
    
    If a query with the same question_text (case-insensitive) already exists for this user and business unit,
    it updates the existing query instead of creating a new one.
    
    Enforces limit of MAX_SAVED_QUERIES (default 100) per user per business unit.
    If user has reached the limit and this is a new query (not an update),
    deletes the oldest saved query before saving the new one.
    
    Args:
        user_id: User ID from JWT token
        body: Request body containing question_text and optional sql_query
        business_unit: Business unit for the query
        
    Returns:
        question_id of the saved/updated query
        
    Raises:
        ValueError: If question_text is missing
    """
    question_text = body.get("question_text")
    if not question_text:
        raise ValueError("question_text is required")
    
    # Check if a query with the same question_text already exists for this user and business unit
    existing_query = _find_existing_saved_query(user_id, business_unit, question_text)
    
    if existing_query:
        # Update existing query
        question_id = existing_query["question_id"]
        
        # Build update expression
        update_expression = ""
        expression_attribute_values = {}
        
        # Update sql_query if provided
        if "sql_query" in body:
            update_expression = "SET sql_query = :sql_query"
            expression_attribute_values[":sql_query"] = body["sql_query"]
        
        # Only update if there's something to update
        if update_expression:
            _saved_queries_table.update_item(
                Key={
                    "user_id": user_id,
                    "question_id": question_id
                },
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values
            )
        
        logger.info("Updated existing saved query for user %s, business_unit %s: question_id=%s", 
                   user_id, business_unit, question_id)
        return question_id
    
    else:
        # New query - check limit and enforce if needed
        _enforce_saved_queries_limit(user_id, business_unit)
        
        # Create new query
        question_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        item = {
            "user_id": user_id,
            "question_id": question_id,
            "question_text": question_text,
            "created_at": now,
            "business_unit": business_unit
        }
        
        # Optionally store SQL
        if "sql_query" in body:
            item["sql_query"] = body["sql_query"]
        
        _saved_queries_table.put_item(Item=item)
        
        logger.info("Created new saved query for user %s, business_unit %s: question_id=%s", 
                   user_id, business_unit, question_id)
        return question_id


def _delete_saved_query(user_id: str, question_id: str):
    """
    Delete a saved query (user-owned only).
    
    Args:
        user_id: User ID from JWT token
        question_id: Question ID to delete
    """
    try:
        # Verify ownership by trying to get the item first
        response = _saved_queries_table.get_item(
            Key={
                "user_id": user_id,
                "question_id": question_id
            }
        )
        
        if "Item" not in response:
            raise ValueError("Query not found")
        
        # Delete the item
        _saved_queries_table.delete_item(
            Key={
                "user_id": user_id,
                "question_id": question_id
            }
        )
        
        logger.info("Deleted saved query for user %s: question_id=%s", user_id, question_id)
        
    except ClientError as exc:
        logger.error("DynamoDB delete failed: %s", str(exc), exc_info=True)
        raise


def _execute_saved_query(user_id: str, question_id: str, business_unit: str) -> Dict:
    """
    Execute a saved query's SQL against Redshift.
    
    Reuses the same execution pattern as faq_redshift_handler.py:
    1. Fetch saved query from DynamoDB
    2. Validate ownership and business_unit
    3. Extract SQL query
    4. Execute SQL on Redshift using shared.redshift.execute_query()
    5. Return results in same format as FAQ handler
    
    Args:
        user_id: User ID from JWT token
        question_id: Question ID of the saved query to execute
        business_unit: Business unit to validate against
        
    Returns:
        Dictionary with "query" and "result" keys (same format as FAQ handler),
        or {"error": "error message"} if execution fails
    """
    lambda_start = time.time()
    component_times = {}
    
    logger.info("[PERF] Saved query execution invoked - user_id=%s, question_id=%s, business_unit=%s", 
                user_id, question_id, business_unit)
    
    try:
        # Step 1: Fetch saved query from DynamoDB
        dynamodb_start = time.time()
        response = _saved_queries_table.get_item(
            Key={
                "user_id": user_id,
                "question_id": question_id
            }
        )
        component_times["dynamodb_fetch"] = time.time() - dynamodb_start
        
        if "Item" not in response:
            logger.warning("Saved query not found - user_id=%s, question_id=%s", user_id, question_id)
            return {"error": "Query not found"}
        
        item = response["Item"]
        
        # Validate business_unit matches
        item_business_unit = item.get("business_unit")
        if item_business_unit != business_unit:
            logger.warning(
                "Business unit mismatch - user_id=%s, question_id=%s, expected=%s, found=%s",
                user_id, question_id, business_unit, item_business_unit
            )
            return {"error": "Access denied: business unit mismatch"}
        
        # Extract SQL query
        sql_query = item.get("sql_query")
        if not sql_query:
            logger.warning("SQL query not found in saved query - user_id=%s, question_id=%s", 
                         user_id, question_id)
            return {"error": "SQL query not found in saved query"}
        
        logger.info(
            "[PERF] Fetched saved query from DynamoDB - question_id=%s, dynamodb_time=%.3fs, sql_length=%d",
            question_id, component_times["dynamodb_fetch"], len(sql_query)
        )
        
        # Step 2: Execute SQL on Redshift using shared module (same as FAQ handler)
        redshift_start = time.time()
        logger.info("[PERF] Executing SQL on Redshift for saved query question_id=%s", question_id)
        rows = execute_query(sql_query)
        component_times["redshift_execution"] = time.time() - redshift_start
        
        total_time = time.time() - lambda_start
        logger.info(
            "[PERF] Saved query execution complete - question_id=%s, rows=%d, dynamodb_time=%.3fs, "
            "redshift_time=%.3fs, total_time=%.3fs",
            question_id, len(rows), component_times["dynamodb_fetch"],
            component_times["redshift_execution"], total_time
        )
        
        # Return results in same format as FAQ handler
        return {
            "query": sql_query,
            "result": rows
        }
        
    except ClientError as exc:
        logger.error("DynamoDB error executing saved query: %s", str(exc), exc_info=True)
        return {"error": f"Database error: {str(exc)}"}
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Error executing saved query question_id=%s", question_id)
        return {"error": str(exc)}


def _log_access_attempt(
    request_id: str,
    user_id: str,
    user_email: str,
    user_groups: List[str],
    requested_role: Optional[str],
    timestamp: str
):
    """Log access attempt for audit trail."""
    logger.info("Access attempt", extra={
        "audit_event": "access_attempt",
        "request_id": request_id,
        "user_id": user_id,
        "user_email": user_email,
        "user_groups": user_groups,
        "requested_role": requested_role,
        "timestamp": timestamp
    })


def _log_access_result(
    request_id: str,
    user_id: str,
    requested_role: Optional[str],
    authorized: bool,
    reason: str,
    duration_ms: float,
    queries_returned: Optional[int] = None
):
    """Log access result for audit trail."""
    logger.info("Access result", extra={
        "audit_event": "access_result",
        "request_id": request_id,
        "user_id": user_id,
        "requested_role": requested_role,
        "authorized": authorized,
        "reason": reason,
        "duration_ms": round(duration_ms, 2),
        "queries_returned": queries_returned,
        "timestamp": datetime.utcnow().isoformat()
    })


def _response(status: int, body: Dict) -> Dict:
    """Create API Gateway response with CORS headers."""
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
            "Access-Control-Max-Age": "86400"
        },
        "body": json.dumps(body),
    }

