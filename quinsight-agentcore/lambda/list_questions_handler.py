"""
Lambda function that:
1. Validates user's role access based on Azure AD groups
2. Scans DynamoDB table to retrieve role-specific questions
3. Returns formatted list of questions with id and question text

Expected event (API Gateway proxy style):
GET /questions?activeRole=Credit

Note: JWT token validation is handled by API Gateway authorizer BEFORE
this Lambda is invoked. If this Lambda runs, the token is already validated.
"""

import os
import json
import logging
import time
from typing import Dict, List, Optional, Set
from datetime import datetime

import boto3
from botocore.exceptions import ClientError

# AWS clients
_dynamodb = boto3.resource("dynamodb")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
FAQ_TABLE_NAME = os.getenv("FAQ_TABLE_NAME")
ROLE_MAPPING_TABLE_NAME = os.getenv("ROLE_MAPPING_TABLE_NAME", "quinstreet_role_mappings")
ROLE_MAPPING_CACHE_TTL = int(os.getenv("ROLE_MAPPING_CACHE_TTL", "300"))  # 5 minutes default

if not FAQ_TABLE_NAME:
    logger.error("FAQ_TABLE_NAME environment variable is not set")
    raise ValueError("FAQ_TABLE_NAME environment variable must be set")

_faq_table = _dynamodb.Table(FAQ_TABLE_NAME)
_role_mapping_table = _dynamodb.Table(ROLE_MAPPING_TABLE_NAME)

# In-memory cache for role-to-group mappings
_role_mapping_cache: Optional[Dict[str, List[str]]] = None
_role_mapping_cache_time: float = 0


