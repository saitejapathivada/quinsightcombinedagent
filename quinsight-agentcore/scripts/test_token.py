import requests
import sys
import time
import uuid
import urllib.parse
import json
from pathlib import Path

# Try to import msal for OAuth
try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Parse arguments - token is optional now
if len(sys.argv) < 2:
    print("Usage: python test_token.py [access-token] [question_id or question]")
    print("\nExamples:")
    print("  python test_token.py faq_001                    # Auto-get token")
    print("  python test_token.py <token> faq_001            # Use provided token")
    print("  python test_token.py \"Show me top 10 vendors\"  # Auto-get token")
    print("  python test_token.py <token> \"Show me top 10 vendors\"  # Use provided token")
    sys.exit(1)

# Check if first arg looks like a token (JWT format) or is a question/faq_id
first_arg = sys.argv[1].strip()
if first_arg.startswith("eyJ") and len(first_arg) > 100:
    # Looks like a JWT token
    token = first_arg
    question_arg_idx = 2
else:
    # No token provided - auto-get it
    token = None
    question_arg_idx = 1

runtime_arn = "arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor-CsMGXK5qRI"
region = "us-west-2"

# Auto-get token if not provided
if not token:
    print("=" * 80)
    print("AUTO-ACQUIRING OAUTH TOKEN")
    print("=" * 80)
    
    # Get Azure AD config
    config_path = Path(__file__).parent.parent / "env" / "dev.json"
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        azure_config = config.get("azure_ad", {"enabled": False, "tenant_id": "", "client_id": ""})
    except Exception:
        azure_config = {"enabled": False, "tenant_id": "", "client_id": ""}
    
    if azure_config.get("enabled", False) and azure_config.get("tenant_id") and azure_config.get("client_id") and MSAL_AVAILABLE:
        try:
            authority = f"https://login.microsoftonline.com/{azure_config['tenant_id']}"
            app = msal.PublicClientApplication(
                client_id=azure_config["client_id"],
                authority=authority,
            )
            scopes = [f"api://{azure_config['client_id']}/Quinstreet.Read"]
            
            # Try cached token first
            accounts = app.get_accounts()
            if accounts:
                result = app.acquire_token_silent(scopes, account=accounts[0])
                if result and "access_token" in result:
                    token = result["access_token"]
                    print("✓ Using cached OAuth token")
            
            # If no cached token, use device code flow
            if not token:
                print("\nAzure AD authentication required...")
                flow = app.initiate_device_flow(scopes=scopes)
                if "user_code" in flow:
                    print(f"Visit: {flow['verification_uri']}")
                    print(f"Enter code: {flow['user_code']}")
                    result = app.acquire_token_by_device_flow(flow)
                    if "access_token" in result:
                        token = result["access_token"]
                        print("✓ OAuth token acquired")
        except Exception as e:
            print(f"✗ OAuth token acquisition failed: {e}")
            print("Please provide token manually or check Azure AD configuration")
            sys.exit(1)
    else:
        print("✗ Azure AD not enabled or msal not available")
        print("Please provide token manually as first argument")
        sys.exit(1)
    
    if not token:
        print("✗ Failed to acquire OAuth token")
        sys.exit(1)

# Build payload - check question_arg_idx
if len(sys.argv) > question_arg_idx:
    question_arg = sys.argv[question_arg_idx]
    if question_arg.startswith("faq_"):
        payload = {"question_id": question_arg, "question": None}
        test_type = "FAQ"
    else:
        payload = {"question_id": None, "question": question_arg}
        test_type = "Natural Language"
else:
    payload = {"question_id": None, "question": "test"}
    test_type = "Default"

# Generate a session ID that's at least 33 characters (AWS requirement)
session_id = f"test-session-{int(time.time())}-{uuid.uuid4().hex[:16]}"

url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{urllib.parse.quote(runtime_arn, safe='')}/invocations?qualifier=DEFAULT"

