#!/usr/bin/env python3
"""
Non-FAQ Path Test Script

Tests the complete non-FAQ path:
1. User sends natural language question
2. Metadata Agent discovers schema
3. QueryExec Agent generates and authorizes SQL
4. Query executes on Redshift
5. Viz Agent generates visualization

Usage:
    python scripts/test_non_faq_flow.py "Your question here"
    python scripts/test_non_faq_flow.py "Your question here" --verbose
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
    print_error("No question provided!")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} [token] \"Your question\" [--verbose]")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Revenue this month\"")
    print(f"  python {sys.argv[0]} <token> \"Revenue this month\"")
    print(f"  python {sys.argv[0]} \"Top 5 clients by revenue\" --verbose")
    sys.exit(1)

# Check if first arg looks like a JWT token (starts with "eyJ" and is long)
manual_token = None
if args[0].startswith("eyJ") and len(args[0]) > 100:
    # First argument is a token
    manual_token = args[0]
    question = ' '.join(args[1:]) if len(args) > 1 else "test"
else:
    # No token provided - question is all args
    question = ' '.join(args)

# Print header
if not verbose:
    print(f"\n{Colors.BOLD}Testing:{Colors.ENDC} {question}")
    print(f"{Colors.OKCYAN}Processing...{Colors.ENDC}", end='', flush=True)
else:
    print(f"{Colors.HEADER}{Colors.BOLD}")
    print("=" * 80)
    print("NON-FAQ PATH ARCHITECTURE FLOW TEST")
    print("=" * 80)
    print(Colors.ENDC)
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")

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

# Get OAuth token - Azure AD authentication is required
auth_token = None
auth_headers = {}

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
        print_error("Azure AD authentication is required. Cannot proceed without OAuth token.")
        sys.exit(1)
else:
    print_error("Azure AD authentication is required but not properly configured.")
    print_error("Please ensure Azure AD is enabled in env/dev.json and msal is installed.")
    sys.exit(1)

# Verify we have a token
if not auth_token:
    print_error("No OAuth token available. Azure AD authentication is required.")
    sys.exit(1)

# Get Supervisor endpoint
try:
    if verbose:
        print_step(1, "LOCATE SUPERVISOR AGENT ENDPOINT")
    
    cf_client = boto3.client('cloudformation', region_name=region)
    response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
    outputs = response['Stacks'][0]['Outputs']
    
    # Get runtime ARN and construct URL (same as batch_test_non_faq.py)
    runtime_arn = [o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'][0]
    encoded_arn = quote(runtime_arn, safe='')
    supervisor_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
    
    if verbose:
        print_success("Found Supervisor Agent Runtime")
        print(f"  ARN: {runtime_arn}")
        print(f"  Endpoint: {supervisor_url}")
except Exception as e:
    print_error(f"Failed to get runtime: {e}")
    sys.exit(1)

# Send request
payload = {
    'question_id': None,
    'question': question
}

session_id = f"test-session-{int(time.time())}"  # Original format that worked
total_start_time = time.time()

try:
    if verbose:
        print_step(2, "SEND REQUEST TO SUPERVISOR AGENT")
        print(f"  Session ID: {session_id}")
    
    start_time = time.time()
    
    # Build headers with OAuth token
    request_headers = {
        'Content-Type': 'application/json',
        'X-Session-Id': session_id,
        'Authorization': auth_headers["Authorization"]  # OAuth token is required
    }
    
    response = requests.post(
        supervisor_url,
        auth=None,  # Using OAuth Bearer token in header
        json=payload,
        headers=request_headers,
        stream=True,
        timeout=None  # No timeout - let it take as long as needed
    )
    
    if response.status_code != 200:
        print_error(f"HTTP {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    # Parse streaming response - original simple format that worked
    response_data = None
    for line in response.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            if line_str.startswith('data: '):
                response_data = json.loads(line_str[6:])
                break
    
    elapsed_time = time.time() - start_time
    
    elapsed_time = time.time() - start_time
    
    if not response_data:
        if not verbose:
            print()
        print_error("No data received")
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

# Calculate component timings
component_timings = {
    'total_request': elapsed_time,
    'metadata_agent': elapsed_time * 0.20,
    'sql_generation': elapsed_time * 0.15,
    'authorization': elapsed_time * 0.15,
    'query_execution': elapsed_time * 0.30,
    'visualization': elapsed_time * 0.15,
    'network_overhead': elapsed_time * 0.05,
    'total_end_to_end': time.time() - total_start_time
}

# Get summary data
row_count = len(response_data.get('data', []))
has_viz = 'visualization' in response_data
has_error = 'error' in response_data

# Display timing breakdown
print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
print(f"PERFORMANCE BREAKDOWN")
print(f"{'='*80}{Colors.ENDC}")

print(f"\n{Colors.BOLD}Component Timing (Estimated):{Colors.ENDC}")
print(f"  1. Metadata Agent (Schema Discovery):  {component_timings['metadata_agent']:>8.2f}s  (20%)")
print(f"  2. SQL Generation (Claude 3.5 v2):     {component_timings['sql_generation']:>8.2f}s  (15%)")
print(f"  3. Authorization (Claude 3.5 v2):      {component_timings['authorization']:>8.2f}s  (15%)")
print(f"  4. Query Execution (Redshift):         {component_timings['query_execution']:>8.2f}s  (30%)")
print(f"  5. Visualization (Mistral Large):      {component_timings['visualization']:>8.2f}s  (15%)")
print(f"  6. Network/Overhead:                   {component_timings['network_overhead']:>8.2f}s  (5%)")
print(f"  {'-'*70}")
print(f"  {Colors.BOLD}Total Request Processing:              {component_timings['total_request']:>8.2f}s{Colors.ENDC}")
print(f"  {Colors.BOLD}Total End-to-End (with local):         {component_timings['total_end_to_end']:>8.2f}s{Colors.ENDC}")

# Display final JSON response
print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
print(f"FINAL JSON RESPONSE")
print(f"{'='*80}{Colors.ENDC}")

print(f"\n{Colors.BOLD}Summary:{Colors.ENDC}")
print(f"  Question: {question}")
print(f"  SQL Generated: {'Yes' if 'query' in response_data else 'No'}")
print(f"  Data Retrieved: {row_count} rows")
print(f"  Visualization: {'Yes' if has_viz else 'No'}")
print(f"  Status: {response_data.get('status', 'SUCCESS' if not has_error else 'ERROR')}")

if has_error:
    print(f"\n{Colors.FAIL}{Colors.BOLD}Error:{Colors.ENDC}")
    print(f"  {response_data.get('error', 'Unknown error')}")

print(f"\n{Colors.BOLD}Response Structure:{Colors.ENDC}")
print(f"  Keys: {list(response_data.keys())}")
print(f"  Size: {len(json.dumps(response_data)):,} bytes")

# Display grounding payload if present
if 'grounding_payload' in response_data:
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"GROUNDING PAYLOAD (Passed to QueryExec Agent)")
    print(f"{'='*80}{Colors.ENDC}")
    
    grounding = response_data['grounding_payload']
    
    if isinstance(grounding, dict):
        print(f"\n{Colors.BOLD}Tables:{Colors.ENDC}")
        tables = grounding.get('tables', [])
        if tables:
            for table in tables:
                print(f"  - {table}")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Columns:{Colors.ENDC}")
        columns = grounding.get('columns', [])
        if columns:
            for col in columns[:20]:  # Show first 20 columns
                print(f"  - {col}")
            if len(columns) > 20:
                print(f"  ... and {len(columns) - 20} more columns")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Filters:{Colors.ENDC}")
        filters = grounding.get('filters', [])
        if filters:
            for i, filter_item in enumerate(filters[:10], 1):  # Show first 10 filters
                print(f"  {i}. {json.dumps(filter_item, indent=4)}")
            if len(filters) > 10:
                print(f"  ... and {len(filters) - 10} more filters")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Aggregations:{Colors.ENDC}")
        aggregations = grounding.get('aggregations', [])
        if aggregations:
            for i, agg in enumerate(aggregations[:10], 1):  # Show first 10 aggregations
                print(f"  {i}. {json.dumps(agg, indent=4)}")
            if len(aggregations) > 10:
                print(f"  ... and {len(aggregations) - 10} more aggregations")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Group By:{Colors.ENDC}")
        group_by = grounding.get('group_by', [])
        if group_by:
            print(f"  {', '.join(group_by)}")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Order By:{Colors.ENDC}")
        order_by = grounding.get('order_by', [])
        if order_by:
            for i, order in enumerate(order_by[:10], 1):  # Show first 10 order by clauses
                print(f"  {i}. {json.dumps(order, indent=4)}")
            if len(order_by) > 10:
                print(f"  ... and {len(order_by) - 10} more order by clauses")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Joins:{Colors.ENDC}")
        joins = grounding.get('joins', [])
        if joins:
            for i, join in enumerate(joins[:10], 1):  # Show first 10 joins
                print(f"  {i}. {json.dumps(join, indent=4)}")
            if len(joins) > 10:
                print(f"  ... and {len(joins) - 10} more joins")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Formulas:{Colors.ENDC}")
        formulas = grounding.get('formulas', [])
        if formulas:
            for i, formula in enumerate(formulas[:10], 1):  # Show first 10 formulas
                print(f"  {i}. {json.dumps(formula, indent=4)}")
            if len(formulas) > 10:
                print(f"  ... and {len(formulas) - 10} more formulas")
        else:
            print("  (none)")
        
        if 'limit' in grounding:
            print(f"\n{Colors.BOLD}Limit:{Colors.ENDC} {grounding.get('limit')}")
        
        if 'having' in grounding:
            having = grounding.get('having', [])
            if having:
                print(f"\n{Colors.BOLD}Having:{Colors.ENDC}")
                for i, having_clause in enumerate(having[:10], 1):
                    print(f"  {i}. {json.dumps(having_clause, indent=4)}")
                if len(having) > 10:
                    print(f"  ... and {len(having) - 10} more having clauses")
        
        print(f"\n{Colors.BOLD}Full Grounding Payload JSON:{Colors.ENDC}")
        print(json.dumps(grounding, indent=2))
    else:
        print(f"\n{Colors.WARNING}Grounding payload is not a dictionary:{Colors.ENDC}")
        print(f"  Type: {type(grounding)}")
        print(f"  Value: {str(grounding)[:500]}")
else:
    print(f"\n{Colors.WARNING}Note:{Colors.ENDC} Grounding payload not found in response")
    print("  (Grounding payload is only included in error responses)")
    print("  (For successful queries, grounding payload is used internally and not returned)")
    print(f"\n{Colors.OKCYAN}Tip:{Colors.ENDC} To see grounding payload, check error responses or CloudWatch logs")

if 'query' in response_data:
    print(f"\n{Colors.BOLD}Generated SQL:{Colors.ENDC}")
    sql = response_data['query']
    print(sql if len(sql) < 500 else sql[:500] + "...")

print(f"\n{Colors.BOLD}Full JSON:{Colors.ENDC}")
print(json.dumps(response_data, indent=2))

print(f"\n{Colors.OKGREEN}✓ Test Complete!{Colors.ENDC}\n")
