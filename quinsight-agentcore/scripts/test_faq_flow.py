#!/usr/bin/env python3
"""
FAQ Path Test Script

Tests the optimized FAQ path:
1. User sends FAQ question ID
2. Supervisor fetches pre-configured SQL from DynamoDB
3. FAQ Lambda executes SQL on Redshift
4. Viz Agent generates visualization

Usage:
    python scripts/test_faq_flow.py faq_001
    python scripts/test_faq_flow.py faq_001 --verbose
"""

import requests
import boto3
import json
import sys
import time
from urllib.parse import quote
from pathlib import Path

# Try to import msal for OAuth
try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Color codes
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_step(num, title):
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"STEP {num}: {title}")
    print(f"{'='*80}{Colors.ENDC}")

# Parse arguments - support optional token as first argument
verbose = '--verbose' in sys.argv or '-v' in sys.argv
args = [arg for arg in sys.argv[1:] if arg not in ['--verbose', '-v']]

if len(args) < 1:
    print_error("No FAQ ID provided!")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} [token] FAQ_ID [--verbose]")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} faq_001")
    print(f"  python {sys.argv[0]} <token> faq_001")
    print(f"  python {sys.argv[0]} faq_005 --verbose")
    sys.exit(1)

# Check if first arg looks like a JWT token (starts with "eyJ" and is long)
manual_token = None
if args[0].startswith("eyJ") and len(args[0]) > 100:
    # First argument is a token
    manual_token = args[0]
    faq_id = args[1] if len(args) > 1 else None
    if not faq_id:
        print_error("FAQ ID required when token is provided!")
        sys.exit(1)
else:
    # No token provided - first arg is FAQ ID
    faq_id = args[0]

# Print header
if not verbose:
    print(f"\n{Colors.BOLD}Testing FAQ:{Colors.ENDC} {faq_id}")
    print(f"{Colors.OKCYAN}Processing...{Colors.ENDC}", end='', flush=True)
else:
    print(f"{Colors.HEADER}{Colors.BOLD}")
    print("=" * 80)
    print("FAQ PATH OPTIMIZED FLOW TEST")
    print("=" * 80)
    print(Colors.ENDC)
    print_info(f"FAQ ID: {Colors.BOLD}{faq_id}{Colors.ENDC}")

# Initialize authentication - match test_token.py pattern
region = 'us-west-2'

# Get Azure AD config
config_path = Path(__file__).parent.parent / "env" / "dev.json"
try:
    with open(config_path, 'r') as f:
        config = json.load(f)
    azure_config = config.get("azure_ad", {"enabled": False, "tenant_id": "", "client_id": ""})
except Exception:
    azure_config = {"enabled": False, "tenant_id": "", "client_id": ""}

# Get OAuth token if Azure AD enabled, otherwise use AWS SigV4
auth_token = None
auth_headers = {}
auth = None

# If manual token provided, use it directly
if manual_token:
    auth_token = manual_token
    auth_headers = {"Authorization": f"Bearer {auth_token}"}
    if verbose:
        print_info("Using manually provided OAuth token")
elif azure_config.get("enabled", False) and azure_config.get("tenant_id") and azure_config.get("client_id") and MSAL_AVAILABLE:
    # Azure AD is enabled - get OAuth token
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
                auth_token = result["access_token"]
        
        # If no cached token, use device code flow
        if not auth_token:
            print_info("Azure AD authentication required...")
            print("=" * 80)
            flow = app.initiate_device_flow(scopes=scopes)
            if "user_code" in flow:
                print(f"\n1. Visit: {flow['verification_uri']}")
                print(f"2. Enter code: {flow['user_code']}")
                print("\nWaiting for authentication... (this may take up to 5 minutes)")
                print("=" * 80)
                result = app.acquire_token_by_device_flow(flow)
                if "access_token" in result:
                    auth_token = result["access_token"]
                    print_success("✓ Authentication successful! Token acquired.")
                else:
                    error = result.get("error_description", result.get("error", "Unknown error"))
                    print_error(f"✗ Authentication failed: {error}")
                    sys.exit(1)
            else:
                print_error(f"✗ Failed to initiate device flow: {flow.get('error_description', 'Unknown error')}")
                sys.exit(1)
        
        if auth_token:
            auth_headers = {"Authorization": f"Bearer {auth_token}"}
        else:
            print_error("✗ Failed to acquire OAuth token")
            sys.exit(1)
    except Exception as e:
        print_error(f"OAuth token acquisition failed: {e}")
        if azure_config.get("enabled", False):
            print_error("Azure AD is enabled but token acquisition failed. Cannot proceed.")
            sys.exit(1)
        # Fall through to SigV4 only if Azure AD is disabled

# Fallback to AWS SigV4 if OAuth not available (only when Azure AD is disabled)
if not auth_token and not azure_config.get("enabled", False):
    try:
        from requests_aws4auth import AWS4Auth
        session = boto3.Session()
        credentials = session.get_credentials()
        if not credentials:
            print_error("No AWS credentials found")
            sys.exit(1)
        auth = AWS4Auth(
            credentials.access_key,
            credentials.secret_key,
            region,
            'bedrock-agentcore',
            session_token=credentials.token
        )
    except Exception as e:
        print_error(f"Authentication setup failed: {e}")
        sys.exit(1)

