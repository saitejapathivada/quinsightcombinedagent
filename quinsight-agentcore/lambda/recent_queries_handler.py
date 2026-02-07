"""
Lambda function that:
1. Validates user's role access based on Azure AD groups
2. Manages recent queries for the user (persistent across sessions)
3. Returns formatted list of recent queries filtered by business unit
4. Automatically maintains limit of 25 queries per user/business unit

Expected events (API Gateway proxy style):
- GET /recent-queries?activeRole=Credit
- POST /recent-queries?activeRole=Credit
- POST /recent-queries/{question_id}/execute?activeRole=Credit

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
MAX_RECENT_QUERIES = int(os.getenv("MAX_RECENT_QUERIES", "25"))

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
    Lambda handler to manage recent queries for a user (persistent across sessions).
    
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
        
        # Extract activeRole (no sessionId required)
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
        
        # User is authorized - perform operation
        duration_ms = (time.time() - start_time) * 1000
        
        # Handle different HTTP methods
        if http_method == "GET":
            # Get recent queries for user filtered by business unit (across all sessions)
            recent_queries = _get_recent_queries(user_id, business_unit)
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
                "count": len(recent_queries)
            })
            
        elif http_method == "POST" and "/execute" in path:
            # Execute a recent query by question_id
            # Path format: /recent-queries/{question_id}/execute
            path_parts = path.split("/")
            question_id = None
            
            if len(path_parts) >= 3 and path_parts[-1] == "execute":
                question_id = path_parts[-2]
            else:
                question_id = body.get("question_id")
            
            if not question_id:
                return _response(400, {
                    "error": "Bad Request",
                    "message": "question_id is required"
                })
            
            # Validate that question_id has "recent_" prefix
            if not question_id.startswith("recent_"):
                return _response(400, {
                    "error": "Bad Request",
                    "message": f"Invalid question_id format: {question_id}. Must start with 'recent_'"
                })
            
            # Fetch the query
            query_item = _get_recent_query_by_id(user_id, question_id, business_unit)
            if not query_item:
                return _response(404, {
                    "error": "Not Found",
                    "message": f"Recent query with id {question_id} not found"
                })
            
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            
            # Return the question_text - frontend will route to Supervisor Agent
            return _response(200, {
                "question_id": question_id,
                "question_text": query_item["question_text"],
                "business_unit": business_unit
            })
            
        elif http_method == "POST":
            # Add to recent queries (persists across sessions)
            # Only natural language queries are saved (FAQ and saved queries are filtered out)
            try:
                question_id = _add_recent_query(user_id, body, business_unit)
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
                    "activeRole": active_role
                })
            except ValueError as ve:
                # Handle validation errors (missing question_text or FAQ/saved query rejection)
                error_message = str(ve)
                if "FAQ queries" in error_message or "Saved queries" in error_message:
                    # FAQ or saved query - return 400 with informative message
                    _log_access_result(
                        request_id=request_id,
                        user_id=user_id,
                        requested_role=active_role,
                        authorized=True,
                        reason="Query filtered out (FAQ/saved query)",
                        duration_ms=duration_ms
                    )
                    return _response(400, {
                        "error": "Bad Request",
                        "message": error_message
                    })
                else:
                    # Other validation errors (e.g., missing question_text)
                    _log_access_result(
                        request_id=request_id,
                        user_id=user_id,
                        requested_role=active_role,
                        authorized=False,
                        reason=error_message,
                        duration_ms=duration_ms
                    )
                    return _response(400, {
                        "error": "Bad Request",
                        "message": error_message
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
        # When SSO is disabled, no user groups are available - grant access
        if not user_groups:
            return True, "SSO disabled - access granted"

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


def _get_recent_queries(user_id: str, business_unit: str) -> List[Dict[str, str]]:
    """
    Get recent queries for a user filtered by business unit (across all sessions).
    
    Only returns queries that were executed with the specified business_unit.
    Results are sorted by created_at descending (most recent first).
    
    Args:
        user_id: User ID
        business_unit: Business unit to filter by
        
    Returns:
        List of recent queries for the user and business unit, sorted by created_at descending
    """
    try:
        items = []
        last_evaluated_key = None
        
        # Handle pagination to get all items
        while True:
            query_kwargs = {
                "KeyConditionExpression": "user_id = :uid",
                "FilterExpression": "business_unit = :bu",
                "ExpressionAttributeValues": {
                    ":uid": user_id,
                    ":bu": business_unit
                },
                "ConsistentRead": True  # Ensure we read the latest data including newly added queries
            }
            
            if last_evaluated_key:
                query_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = _recent_queries_table.query(**query_kwargs)
            items.extend(response.get("Items", []))
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
        
        # Sort by created_at descending (most recent first) in application code
        items.sort(
            key=lambda x: x.get("created_at", ""), 
            reverse=True  # Most recent first
        )
        
        # Limit to MAX_RECENT_QUERIES
        items = items[:MAX_RECENT_QUERIES]
        
        queries = []
        for item in items:
            queries.append({
                "id": item.get("question_id"),  # Includes "recent_" prefix
                "question_text": item.get("question_text"),
                "created_at": item.get("created_at"),
                "business_unit": item.get("business_unit")
            })
        
        logger.info("Retrieved %d recent queries for user %s, business_unit %s", 
                   len(queries), user_id, business_unit)
        return queries
        
    except ClientError as exc:
        logger.error("DynamoDB query failed: %s", str(exc), exc_info=True)
        raise


def _check_duplicate_queries(user_id: str, question_text: str, business_unit: str) -> List[Dict]:
    """
    Check if queries with the same question_text already exist for the user and business_unit.
    Comparison is case-insensitive and ignores leading/trailing whitespace.
    
    Args:
        user_id: User ID
        question_text: Question text to check for duplicates
        business_unit: Business unit to filter by
        
    Returns:
        List of existing query items if duplicates found, empty list otherwise
    """
    try:
        items = []
        last_evaluated_key = None
        
        # Handle pagination to get all items
        while True:
            query_kwargs = {
                "KeyConditionExpression": "user_id = :uid",
                "FilterExpression": "business_unit = :bu",
                "ExpressionAttributeValues": {
                    ":uid": user_id,
                    ":bu": business_unit
                },
                "ConsistentRead": True
            }
            
            if last_evaluated_key:
                query_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = _recent_queries_table.query(**query_kwargs)
            items.extend(response.get("Items", []))
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
        
        # Normalize the input question_text for comparison (case-insensitive, trim whitespace)
        normalized_input = question_text.strip().lower()
        
        # Find all existing queries with the same question_text (case-insensitive, ignoring whitespace)
        duplicates = []
        for item in items:
            existing_text = item.get("question_text", "")
            normalized_existing = existing_text.strip().lower()
            if normalized_existing == normalized_input:
                duplicates.append(item)
        
        return duplicates
        
    except ClientError as e:
        logger.warning("Error checking for duplicate queries: %s", str(e))
        # If there's an error checking, allow the query to be added (fail open)
        return []


def _add_recent_query(user_id: str, body: Dict, business_unit: str) -> str:
    """
    Add a query to recent queries (persists across sessions).
    Automatically deletes the oldest query when limit (25) is exceeded.
    Only saves natural language queries (non-FAQ, non-saved queries).
    
    Args:
        user_id: User ID
        body: Request body containing question_text and optional question_id
        business_unit: Business unit for the query
        
    Returns:
        question_id of the added query (with "recent_" prefix)
        
    Raises:
        ValueError: If question_text is missing or if query is an FAQ/saved query
    """
    question_text = body.get("question_text")
    if not question_text:
        raise ValueError("question_text is required")
    
    # Filter out FAQ queries and saved queries
    # Only save natural language queries (non-FAQ, non-saved)
    question_id = body.get("question_id")
    if question_id:
        if question_id.startswith("faq_"):
            logger.info("Skipping FAQ query from recent queries - question_id=%s", question_id)
            raise ValueError("FAQ queries are not saved to recent queries")
        elif question_id.startswith("saved_"):
            logger.info("Skipping saved query from recent queries - question_id=%s", question_id)
            raise ValueError("Saved queries are not saved to recent queries")
    
    # Check for duplicate queries (same question_text for user and business_unit)
    # If duplicates found, delete all old entries and add new one with fresh timestamp
    existing_queries = _check_duplicate_queries(user_id, question_text, business_unit)
    if existing_queries:
        # Delete all old duplicate entries so we can add a fresh one
        for existing_query in existing_queries:
            old_question_id = existing_query["question_id"]
            try:
                _recent_queries_table.delete_item(
                    Key={
                        "user_id": user_id,
                        "question_id": old_question_id
                    }
                )
                logger.info("Deleted old duplicate query for user %s, business_unit %s: question_id=%s", 
                           user_id, business_unit, old_question_id)
            except ClientError as e:
                logger.warning("Error deleting old duplicate query %s: %s", old_question_id, str(e))
                # Continue to delete other duplicates and add new query even if one deletion fails
    
    # Create question_id with "recent_" prefix (only for natural language queries)
    question_id = f"recent_{uuid.uuid4()}"
    created_at = datetime.now(timezone.utc).isoformat()
    
    item = {
        "user_id": user_id,
        "question_id": question_id,  # Sort key - stored with "recent_" prefix
        "question_text": question_text,
        "business_unit": business_unit,
        "created_at": created_at  # ISO format string for sorting and display
    }
    
    # Add the new query (with fresh timestamp, will appear at top)
    _recent_queries_table.put_item(Item=item)
    
    # Clean up old recent queries if we now have more than 25
    _cleanup_old_recent_queries(user_id, business_unit)
    
    logger.info("Added recent query for user %s, business_unit %s: question_id=%s (limit: %d)", 
               user_id, business_unit, question_id, MAX_RECENT_QUERIES)
    return question_id


def _cleanup_old_recent_queries(user_id: str, business_unit: str):
    """
    Remove old recent queries beyond the limit (25) for the user and business unit.
    When the 26th query is added, the oldest query is automatically deleted.
    
    Args:
        user_id: User ID
        business_unit: Business unit to clean up for
    """
    try:
        items = []
        last_evaluated_key = None
        
        # Handle pagination to get all items
        while True:
            query_kwargs = {
                "KeyConditionExpression": "user_id = :uid",
                "FilterExpression": "business_unit = :bu",
                "ExpressionAttributeValues": {
                    ":uid": user_id,
                    ":bu": business_unit
                },
                "ConsistentRead": True
            }
            
            if last_evaluated_key:
                query_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = _recent_queries_table.query(**query_kwargs)
            items.extend(response.get("Items", []))
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
        
        # If we have more than 25 items, delete the oldest ones
        if len(items) > MAX_RECENT_QUERIES:
            # Sort by created_at ascending (oldest first)
            items_sorted = sorted(
                items,
                key=lambda x: x.get("created_at", ""),
                reverse=False  # Oldest first
            )
            
            # Delete the oldest items (keep the MAX_RECENT_QUERIES most recent)
            # If we have 26 items, delete the first 1 (oldest)
            num_to_delete = len(items_sorted) - MAX_RECENT_QUERIES
            items_to_delete = items_sorted[:num_to_delete]
            deleted_count = len(items_to_delete)
            
            with _recent_queries_table.batch_writer() as batch:
                for item in items_to_delete:
                    batch.delete_item(
                        Key={
                            "user_id": item["user_id"],
                            "question_id": item["question_id"]  # Using question_id as sort key
                        }
                    )
            
            logger.info(
                "Cleaned up %d old recent queries for user %s, business_unit %s (limit: %d, total items: %d)",
                deleted_count, user_id, business_unit, MAX_RECENT_QUERIES, len(items)
            )
    except ClientError as e:
        logger.warning("Error cleaning up old recent queries: %s", str(e))


def _get_recent_query_by_id(user_id: str, question_id: str, business_unit: str) -> Optional[Dict[str, str]]:
    """
    Get a specific recent query by question_id.
    
    Uses GetItem for direct access since question_id is now the sort key.
    
    Args:
        user_id: User ID
        question_id: Question ID to retrieve (should include "recent_" prefix)
        business_unit: Business unit for validation
        
    Returns:
        Query item or None if not found or doesn't belong to user/business_unit
    """
    try:
        # Validate that question_id has "recent_" prefix
        if not question_id.startswith("recent_"):
            logger.warning("Invalid question_id format: %s (expected 'recent_*')", question_id)
            return None
        
        # Use GetItem for direct access (question_id is sort key)
        response = _recent_queries_table.get_item(
            Key={
                "user_id": user_id,
                "question_id": question_id
            }
        )
        
        if "Item" not in response:
            logger.info("Recent query not found: user_id=%s, question_id=%s", user_id, question_id)
            return None
        
        item = response["Item"]
        
        # Validate business_unit matches
        if item.get("business_unit") != business_unit:
            logger.warning(
                "Business unit mismatch: requested=%s, found=%s for question_id=%s",
                business_unit, item.get("business_unit"), question_id
            )
            return None
        
        return {
            "id": item.get("question_id"),  # Return with "recent_" prefix
            "question_text": item.get("question_text"),
            "created_at": item.get("created_at"),
            "business_unit": item.get("business_unit")
        }
        
    except ClientError as exc:
        logger.error("DynamoDB query failed: %s", str(exc), exc_info=True)
        raise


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
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            "Access-Control-Max-Age": "86400"
        },
        "body": json.dumps(body),
    }

