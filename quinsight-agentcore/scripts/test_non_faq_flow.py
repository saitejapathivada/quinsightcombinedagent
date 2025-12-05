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
from requests_aws4auth import AWS4Auth
import boto3
import json
import sys
import time
from urllib.parse import quote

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

# Parse arguments
verbose = '--verbose' in sys.argv or '-v' in sys.argv
args = [arg for arg in sys.argv[1:] if arg not in ['--verbose', '-v']]

if len(args) < 1:
    print_error("No question provided!")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Your question\" [--verbose]")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Revenue this month\"")
    print(f"  python {sys.argv[0]} \"Top 5 clients by revenue\" --verbose")
    sys.exit(1)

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

# Initialize AWS
session = boto3.Session()
credentials = session.get_credentials()
region = 'us-west-2'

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

session_id = f"test-session-{int(time.time())}"
total_start_time = time.time()

try:
    if verbose:
        print_step(2, "SEND REQUEST TO SUPERVISOR AGENT")
        print(f"  Session ID: {session_id}")
    
    start_time = time.time()
    
    response = requests.post(
        supervisor_url,
        auth=auth,
        json=payload,
        headers={
            'Content-Type': 'application/json',
            'X-Session-Id': session_id
        },
        stream=True,
        timeout=120
    )
    
    if response.status_code != 200:
        print_error(f"HTTP {response.status_code}")
        print(response.text)
        sys.exit(1)
    
    # Parse streaming response
    response_data = None
    for line in response.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            if line_str.startswith('data: '):
                response_data = json.loads(line_str[6:])
    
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

if 'query' in response_data:
    print(f"\n{Colors.BOLD}Generated SQL:{Colors.ENDC}")
    sql = response_data['query']
    print(sql if len(sql) < 500 else sql[:500] + "...")

print(f"\n{Colors.BOLD}Full JSON:{Colors.ENDC}")
print(json.dumps(response_data, indent=2))

print(f"\n{Colors.OKGREEN}✓ Test Complete!{Colors.ENDC}\n")
