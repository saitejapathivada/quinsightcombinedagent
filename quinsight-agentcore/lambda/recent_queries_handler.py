"""
Lambda function that:
1. Validates user's role access based on Azure AD groups
2. Manages recent queries for the user (session-scoped)
3. Returns formatted list of recent queries for the current session
4. Automatically scopes queries to session_id (deleted on logout)

Expected events (API Gateway proxy style):
- GET /recent-queries?activeRole=Credit&sessionId=<session-id>
- POST /recent-queries?activeRole=Credit&sessionId=<session-id>
- DELETE /recent-queries/session?activeRole=Credit&sessionId=<session-id> (logout cleanup)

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

# AWS clients
_dynamodb = boto3.resource("dynamodb")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
RECENT_QUERIES_TABLE_NAME = os.getenv("RECENT_QUERIES_TABLE_NAME")
ROLE_MAPPINGS_JSON = os.getenv("ROLE_MAPPINGS_JSON", "{}")
MAX_RECENT_QUERIES = int(os.getenv("MAX_RECENT_QUERIES", "100"))

if not RECENT_QUERIES_TABLE_NAME:
    logger.error("RECENT_QUERIES_TABLE_NAME environment variable is not set")
    raise ValueError("RECENT_QUERIES_TABLE_NAME environment variable must be set")

_recent_queries_table = _dynamodb.Table(RECENT_QUERIES_TABLE_NAME)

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
    Lambda handler to manage recent queries for a user (session-scoped).
    
    Validates that the user has access to the requested role based on their
    Azure AD groups from the authorizer context.
    
    Args:
        event: API Gateway event with authorizer context
        context: Lambda context
        
    Returns:
        API Gateway response with recent queries or operation result
    """
    request_id = context.aws_request_id if context else "unknown"
    start_time = time.time()
    
    logger.info("Recent queries request received", extra={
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
        query_params = event.get("queryStringParameters") or {}
        body = json.loads(event.get("body", "{}")) if event.get("body") else {}
        
        # Extract activeRole and sessionId from query parameters or body
        active_role = query_params.get("activeRole") or body.get("activeRole")
        business_unit = active_role  # Map activeRole parameter to business_unit field
        session_id = query_params.get("sessionId") or body.get("sessionId")
        
        # Validate sessionId is provided
        if not session_id:
            return _response(400, {
                "error": "Bad Request",
                "message": "sessionId parameter is required"
            })
        
        # Log access attempt for audit
        _log_access_attempt(
            request_id=request_id,
            user_id=user_id,
            user_email=user_email,
            user_groups=user_groups,
            requested_role=active_role,
            session_id=session_id,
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
        
        # User is authorized - perform operation
        duration_ms = (time.time() - start_time) * 1000
        
        # Check if this is a logout/cleanup request
        if http_method == "DELETE" and "/session" in path:
            # Delete all recent queries for this session and business unit (logout cleanup)
            deleted_count = _delete_session_queries(user_id, session_id, business_unit)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms,
                queries_returned=deleted_count
            )
            return _response(200, {
                "message": "Session queries deleted successfully",
                "activeRole": active_role,
                "deleted_count": deleted_count
            })
            
        elif http_method == "GET":
            # Get recent queries for user's current session filtered by business unit
            recent_queries = _get_recent_queries(user_id, session_id, business_unit)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms,
                queries_returned=len(recent_queries)
            )
            return _response(200, {
                "queries": recent_queries,
                "activeRole": active_role,
                "sessionId": session_id,
                "count": len(recent_queries)
            })
            
        elif http_method == "POST":
            # Add to recent queries for current session and business unit
            question_id = _add_recent_query(user_id, session_id, body, business_unit)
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
                "message": "Query added to recent",
                "activeRole": active_role,
                "sessionId": session_id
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
            "message": "Failed to process recent queries"
        })
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error processing recent queries", extra={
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


def _get_recent_queries(user_id: str, session_id: str, business_unit: str) -> List[Dict[str, str]]:
    """
    Get recent queries for a user's current session filtered by business unit.
    
    Only returns queries that were executed with the specified business_unit.
    
    Args:
        user_id: User ID
        session_id: Session ID to filter by
        business_unit: Business unit to filter by
        
    Returns:
        List of recent queries for the session and business unit
    """
    try:
        # Query with both user_id, session_id, and business_unit filters
        response = _recent_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="session_id = :sid AND business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":sid": session_id,
                ":bu": business_unit
            },
            ScanIndexForward=False,  # Most recent first (highest timestamp first)
            Limit=MAX_RECENT_QUERIES
        )
        
        queries = []
        for item in response.get("Items", []):
            queries.append({
                "id": item.get("question_id"),
                "question_text": item.get("question_text"),
                "executed_at": item.get("executed_at"),
                "timestamp": item.get("timestamp")
            })
        
        logger.info("Retrieved %d recent queries for user %s, session %s, business_unit %s", 
                   len(queries), user_id, session_id, business_unit)
        return queries
        
    except ClientError as exc:
        logger.error("DynamoDB query failed: %s", str(exc), exc_info=True)
        raise