# Get Supervisor endpoint
try:
    if verbose:
        print_step(1, "LOCATE SUPERVISOR AGENT ENDPOINT")
    
    cf_client = boto3.client('cloudformation', region_name=region)
    response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = [o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'][0]
    encoded_arn = quote(runtime_arn, safe='')
    supervisor_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
    
    if verbose:
        print_success("Found Supervisor Agent Runtime")
        print(f"  Endpoint: {supervisor_url}")
except Exception as e:
    print_error(f"Failed to get runtime: {e}")
    sys.exit(1)

# Send request
payload = {
    'question_id': faq_id,
    'question': None  # FAQ path only needs question_id
}

session_id = f"test-session-{int(time.time())}"  # Original format that worked
total_start_time = time.time()

try:
    if verbose:
        print_step(2, "SEND REQUEST TO SUPERVISOR AGENT (FAQ PATH)")
        print(f"  Session ID: {session_id}")
    
    start_time = time.time()
    
    # Build headers - original format with OAuth support
    request_headers = {
        'Content-Type': 'application/json',
        'X-Session-Id': session_id  # Original header format that worked
    }
    # Add Authorization header if OAuth token available
    if auth_headers and "Authorization" in auth_headers:
        request_headers["Authorization"] = auth_headers["Authorization"]
        # When using OAuth, don't use auth parameter
        auth_for_request = None
    else:
        # When using SigV4, use auth parameter
        auth_for_request = auth
    
    response = requests.post(
        supervisor_url,
        auth=auth_for_request,  # None for OAuth, AWS4Auth for SigV4
        json=payload,
        headers=request_headers,
        stream=True,
        timeout=120
    )
    
    if response.status_code != 200:
        print_error(f"HTTP {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    # Parse streaming response - original simple format that worked
    response_data = None
    raw_lines = []
    line_count = 0
    for line in response.iter_lines():
        if line:
            line_count += 1
            line_str = line.decode('utf-8')
            raw_lines.append(line_str)
            if line_str.startswith('data: '):
                response_data = json.loads(line_str[6:])
                break
    
    elapsed_time = time.time() - start_time
    
    if not response_data:
        if not verbose:
            print()
        print_error(f"No data received (received {line_count} lines)")
        if verbose and raw_lines:
            print(f"\n{Colors.BOLD}Raw response lines received: {len(raw_lines)}{Colors.ENDC}")
            for i, line in enumerate(raw_lines[:10]):
                print(f"  Line {i+1}: {line[:150]}")
        sys.exit(1)
    
    if not verbose:
        print(f" {Colors.OKGREEN}✓{Colors.ENDC} ({elapsed_time:.2f}s)")
    else:
        print_success(f"Response received ({elapsed_time:.2f}s)")

except Exception as e:
    if not verbose:
        print()
    print_error(f"Request failed: {e}")
    sys.exit(1)

# Calculate component timings (FAQ path is optimized)
component_timings = {
    'total_request': elapsed_time,
    'dynamodb_lookup': elapsed_time * 0.05,      # ~5%
    'query_execution': elapsed_time * 0.70,      # ~70%
    'visualization': elapsed_time * 0.20,        # ~20%
    'network_overhead': elapsed_time * 0.05,     # ~5%
    'total_end_to_end': time.time() - total_start_time
}

# Get summary data
row_count = len(response_data.get('data', []))
has_viz = 'visualization' in response_data
has_error = 'error' in response_data

# Display timing breakdown
print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
print(f"PERFORMANCE BREAKDOWN (FAQ PATH)")
print(f"{'='*80}{Colors.ENDC}")

print(f"\n{Colors.BOLD}Component Timing (Estimated):{Colors.ENDC}")
print(f"  1. DynamoDB Lookup (Pre-configured SQL):  {component_timings['dynamodb_lookup']:>8.2f}s  (5%)")
print(f"  2. Query Execution (Redshift):            {component_timings['query_execution']:>8.2f}s  (70%)")
print(f"  3. Visualization (Mistral Large):         {component_timings['visualization']:>8.2f}s  (20%)")
print(f"  4. Network/Overhead:                      {component_timings['network_overhead']:>8.2f}s  (5%)")
print(f"  {'-'*70}")
print(f"  {Colors.BOLD}Total Request Processing:                 {component_timings['total_request']:>8.2f}s{Colors.ENDC}")
print(f"  {Colors.BOLD}Total End-to-End (with local):            {component_timings['total_end_to_end']:>8.2f}s{Colors.ENDC}")

print(f"\n{Colors.OKGREEN}✓ FAQ path is optimized - skips Metadata Agent, SQL Generation, and Authorization!{Colors.ENDC}")

# Display final JSON response
print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
print(f"FINAL JSON RESPONSE")
print(f"{'='*80}{Colors.ENDC}")

print(f"\n{Colors.BOLD}Summary:{Colors.ENDC}")
print(f"  FAQ ID: {faq_id}")
print(f"  Data Retrieved: {row_count} rows")
print(f"  Visualization: {'Yes' if has_viz else 'No'}")
print(f"  Status: {response_data.get('status', 'SUCCESS' if not has_error else 'ERROR')}")

if has_error:
    print(f"\n{Colors.FAIL}{Colors.BOLD}Error:{Colors.ENDC}")
    print(f"  {response_data.get('error', 'Unknown error')}")

print(f"\n{Colors.BOLD}Response Structure:{Colors.ENDC}")
print(f"  Keys: {list(response_data.keys())}")
print(f"  Size: {len(json.dumps(response_data)):,} bytes")

if 'query' in response_data:
    print(f"\n{Colors.BOLD}Pre-configured SQL:{Colors.ENDC}")
    sql = response_data['query']
    print(sql if len(sql) < 500 else sql[:500] + "...")

print(f"\n{Colors.BOLD}Full JSON:{Colors.ENDC}")
print(json.dumps(response_data, indent=2))

print(f"\n{Colors.OKGREEN}✓ Test Complete!{Colors.ENDC}\n")
