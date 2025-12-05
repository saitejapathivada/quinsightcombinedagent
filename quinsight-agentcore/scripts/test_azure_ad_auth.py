"""
Test Azure AD Authentication with AgentCore Runtime

This script demonstrates how to:
1. Authenticate with Azure AD using MSAL for Python
2. Get an access token from Azure AD
3. Call the AgentCore Runtime endpoint with the JWT token

Prerequisites:
- pip install msal requests
- Azure AD app registration configured
- AgentCore Runtime deployed with Azure AD authorizer enabled

Usage:
    python scripts/test_azure_ad_auth.py --question "Show me top 10 vendors by revenue"
    python scripts/test_azure_ad_auth.py --question-id faq_001
"""

import json
import sys
import argparse
import requests
from pathlib import Path
from typing import Optional, Dict, Any
import msal

# Load configuration directly from env/dev.json
_config_path = Path(__file__).parent.parent / "env" / "dev.json"
with open(_config_path, 'r') as f:
    _config = json.load(f)

def get_azure_ad_config():
    """Get Azure AD configuration from env/dev.json"""
    return _config.get("azure_ad", {"enabled": False, "tenant_id": "", "client_id": ""})


def get_access_token(
    tenant_id: str,
    client_id: str,
    redirect_uri: str = "http://localhost:8080"
) -> Optional[str]:
    """
    Authenticate with Azure AD and get an access token.
    
    Args:
        tenant_id: Azure AD tenant ID
        client_id: Azure AD client ID (application ID)
        redirect_uri: Redirect URI configured in Azure AD app registration
    
    Returns:
        Access token string, or None if authentication failed
    """
    # MSAL configuration
    authority = f"https://login.microsoftonline.com/{tenant_id}"
    
    # Create MSAL app instance
    app = msal.PublicClientApplication(
        client_id=client_id,
        authority=authority,
    )
    
    # Scopes - using the API scope format from the reference implementation
    scopes = [f"api://{client_id}/Quinstreet.Read"]
    
    print("Attempting to authenticate with Azure AD...")
    print(f"Authority: {authority}")
    print(f"Client ID: {client_id}")
    print(f"Scopes: {scopes}")
    
    # Try to get token from cache first
    accounts = app.get_accounts()
    if accounts:
        print(f"Found {len(accounts)} cached account(s)")
        result = app.acquire_token_silent(scopes, account=accounts[0])
        if result and "access_token" in result:
            print("Successfully acquired token from cache")
            return result["access_token"]
    
    # Use device code flow for command-line scripts (better for headless environments)
    print("\nInitiating device code flow...")
    flow = app.initiate_device_flow(scopes=scopes)
    
    if "user_code" not in flow:
        print(f"✗ Failed to initiate device flow: {flow.get('error_description', 'Unknown error')}")
        return None
    
    print("\n" + "=" * 80)
    print("To authenticate, please:")
    print(f"1. Visit: {flow['verification_uri']}")
    print(f"2. Enter code: {flow['user_code']}")
    print("=" * 80)
    print("\nWaiting for authentication...")
    
    result = app.acquire_token_by_device_flow(flow)
    if "access_token" in result:
        print("✓ Successfully authenticated with Azure AD")
        return result["access_token"]
    else:
        error = result.get("error_description", result.get("error", "Unknown error"))
        print(f"✗ Authentication failed: {error}")
        return None


def call_agent_runtime(
    runtime_arn: str,
    region: str,
    access_token: str,
    question: Optional[str] = None,
    question_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Call the AgentCore Runtime endpoint with JWT token.
    
    Args:
        runtime_arn: AgentCore Runtime ARN
        region: AWS region
        access_token: Azure AD access token (JWT)
        question: Natural language question (optional)
        question_id: FAQ question ID (optional)
    
    Returns:
        Response dictionary from the agent
    """
    # Construct the AgentCore endpoint URL
    encoded_runtime_arn = requests.utils.quote(runtime_arn, safe='')
    url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_runtime_arn}/invocations?qualifier=DEFAULT"
    
    # Build request payload
    payload = {}
    if question_id:
        payload["question_id"] = question_id
    if question:
        payload["question"] = question
    
    if not payload:
        raise ValueError("Either 'question' or 'question_id' must be provided")
    
    # Prepare headers with JWT token
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}",
        "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": f"test-session-{int(__import__('time').time())}",
    }
    
    print(f"\nCalling AgentCore Runtime...")
    print(f"URL: {url}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=60
        )
        
        response.raise_for_status()
        return response.json()
        
    except requests.exceptions.HTTPError as e:
        error_text = e.response.text if e.response else str(e)
        print(f"✗ HTTP Error: {e.response.status_code if e.response else 'Unknown'}")
        print(f"Response: {error_text}")
        raise
    except Exception as e:
        print(f"✗ Error calling agent: {str(e)}")
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Test Azure AD authentication with AgentCore Runtime"
    )
    parser.add_argument(
        "--question",
        type=str,
        help="Natural language question to ask the agent"
    )
    parser.add_argument(
        "--question-id",
        type=str,
        help="FAQ question ID (e.g., faq_001)"
    )
    parser.add_argument(
        "--region",
        type=str,
        default="us-west-2",
        help="AWS region (default: us-west-2)"
    )
    parser.add_argument(
        "--runtime-arn",
        type=str,
        help="AgentCore Runtime ARN (if not provided, will try to get from CloudFormation)"
    )
    
    args = parser.parse_args()
    
    if not args.question and not args.question_id:
        parser.error("Either --question or --question-id must be provided")
    
    # Load Azure AD configuration
    try:
        azure_config = get_azure_ad_config()
        tenant_id = azure_config.get("tenant_id")
        client_id = azure_config.get("client_id")
        enabled = azure_config.get("enabled", False)
        
        if not enabled:
            print("⚠ Warning: Azure AD is not enabled in configuration")
            print("Please set 'azure_ad.enabled' to true in env/dev.json")
            return
        
        if not tenant_id or not client_id:
            print("✗ Error: Azure AD tenant_id and client_id must be configured")
            print("Please update env/dev.json with your Azure AD configuration")
            return
            
    except Exception as e:
        print(f"✗ Error loading Azure AD configuration: {str(e)}")
        return
    
    # Get AgentCore Runtime ARN (must be provided via command line)
    runtime_arn = args.runtime_arn
    if not runtime_arn:
        print("✗ Error: AgentCore Runtime ARN not provided")
        print("Please provide --runtime-arn or deploy the runtime stack first")
        print("\nExample:")
        print("  python scripts/test_azure_ad_auth.py --runtime-arn arn:aws:bedrock-agentcore:... --question 'test'")
        return
    
    # Authenticate with Azure AD
    access_token = get_access_token(tenant_id, client_id)
    if not access_token:
        print("✗ Failed to get access token. Cannot proceed.")
        return
    
    # Call the agent runtime
    try:
        result = call_agent_runtime(
            runtime_arn=runtime_arn,
            region=args.region,
            access_token=access_token,
            question=args.question,
            question_id=args.question_id
        )
        
        print("\n" + "=" * 80)
        print("Agent Response:")
        print("=" * 80)
        print(json.dumps(result, indent=2, default=str))
        print("=" * 80)
        
    except Exception as e:
        print(f"\n✗ Failed to call agent: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()