def _add_recent_query(user_id: str, session_id: str, body: Dict, business_unit: str) -> str:
    """
    Add a query to recent queries for the current session and business unit.
    
    Args:
        user_id: User ID
        session_id: Session ID
        body: Request body containing question_text and optional sql_query
        business_unit: Business unit for the query
        
    Returns:
        question_id of the added query
    """
    question_text = body.get("question_text")
    if not question_text:
        raise ValueError("question_text is required")
    
    # Use current timestamp as sort key for efficient time-based queries
    timestamp = int(datetime.now(timezone.utc).timestamp())
    question_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    item = {
        "user_id": user_id,
        "timestamp": timestamp,
        "question_id": question_id,
        "session_id": session_id,  # Store session_id for filtering
        "question_text": question_text,
        "executed_at": now,
        "business_unit": business_unit  # Store business_unit as top-level field
    }
    
    # Optionally store SQL
    if "sql_query" in body:
        item["sql_query"] = body["sql_query"]
    
    _recent_queries_table.put_item(Item=item)
    
    # Clean up old recent queries for this session and business unit (keep only last N)
    _cleanup_old_recent_queries(user_id, session_id, business_unit)
    
    logger.info("Added recent query for user %s, session %s, business_unit %s: question_id=%s", 
               user_id, session_id, business_unit, question_id)
    return question_id


def _cleanup_old_recent_queries(user_id: str, session_id: str, business_unit: str):
    """
    Remove old recent queries beyond the limit for the current session and business unit.
    
    Args:
        user_id: User ID
        session_id: Session ID to clean up for
        business_unit: Business unit to clean up for
    """
    try:
        response = _recent_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="session_id = :sid AND business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":sid": session_id,
                ":bu": business_unit
            },
            ScanIndexForward=False,  # Most recent first
        )
        
        items = response.get("Items", [])
        if len(items) > MAX_RECENT_QUERIES:
            # Delete items beyond the limit (oldest ones)
            with _recent_queries_table.batch_writer() as batch:
                for item in items[MAX_RECENT_QUERIES:]:
                    batch.delete_item(
                        Key={
                            "user_id": item["user_id"],
                            "timestamp": item["timestamp"]
                        }
                    )
            logger.info(
                "Cleaned up %d old recent queries for user %s, session %s, business_unit %s",
                len(items) - MAX_RECENT_QUERIES, user_id, session_id, business_unit
            )
    except ClientError as e:
        logger.warning("Error cleaning up old recent queries: %s", str(e))


def _delete_session_queries(user_id: str, session_id: str, business_unit: str) -> int:
    """
    Delete all recent queries for a user's session and business unit (called on logout).
    
    Args:
        user_id: User ID
        session_id: Session ID to delete queries for
        business_unit: Business unit to delete queries for
        
    Returns:
        Number of queries deleted
    """
    try:
        # Query all queries for this session and business unit
        response = _recent_queries_table.query(
            KeyConditionExpression="user_id = :uid",
            FilterExpression="session_id = :sid AND business_unit = :bu",
            ExpressionAttributeValues={
                ":uid": user_id,
                ":sid": session_id,
                ":bu": business_unit
            }
        )
        
        items = response.get("Items", [])
        deleted_count = len(items)
        
        # Delete all items for this session and business unit using batch writer
        if items:
            with _recent_queries_table.batch_writer() as batch:
                for item in items:
                    batch.delete_item(
                        Key={
                            "user_id": item["user_id"],
                            "timestamp": item["timestamp"]
                        }
                    )
            
            logger.info(
                "Deleted %d recent queries for user %s, session %s, business_unit %s (logout cleanup)",
                deleted_count, user_id, session_id, business_unit
            )
        
        return deleted_count
        
    except ClientError as e:
        logger.error("Error deleting session queries: %s", str(e), exc_info=True)
        return 0


def _log_access_attempt(
    request_id: str,
    user_id: str,
    user_email: str,
    user_groups: List[str],
    requested_role: Optional[str],
    session_id: str,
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
        "session_id": session_id,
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