print("\n" + "=" * 80)
print("AZURE AD AUTHORIZATION TEST")
print("=" * 80)
print(f"\nTest Type: {test_type}")
print(f"Token Source: {'Manual' if question_arg_idx == 2 else 'Auto-acquired'}")
print(f"Payload: {json.dumps(payload, indent=2)}")
print(f"\nEndpoint: {url}")

start_time = time.time()

try:
    response = requests.post(
        url,
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": session_id
        },
        stream=True,
        timeout=120
    )
    
    elapsed_time = time.time() - start_time
    
    print("\n" + "=" * 80)
    print("AUTHORIZATION STATUS")
    print("=" * 80)
    
    if response.status_code == 200:
        print("✓ Authorization: SUCCESS (Token validated by Azure AD)")
    elif response.status_code == 401:
        print("✗ Authorization: FAILED (Invalid or expired token)")
        print(f"Response: {response.text}")
        sys.exit(1)
    elif response.status_code == 403:
        print("✗ Authorization: FAILED (Token valid but insufficient permissions)")
        print(f"Response: {response.text}")
        sys.exit(1)
    else:
        print(f"⚠ Authorization: UNKNOWN (Status: {response.status_code})")
        print(f"Response: {response.text}")
        sys.exit(1)
    
    print(f"Response Time: {elapsed_time:.2f}s")
    
    # Parse streaming response
    print("\n" + "=" * 80)
    print("AGENT RESPONSE")
    print("=" * 80)
    
    response_data = None
    content_type = response.headers.get('content-type', '')
    
    if 'text/event-stream' in content_type or 'event-stream' in content_type:
        # Streaming response - collect all data chunks
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        response_data = json.loads(line_str[6:])
                        break
                    except json.JSONDecodeError:
                        continue
                elif line_str.strip() and not line_str.startswith(':'):
                    try:
                        response_data = json.loads(line_str)
                        break
                    except json.JSONDecodeError:
                        pass
    else:
        # Regular JSON response
        try:
            response_data = response.json()
        except:
            print(f"Error parsing JSON: {response.text}")
            sys.exit(1)
    
    if not response_data:
        print("✗ No response data received")
        sys.exit(1)
    
    # Display full agent response breakdown
    print("\n" + "-" * 80)
    print("SUPERVISOR AGENT RESPONSE")
    print("-" * 80)
    
    # Show query
    if 'query' in response_data:
        query = response_data.get('query')
        if query:
            print(f"\n📝 SQL Query:")
            print(f"   {query}")
        else:
            print(f"\n📝 SQL Query: None")
    
    # Show data
    if 'data' in response_data:
        data = response_data.get('data', [])
        print(f"\n📊 Query Results:")
        print(f"   Rows returned: {len(data)}")
        if data:
            print(f"   Sample (first row): {json.dumps(data[0], indent=2)}")
            if len(data) > 1:
                print(f"   ... and {len(data) - 1} more row(s)")
    
    # Show visualization
    if 'visualization' in response_data:
        viz = response_data.get('visualization')
        if viz:
            print(f"\n📈 Visualization:")
            print(f"   {json.dumps(viz, indent=2)}")
        else:
            print(f"\n📈 Visualization: None")
    
    # Show error if any
    if 'error' in response_data:
        error = response_data.get('error')
        print(f"\n❌ Error:")
        print(f"   {error}")
    
    # Show grounding payload if present (for non-FAQ path)
    if 'grounding_payload' in response_data:
        print(f"\n🔍 Grounding Payload (Metadata Agent):")
        print(f"   {json.dumps(response_data.get('grounding_payload'), indent=2)}")
    
    # Show full response
    print("\n" + "-" * 80)
    print("FULL RESPONSE JSON")
    print("-" * 80)
    print(json.dumps(response_data, indent=2, default=str))
    
    print("\n" + "=" * 80)
    print("✓ TEST COMPLETE")
    print("=" * 80)
    
except requests.exceptions.RequestException as e:
    print(f"\n✗ Request failed: {e}")
    sys.exit(1)
except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)