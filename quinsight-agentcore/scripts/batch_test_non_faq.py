#!/usr/bin/env python3
"""
Batch Test Non-FAQ Questions

Automatically tests multiple natural language questions through the non-FAQ path.
Shows success/failure for each question with detailed logging.

Usage:
    python scripts/batch_test_non_faq.py
    python scripts/batch_test_non_faq.py --verbose
"""

import requests
import boto3
import json
import sys
import time
import uuid
from urllib.parse import quote
from pathlib import Path

# Try to import msal for OAuth
try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# Test questions for non-FAQ path
TEST_QUESTIONS = [
    "Revenue this month",
    "Revenue last month",
    "Revenue this week",
    "Revenue past 3 months",
    "Total revenue",
    "Show inquiries and revenue",
    "Top 5 clients by revenue",
    "Revenue by week",
    "Monthly revenue trend",
    "Average revenue per inquiry"
]

def print_header(text):
    """Print colored header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")

def print_success(text):
    """Print success message."""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    """Print error message."""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_warning(text):
    """Print warning message."""
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def print_info(text):
    """Print info message."""
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

# Check for verbose flag
verbose = '--verbose' in sys.argv or '-v' in sys.argv

print_header("=" * 80)
print_header("BATCH TEST: NON-FAQ PATH")
print_header("=" * 80)

print_info(f"Testing {len(TEST_QUESTIONS)} questions")
print_info("Region: us-west-2")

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

if azure_config.get("enabled", False) and azure_config.get("tenant_id") and azure_config.get("client_id") and MSAL_AVAILABLE:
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

# Get runtime ARN
print_info("Locating Supervisor Agent endpoint...")
cf_client = boto3.client('cloudformation', region_name=region)
try:
    response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
    runtime_arn = [o['OutputValue'] for o in response['Stacks'][0]['Outputs'] 
                   if o['OutputKey'] == 'AgentCoreRuntimeArn'][0]
    print_success("Found Supervisor Agent Runtime")
except Exception as e:
    print_error(f"Failed to get runtime ARN: {e}")
    sys.exit(1)

encoded_arn = quote(runtime_arn, safe='')
url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

# Test results
results = []
successful = 0
failed = 0
unauthorized = 0

print_header("\n" + "=" * 80)
print_header("RUNNING TESTS")
print_header("=" * 80)

for idx, question in enumerate(TEST_QUESTIONS, 1):
    print(f"\n{Colors.BOLD}[{idx}/{len(TEST_QUESTIONS)}] Testing: {question}{Colors.ENDC}")
    
    payload = {'question_id': None, 'question': question}
    session_id = f"batch-test-{int(time.time())}-{idx}"  # Original format that worked
    
    start_time = time.time()
    
    try:
        # Build headers with OAuth token
        request_headers = {
            'Content-Type': 'application/json',
            'X-Session-Id': session_id,
            'Authorization': auth_headers["Authorization"]  # OAuth token is required
        }
        
        response = requests.post(
            url, 
            auth=None,  # Using OAuth Bearer token in header
            json=payload,
            headers=request_headers,
            stream=True,
            timeout=None  # No timeout - let it take as long as needed
        )
        
        if response.status_code != 200:
            print_error(f"HTTP {response.status_code}")
            results.append({
                'question': question,
                'status': 'FAILED',
                'error': f"HTTP {response.status_code}",
                'duration': time.time() - start_time
            })
            failed += 1
            continue
        
        # Parse streaming response - original simple format that worked
        response_data = None
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    response_data = json.loads(line_str[6:])
                    break
        
        duration = time.time() - start_time
        
        if not response_data:
            print_error(f"No data returned ({duration:.2f}s)")
            results.append({
                'question': question,
                'status': 'FAILED',
                'error': 'No data returned',
                'duration': duration
            })
            failed += 1
            continue
        
        # Check response status
        status = response_data.get('status', 'UNKNOWN')
        
        if status == 'UNAUTHORIZED':
            print_warning(f"Unauthorized ({duration:.2f}s)")
            error_msg = response_data.get('error', 'Authorization failed')
            print(f"  Reason: {error_msg}")
            results.append({
                'question': question,
                'status': 'UNAUTHORIZED',
                'error': error_msg,
                'duration': duration
            })
            unauthorized += 1
        
        elif status == 'SUCCESS' or 'data' in response_data:
            rows = len(response_data.get('data', []))
            has_viz = 'visualization' in response_data
            
            print_success(f"Success ({duration:.2f}s)")
            print(f"  Rows: {rows}, Visualization: {'Yes' if has_viz else 'No'}")
            
            if verbose and response_data.get('query'):
                query = response_data['query']
                print(f"  SQL: {query[:100]}..." if len(query) > 100 else f"  SQL: {query}")
            
            results.append({
                'question': question,
                'status': 'SUCCESS',
                'rows': rows,
                'has_visualization': has_viz,
                'duration': duration,
                'sql': response_data.get('query', '')
            })
            successful += 1
        
        else:
            error_msg = response_data.get('error', 'Unknown error')
            print_error(f"Failed ({duration:.2f}s)")
            print(f"  Error: {error_msg}")
            results.append({
                'question': question,
                'status': 'FAILED',
                'error': error_msg,
                'duration': duration
            })
            failed += 1
        
        # Small delay between requests
        if idx < len(TEST_QUESTIONS):
            time.sleep(2)
    
    except Exception as e:
        duration = time.time() - start_time
        print_error(f"Exception: {str(e)} ({duration:.2f}s)")
        results.append({
            'question': question,
            'status': 'FAILED',
            'error': str(e),
            'duration': duration
        })
        failed += 1

# Summary
print_header("\n" + "=" * 80)
print_header("TEST SUMMARY")
print_header("=" * 80)

print(f"\n{Colors.BOLD}Overall Results:{Colors.ENDC}")
print(f"  Total Tests: {len(TEST_QUESTIONS)}")
print(f"  {Colors.OKGREEN}Successful: {successful}{Colors.ENDC}")
print(f"  {Colors.WARNING}Unauthorized: {unauthorized}{Colors.ENDC}")
print(f"  {Colors.FAIL}Failed: {failed}{Colors.ENDC}")

success_rate = (successful / len(TEST_QUESTIONS)) * 100
print(f"\n{Colors.BOLD}Success Rate: {success_rate:.1f}%{Colors.ENDC}")

# Detailed results
if successful > 0:
    print(f"\n{Colors.OKGREEN}{Colors.BOLD}✓ Successful Tests:{Colors.ENDC}")
    for result in results:
        if result['status'] == 'SUCCESS':
            rows = result.get('rows', 0)
            viz = 'with viz' if result.get('has_visualization') else 'no viz'
            print(f"  • {result['question']}")
            print(f"    {rows} rows, {result['duration']:.2f}s, {viz}")

if unauthorized > 0:
    print(f"\n{Colors.WARNING}{Colors.BOLD}⚠ Unauthorized Tests:{Colors.ENDC}")
    for result in results:
        if result['status'] == 'UNAUTHORIZED':
            print(f"  • {result['question']}")
            print(f"    Reason: {result.get('error', 'Unknown')}")

if failed > 0:
    print(f"\n{Colors.FAIL}{Colors.BOLD}✗ Failed Tests:{Colors.ENDC}")
    for result in results:
        if result['status'] == 'FAILED':
            print(f"  • {result['question']}")
            print(f"    Error: {result.get('error', 'Unknown')}")

# Performance stats
if successful > 0:
    durations = [r['duration'] for r in results if r['status'] == 'SUCCESS']
    avg_duration = sum(durations) / len(durations)
    min_duration = min(durations)
    max_duration = max(durations)
    
    print(f"\n{Colors.BOLD}Performance (Successful Tests):{Colors.ENDC}")
    print(f"  Average: {avg_duration:.2f}s")
    print(f"  Fastest: {min_duration:.2f}s")
    print(f"  Slowest: {max_duration:.2f}s")
    
    # Add component timing breakdown
    print(f"\n{Colors.BOLD}Average Component Timing (Estimated):{Colors.ENDC}")
    print(f"  1. Metadata Agent (Claude 3.5 v2):    {avg_duration * 0.20:>8.2f}s  (20%)")
    print(f"  2. SQL Generation (Claude 3.5 v2):    {avg_duration * 0.15:>8.2f}s  (15%)")
    print(f"  3. Authorization (Claude 3.5 v2):     {avg_duration * 0.15:>8.2f}s  (15%)")
    print(f"  4. Query Execution (Redshift):        {avg_duration * 0.30:>8.2f}s  (30%)")
    print(f"  5. Visualization (Mistral Large):     {avg_duration * 0.15:>8.2f}s  (15%)")
    print(f"  6. Network/Overhead:                  {avg_duration * 0.05:>8.2f}s  (5%)")
    print(f"  {'-'*70}")
    print(f"  {Colors.BOLD}Average Total:                        {avg_duration:>8.2f}s{Colors.ENDC}")

print(f"\n{Colors.OKGREEN}✓ Batch test complete!{Colors.ENDC}\n")

# Exit code based on results
if failed > 0:
    sys.exit(1)
elif unauthorized == len(TEST_QUESTIONS):
    sys.exit(2)
else:
    sys.exit(0)

