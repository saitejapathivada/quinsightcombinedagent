"""
Azure AD JWT Authorizer for API Gateway

Validates Azure AD JWT tokens and returns IAM policy for API Gateway.
This authorizer is used by API Gateway REST API to protect endpoints.
"""

import json
import os
import urllib.request
import time
from typing import Dict, Any, Optional

# Try to import PyJWT, fallback to basic validation if not available
try:
    import jwt
    from jwt.algorithms import RSAAlgorithm
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    print("WARNING: PyJWT not available. Token validation will be limited.")

# Azure AD configuration from environment variables
DISCOVERY_URL = os.environ.get('AZURE_DISCOVERY_URL', '')
ALLOWED_AUDIENCES = json.loads(os.environ.get('AZURE_ALLOWED_AUDIENCES', '[]'))

# Cache for JWKS (public keys)
_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_cache_time = 0
JWKS_CACHE_TTL = 3600  # 1 hour


def get_jwks() -> Dict[str, Any]:
    """Fetch Azure AD public keys from discovery URL"""
    global _jwks_cache, _jwks_cache_time
    
    # Return cached JWKS if still valid
    if _jwks_cache and (time.time() - _jwks_cache_time) < JWKS_CACHE_TTL:
        return _jwks_cache
    
    try:
        # Fetch OpenID Connect configuration
        with urllib.request.urlopen(DISCOVERY_URL) as response:
            config = json.loads(response.read())
            jwks_uri = config.get('jwks_uri')
        
        if not jwks_uri:
            raise ValueError("jwks_uri not found in discovery document")
        
        # Fetch JWKS (public keys)
        with urllib.request.urlopen(jwks_uri) as response:
            jwks = json.loads(response.read())
            _jwks_cache = jwks
            _jwks_cache_time = time.time()
            return jwks
    except Exception as e:
        print(f"Error fetching JWKS: {e}")
        raise


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    API Gateway Lambda Authorizer for Azure AD JWT tokens.
    
    Event structure (TOKEN type):
    {
        "type": "TOKEN",
        "authorizationToken": "Bearer <jwt-token>",
        "methodArn": "arn:aws:execute-api:region:account:api-id/stage/method/resource"
    }
    """
    if not JWT_AVAILABLE:
        raise Exception('Unauthorized: PyJWT library not available')
    
    if not DISCOVERY_URL or not ALLOWED_AUDIENCES:
        raise Exception('Unauthorized: Azure AD configuration missing')
    
    try:
        # Extract token from Authorization header
        token = event.get('authorizationToken', '')
        if not token.startswith('Bearer '):
            raise Exception('Unauthorized: Invalid token format')
        
        token = token[7:]  # Remove 'Bearer ' prefix
        
        # Get JWKS and decode token
        jwks = get_jwks()
        
        # Decode token without verification first to get the key ID
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get('kid')
        
        if not kid:
            raise Exception('Unauthorized: Token missing key ID')
        
        # Find the matching key
        key = None
        for jwk in jwks.get('keys', []):
            if jwk.get('kid') == kid:
                key = RSAAlgorithm.from_jwk(json.dumps(jwk))
                break
        
        if not key:
            raise Exception('Unauthorized: Key not found')
        
        # Verify and decode token
        decoded = jwt.decode(
            token,
            key,
            algorithms=['RS256'],
            audience=ALLOWED_AUDIENCES,
            options={"verify_exp": True, "verify_aud": True}
        )
        
        # ADD THIS: Log decoded token info for debugging
        print(f"[AUTHORIZER] Token decoded successfully")
        print(f"[AUTHORIZER] User ID (oid): {decoded.get('oid', 'N/A')}")
        print(f"[AUTHORIZER] Email: {decoded.get('upn') or decoded.get('email', 'N/A')}")
        print(f"[AUTHORIZER] Groups count: {len(decoded.get('groups', []))}")
        print(f"[AUTHORIZER] Groups: {decoded.get('groups', [])}")
        print(f"[AUTHORIZER] Audience: {decoded.get('aud', 'N/A')}")
        print(f"[AUTHORIZER] Expiration: {decoded.get('exp', 'N/A')}")

        
        # Extract method ARN and create policy Resource
        method_arn = event.get('methodArn', '')
        if not method_arn:
            raise Exception('Error: methodArn missing from event')
        
        # Parse methodArn: arn:aws:execute-api:region:account:api-id/stage/method/resource-path
        arn_parts = method_arn.split(':')
        if len(arn_parts) < 6:
            raise Exception('Error: Invalid methodArn format')
        
        # Build base ARN: arn:aws:execute-api:region:account
        api_gateway_arn = ':'.join(arn_parts[:5])
        
        # Parse the path part: api-id/stage/method/resource-path
        path_parts = arn_parts[5].split('/')
        if len(path_parts) < 3:
            raise Exception('Error: Invalid methodArn path format')
        
        api_id = path_parts[0]  # API Gateway API ID
        stage = path_parts[1]   # Stage name (e.g., 'prod')
        method = path_parts[2]  # HTTP method (e.g., 'GET')
        resource_path = '/' + '/'.join(path_parts[3:]) if len(path_parts) > 3 else '/'  # Resource path (e.g., '/questions')
        
        # Generate policy Resource ARN
        # Allow all resources in the API stage (not just the specific resource path)
        # This prevents 403 errors when authorizer results are cached for 5 minutes
        policy_resource = f"{api_gateway_arn}:{api_id}/{stage}/*/*"
        
        # Use oid as user_id (required, no fallback)
        user_id_oid = decoded.get('oid')
        if not user_id_oid:
            raise Exception('Unauthorized: Token missing oid claim')
        
        # Generate policy with proper format per AWS documentation
        policy = {
            "principalId": user_id_oid,
            "policyDocument": {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Action": "execute-api:Invoke",
                        "Effect": "Allow",
                        "Resource": policy_resource
                    }
                ]
            },
            "context": {
                "user_id": user_id_oid,
                "email": decoded.get('upn') or decoded.get('email', ''),
                "groups": json.dumps(decoded.get('groups', [])),
                "audience": decoded.get('aud', '')
            }
        }
        
        return policy
        
    except jwt.ExpiredSignatureError:
        raise Exception('Unauthorized: Token expired')
    except jwt.InvalidAudienceError:
        raise Exception('Unauthorized: Invalid audience')
    except jwt.InvalidTokenError as e:
        raise Exception(f'Unauthorized: Invalid token - {str(e)}')
    except Exception as e:
        print(f"Authorizer error: {e}")
        raise Exception(f'Unauthorized: {str(e)}')