def lambda_handler(event, context):
    """
    Lambda handler to retrieve role-specific questions from DynamoDB.
    
    Validates that the user has access to the requested role based on their
    Azure AD groups from the authorizer context.
    
    Args:
        event: API Gateway event with authorizer context
        context: Lambda context
        
    Returns:
        API Gateway response with list of questions or error
    """
    request_id = context.aws_request_id if context else "unknown"
    start_time = time.time()
    
    logger.info("List questions request received", extra={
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
        
        # Extract activeRole from query parameters
        query_params = event.get("queryStringParameters") or {}
        active_role = query_params.get("activeRole")
        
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
        
        # User is authorized - retrieve role-specific questions
        questions = _get_questions_for_role(active_role)
        
        duration_ms = (time.time() - start_time) * 1000
        
        _log_access_result(
            request_id=request_id,
            user_id=user_id,
            requested_role=active_role,
            authorized=True,
            reason="User has valid group membership",
            questions_returned=len(questions),
            duration_ms=duration_ms
        )
        
        logger.info("Successfully retrieved questions", extra={
            "request_id": request_id,
            "user_id": user_id,
            "active_role": active_role,
            "questions_count": len(questions),
            "duration_ms": duration_ms
        })
        
        response_body = {
            "queries": questions,
            "activeRole": active_role,
            "count": len(questions)
        }
        
        return _response(200, response_body)
        
    except ClientError as exc:
        logger.error("DynamoDB error", extra={
            "request_id": request_id,
            "error": str(exc),
            "error_code": exc.response.get("Error", {}).get("Code", "Unknown")
        }, exc_info=True)
        return _response(500, {
            "error": "Database Error",
            "message": "Failed to retrieve questions from database"
        })
        
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error retrieving questions", extra={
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
    
    Uses cached role-to-group mappings from DynamoDB to check access.
    
    Args:
        user_groups: List of Azure AD group IDs or names from JWT token
        requested_role: The role/BU the user is requesting access to
        
    Returns:
        Tuple of (has_access: bool, reason: str)
    """
    try:
        # Get role-to-group mappings (cached)
        role_mappings = _get_role_mappings()
        
        if requested_role not in role_mappings:
            logger.warning("Unknown role requested: %s", requested_role)
            return False, f"Unknown role: {requested_role}"
        
        # Get allowed groups for this role
        allowed_groups = role_mappings[requested_role]
        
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


def _get_role_mappings() -> Dict[str, List[str]]:
    """
    Get role-to-group mappings from DynamoDB with in-memory caching.
    
    Mappings are cached for ROLE_MAPPING_CACHE_TTL seconds to reduce
    DynamoDB read operations.
    
    Returns:
        Dictionary mapping role names to lists of Azure AD group IDs/names
    """
    global _role_mapping_cache, _role_mapping_cache_time
    
    current_time = time.time()
    
    # Return cached mappings if still valid
    if (_role_mapping_cache is not None and 
        (current_time - _role_mapping_cache_time) < ROLE_MAPPING_CACHE_TTL):
        logger.debug("Returning cached role mappings")
        return _role_mapping_cache
    
    logger.info("Fetching role mappings from DynamoDB table: %s", ROLE_MAPPING_TABLE_NAME)
    
    try:
        # Scan the role mapping table
        # Expected structure: { "role_name": "Credit", "group_ids": ["group-id-1", "group-id-2"] }
        response = _role_mapping_table.scan()
        
        role_mappings = {}
        for item in response.get("Items", []):
            role_name = item.get("role_name")
            group_ids = item.get("group_ids", [])
            
            if role_name:
                # Handle both list and string formats
                if isinstance(group_ids, str):
                    try:
                        group_ids = json.loads(group_ids)
                    except json.JSONDecodeError:
                        group_ids = [group_ids]
                
                role_mappings[role_name] = group_ids if isinstance(group_ids, list) else []
                logger.debug("Loaded mapping: role=%s, groups=%s", role_name, group_ids)
        
        # Update cache
        _role_mapping_cache = role_mappings
        _role_mapping_cache_time = current_time
        
        logger.info("Loaded %d role mappings from DynamoDB", len(role_mappings))
        
        return role_mappings
        
    except ClientError as e:
        logger.error("Failed to fetch role mappings from DynamoDB: %s", str(e), exc_info=True)
        # Return empty dict or cached data if available
        if _role_mapping_cache:
            logger.warning("Using stale cached role mappings due to DynamoDB error")
            return _role_mapping_cache
        raise
    except Exception as e:
        logger.error("Unexpected error fetching role mappings: %s", str(e), exc_info=True)
        if _role_mapping_cache:
            logger.warning("Using stale cached role mappings due to error")
            return _role_mapping_cache
        raise


def _get_questions_for_role(active_role: str) -> List[Dict[str, str]]:
    """
    Retrieve questions filtered by Business Unit role.
    
    Args:
        active_role: Business Unit role (e.g., "Credit", "Treasury")
        
    Returns:
        List of dictionaries with 'id' and 'question' keys
    """
    logger.info("Retrieving questions for role: %s", active_role)
    
    questions = []
    last_evaluated_key = None
    
    while True:
        scan_kwargs = {
            "ProjectionExpression": "question_id, question_text, business_unit"
        }
        
        # If DynamoDB has a business_unit attribute, filter by it
        # Otherwise, scan all and filter in application code
        # For now, we'll scan all and you can add filtering based on your schema
        
        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
        try:
            response = _faq_table.scan(**scan_kwargs)
            logger.debug("Scan response items count: %d", len(response.get("Items", [])))
            
            items = response.get("Items", [])
            for item in items:
                question_id = item.get("question_id")
                question = item.get("question_text")
                business_unit = item.get("business_unit")  # If your schema has this
                
                # Filter by role if business_unit attribute exists
                # If not, return all questions (you may need to add this attribute)
                if business_unit and business_unit != active_role:
                    continue
                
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
    
    logger.info("Total questions retrieved for role %s: %d", active_role, len(questions))
    return questions


def _log_access_attempt(
    request_id: str,
    user_id: str,
    user_email: str,
    user_groups: List[str],
    requested_role: Optional[str],
    timestamp: str
):
    """
    Log access attempt for audit trail.
    
    Args:
        request_id: AWS request ID
        user_id: User ID from JWT token
        user_email: User email from JWT token
        user_groups: List of user's Azure AD groups
        requested_role: Role being requested
        timestamp: ISO timestamp
    """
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
    questions_returned: Optional[int] = None
):
    """
    Log access result for audit trail.
    
    Args:
        request_id: AWS request ID
        user_id: User ID from JWT token
        requested_role: Role that was requested
        authorized: Whether access was granted
        reason: Reason for authorization decision
        duration_ms: Request duration in milliseconds
        questions_returned: Number of questions returned (if authorized)
    """
    logger.info("Access result", extra={
        "audit_event": "access_result",
        "request_id": request_id,
        "user_id": user_id,
        "requested_role": requested_role,
        "authorized": authorized,
        "reason": reason,
        "duration_ms": round(duration_ms, 2),
        "questions_returned": questions_returned,
        "timestamp": datetime.utcnow().isoformat()
    })


def _response(status: int, body: Dict) -> Dict:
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
