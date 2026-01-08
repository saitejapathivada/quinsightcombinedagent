#!/usr/bin/env python3
"""
Quick test runner with provided token
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_supervisor_routing import SupervisorAgentTestSuite

# Get token from command line or environment
if len(sys.argv) > 1:
    token = sys.argv[1]
else:
    token = os.environ.get('AUTH_TOKEN', '')

if not token:
    print("Error: No token provided")
    print("Usage: python run_test_with_token.py <token> [--test test_name] [--verbose]")
    sys.exit(1)

# Parse additional arguments
test_type = "all"
verbose = False

for i, arg in enumerate(sys.argv[2:], 2):
    if arg == "--test" and i + 1 < len(sys.argv):
        test_type = sys.argv[i + 1]
    elif arg in ["--verbose", "-v"]:
        verbose = True

print("="*80)
print("SUPERVISOR AGENT TEST SUITE")
print("Testing deployed: quinstreet_supervisor_v2")
print("="*80)
print()

# Create test suite
suite = SupervisorAgentTestSuite(verbose=verbose)

# Manually set the token instead of using device code flow
suite.auth_token = token
suite.auth_headers = {"Authorization": f"Bearer {token}"}

# Setup (get endpoint, but skip auth)
print("Step 1: Locating Supervisor Agent endpoint...")
try:
    import boto3
    from urllib.parse import quote
    
    cf_client = boto3.client('cloudformation', region_name=suite.region)
    
    # Try V2 stack first
    try:
        response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntimeV2')
        stack_name = 'QuinstreetAgentCoreRuntimeV2'
        print("✓ Found V2 stack")
    except Exception:
        try:
            response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
            stack_name = 'QuinstreetAgentCoreRuntime'
            print("✓ Found V1 stack")
        except Exception as e:
            print(f"✗ Failed to find runtime stack: {e}")
            sys.exit(1)
    
    outputs = response['Stacks'][0]['Outputs']
    runtime_arn = None
    
    for key in ['AgentCoreRuntimeArn', 'SupervisorAgentRuntimeArn']:
        matching = [o['OutputValue'] for o in outputs if o['OutputKey'] == key]
        if matching:
            runtime_arn = matching[0]
            break
    
    if not runtime_arn:
        print("✗ Could not find runtime ARN in stack outputs")
        sys.exit(1)
    
    encoded_arn = quote(runtime_arn, safe='')
    suite.supervisor_url = f'https://bedrock-agentcore.{suite.region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
    
    print(f"✓ Supervisor endpoint: {suite.supervisor_url}")
    print(f"✓ Using provided authentication token")
    print()
    
except Exception as e:
    print(f"✗ Setup failed: {e}")
    sys.exit(1)

# Import TestStatus
from test_supervisor_routing import TestStatus

# Run tests based on test_type
if test_type == "all":
    suite.test_supervisor_endpoint_accessible()
    suite.test_auth_required()
    suite.test_faq_path_routing()
    suite.test_non_faq_path_routing()
    suite.test_invalid_request_handling()
    suite.test_streaming_response()
    suite.test_role_based_routing()
elif test_type == "faq":
    suite.test_faq_path_routing()
elif test_type == "non-faq":
    suite.test_non_faq_path_routing()
elif test_type == "auth":
    suite.test_auth_required()
elif test_type == "streaming":
    suite.test_streaming_response()

# Print summary
suite.print_summary()

# Exit with appropriate code
failed_or_errors = any(r.status in [TestStatus.FAIL, TestStatus.ERROR] 
                      for r in suite.test_results)
sys.exit(1 if failed_or_errors else 0)

