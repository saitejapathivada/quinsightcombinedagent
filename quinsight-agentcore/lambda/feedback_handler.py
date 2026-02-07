"""
Lambda function that:
1. Validates user's role access based on Azure AD groups
2. Manages feedback (like/dislike) for query responses
3. Supports POST (create), PUT (update), DELETE (remove) operations

Expected events (API Gateway proxy style):
- POST /feedback (body: {feedback, question, query, data, activeRole, visualization?, insights?})
- PUT /feedback/{feedback_id} (body: {feedback: "like" | "dislike"})
- DELETE /feedback/{feedback_id}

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
FEEDBACK_TABLE_NAME = os.getenv("FEEDBACK_TABLE_NAME")
ROLE_MAPPINGS_JSON = os.getenv("ROLE_MAPPINGS_JSON", "{}")

if not FEEDBACK_TABLE_NAME:
    logger.error("FEEDBACK_TABLE_NAME environment variable is not set")
    raise ValueError("FEEDBACK_TABLE_NAME environment variable must be set")

_feedback_table = _dynamodb.Table(FEEDBACK_TABLE_NAME)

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
    Lambda handler to manage feedback for query responses.
    
    Validates that the user has access to the requested role based on their
    Azure AD groups from the authorizer context.
    
    Args:
        event: API Gateway event with authorizer context
        context: Lambda context
        
    Returns:
        API Gateway response with feedback operation result
    """
    request_id = context.aws_request_id if context else "unknown"
    start_time = time.time()
    
    logger.info("Feedback request received", extra={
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
        path_parameters = event.get("pathParameters") or {}
        body = json.loads(event.get("body", "{}")) if event.get("body") else {}
        
        # Extract activeRole from body only (no query param fallback)
        active_role = body.get("activeRole")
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
                reason="activeRole parameter is required in body",
                duration_ms=(time.time() - start_time) * 1000
            )
            return _response(400, {
                "error": "Bad Request",
                "message": "activeRole parameter is required in request body"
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
        
        if http_method == "POST":
            # Create new feedback entry
            feedback_id = _create_feedback(user_id, user_email, body, business_unit)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            feedback_value = body.get("feedback", "")
            message = f"Feedback saved ({feedback_value})" if feedback_value else "Feedback saved"
            return _response(200, {
                "feedback_id": feedback_id,
                "message": message,
                "activeRole": active_role
            })
            
        elif http_method == "PUT":
            # Update existing feedback entry (for like ↔ dislike changes)
            feedback_id = path_parameters.get("feedback_id")
            if not feedback_id:
                return _response(400, {
                    "error": "Bad Request",
                    "message": "feedback_id is required in path"
                })
            
            new_feedback = body.get("feedback")
            if not new_feedback or new_feedback not in ["like", "dislike"]:
                return _response(400, {
                    "error": "Bad Request",
                    "message": "feedback field is required and must be 'like' or 'dislike'"
                })
            
            _update_feedback(user_id, feedback_id, new_feedback)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            message = f"Feedback updated to {new_feedback}d"
            return _response(200, {
                "feedback_id": feedback_id,
                "message": message,
                "activeRole": active_role
            })
            
        elif http_method == "DELETE":
            # Delete feedback entry
            feedback_id = path_parameters.get("feedback_id")
            if not feedback_id:
                return _response(400, {
                    "error": "Bad Request",
                    "message": "feedback_id is required in path"
                })
            
            _delete_feedback(user_id, feedback_id)
            _log_access_result(
                request_id=request_id,
                user_id=user_id,
                requested_role=active_role,
                authorized=True,
                reason="User has valid group membership",
                duration_ms=duration_ms
            )
            return _response(200, {
                "message": "Feedback deleted successfully",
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
            "message": "Failed to process feedback"
        })
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error processing feedback", extra={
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


def _create_feedback(user_id: str, user_email: str, body: Dict, business_unit: str) -> str:
    """
    Create a new feedback entry.
    
    Args:
        user_id: User ID from JWT token (email)
        user_email: User email (same as user_id)
        body: Request body containing feedback, question, query, data, etc.
        business_unit: Business unit for the feedback
        
    Returns:
        feedback_id of the created entry
        
    Raises:
        ValueError: If required fields are missing
    """
    feedback = body.get("feedback")
    if not feedback or feedback not in ["like", "dislike"]:
        raise ValueError("feedback is required and must be 'like' or 'dislike'")
    
    question = body.get("question")
    if not question:
        raise ValueError("question is required")
    
    query = body.get("query")
    if not query:
        raise ValueError("query is required")
    
    data = body.get("data")
    if data is None:
        raise ValueError("data is required")
    
    # Generate feedback_id
    feedback_id = f"feedback_{uuid.uuid4()}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Prepare item
    item = {
        "user_id": user_id,
        "email": user_email,
        "feedback_id": feedback_id,
        "business_unit": business_unit,
        "feedback": feedback,
        "question": question,
        "query": query,
        "data": json.dumps(data),  # Store as JSON string
        "created_at": now,
        "updated_at": now
    }
    
    # Optional fields
    if "visualization" in body:
        item["visualization"] = json.dumps(body["visualization"])  # Store as JSON string
    
    if "insights" in body:
        item["insights"] = body["insights"]
    
    _feedback_table.put_item(Item=item)
    
    logger.info("Created new feedback entry for user %s, business_unit %s: feedback_id=%s", 
               user_id, business_unit, feedback_id)
    return feedback_id


def _update_feedback(user_id: str, feedback_id: str, new_feedback: str):
    """
    Update an existing feedback entry (change like ↔ dislike).
    
    Only updates the feedback field and updated_at timestamp.
    Verifies ownership before updating.
    
    Args:
        user_id: User ID from JWT token
        feedback_id: Feedback ID to update
        new_feedback: New feedback value ("like" or "dislike")
    """
    try:
        # Verify ownership by getting the item first
        response = _feedback_table.get_item(
            Key={
                "user_id": user_id,
                "feedback_id": feedback_id
            }
        )
        
        if "Item" not in response:
            raise ValueError("Feedback not found")
        
        # Update only feedback field and updated_at
        now = datetime.now(timezone.utc).isoformat()
        _feedback_table.update_item(
            Key={
                "user_id": user_id,
                "feedback_id": feedback_id
            },
            UpdateExpression="SET feedback = :feedback, updated_at = :updated_at",
            ExpressionAttributeValues={
                ":feedback": new_feedback,
                ":updated_at": now
            }
        )
        
        logger.info("Updated feedback entry for user %s: feedback_id=%s, new_feedback=%s", 
                   user_id, feedback_id, new_feedback)
        
    except ClientError as exc:
        logger.error("DynamoDB update failed: %s", str(exc), exc_info=True)
        raise
    except ValueError as exc:
        logger.error("Feedback update validation failed: %s", str(exc))
        raise


def _delete_feedback(user_id: str, feedback_id: str):
    """
    Delete a feedback entry (user-owned only).
    
    Args:
        user_id: User ID from JWT token
        feedback_id: Feedback ID to delete
    """
    try:
        # Verify ownership by trying to get the item first
        response = _feedback_table.get_item(
            Key={
                "user_id": user_id,
                "feedback_id": feedback_id
            }
        )
        
        if "Item" not in response:
            raise ValueError("Feedback not found")
        
        # Delete the item
        _feedback_table.delete_item(
            Key={
                "user_id": user_id,
                "feedback_id": feedback_id
            }
        )
        
        logger.info("Deleted feedback entry for user %s: feedback_id=%s", user_id, feedback_id)
        
    except ClientError as exc:
        logger.error("DynamoDB delete failed: %s", str(exc), exc_info=True)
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
    duration_ms: float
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
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
            "Access-Control-Max-Age": "86400"
        },
        "body": json.dumps(body),
    }

