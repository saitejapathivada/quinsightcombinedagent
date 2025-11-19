#!/usr/bin/env python3
"""
Test Conversational (Non-FAQ) Path via HTTP POST endpoint
Uses AWS SigV4 authentication

Usage:
    python scripts/test_conversational_http.py "What can you help me with?"
    python scripts/test_conversational_http.py  # Uses default question
"""
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
from urllib.parse import quote

print("=" * 80)
print("Testing Conversational Path via HTTP POST")
print("=" * 80)

# Get AWS credentials
session = boto3.Session()
credentials = session.get_credentials()

if not credentials:
    print("ERROR: No AWS credentials found. Please configure AWS credentials.")
    sys.exit(1)

# AWS SigV4 Auth
region = 'us-west-2'
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    region,
    'bedrock-agentcore',
    session_token=credentials.token
)

# Get Runtime ARN from CloudFormation outputs
try:
    cf_client = boto3.client('cloudformation', region_name=region)
    stack_name = 'QuinstreetAgentCoreRuntime'
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = None
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArn':
            runtime_arn = output['OutputValue']
            break
    
    if not runtime_arn:
        print("ERROR: Supervisor Agent Runtime ARN not found in stack outputs.")
        print("Please ensure the stack is deployed and contains AgentCoreRuntimeArn output.")
        sys.exit(1)
        
    print(f"[INFO] Found Supervisor Agent Runtime ARN: {runtime_arn}")
        
except Exception as e:
    print(f"ERROR: Failed to get Supervisor Agent Runtime ARN: {e}")
    print("Please ensure the QuinstreetAgentCoreRuntime stack is deployed.")
    sys.exit(1)

# URL encode the ARN
encoded_arn = quote(runtime_arn, safe='')

# Correct URL format from AWS sample repo
url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

# Get question from command line or use multiple default questions
if len(sys.argv) > 1:
    # Join all arguments in case question has spaces
    questions = [' '.join(sys.argv[1:])]
else:
    # No argument provided - test multiple default questions
    questions = [
        "Hi, what can you help me with?",
        "Can you show me sales data for last quarter?",
        "What analytics capabilities do you have?",
        "How do I query revenue data?",
    ]
    print(f"[INFO] No question provided, testing {len(questions)} default questions")

# Test all questions
total_questions = len(questions)
print(f"\n{'='*80}")
print(f"Testing {total_questions} question(s)")
print('='*80)

for idx, question in enumerate(questions, 1):
    print(f"\n{'='*80}")
    print(f"Test {idx}/{total_questions}")
    print('='*80)
    
    # Generate unique session ID for each request
    session_id = f'test-session-{uuid.uuid4().hex}'
    
    payload = {
        'question_id': None,
        'question': question
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
    }
    
    print(f"\nEndpoint: {url}")
    print(f"Session ID: {session_id}")
    print(f"Question: {question}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\nSending request...\n")
    
    try:
        response = requests.post(
            url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=60,
            stream=True
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("\n" + "-" * 80)
            print("Response (SSE format):")
            print("-" * 80)
            
            # Read streaming response
            full_response = ""
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    print(line_str)
                    
                    # Extract data from SSE format
                    if line_str.startswith('data: '):
                        full_response = line_str[6:]
            
            print("-" * 80)
            
            # Parse and display response (double-encoded, need to parse twice)
            if full_response:
                try:
                    parsed = json.loads(full_response)
                    
                    # Check if it's still a string (double-encoded)
                    if isinstance(parsed, str):
                        parsed = json.loads(parsed)
                    
                    print("\n" + "=" * 80)
                    print("Parsed Response:")
                    print("=" * 80)
                    
                    if 'message' in parsed:
                        print("\n[INFO] Agent Response:")
                        print(f"\n{parsed['message']}\n")
                    
                    if 'error' in parsed:
                        print(f"\n[ERROR] {parsed['error']}")
                        if total_questions == 1:
                            sys.exit(1)
                        else:
                            print(f"[WARNING] Continuing with next question...")
                            continue
                    
                    # Print full JSON response (only for single question to avoid clutter)
                    if total_questions == 1:
                        print("\n" + "=" * 80)
                        print("Full JSON Response:")
                        print("=" * 80)
                        print(json.dumps(parsed, indent=2))
                        print("=" * 80)
                    
                    print(f"\n[SUCCESS] Question completed successfully")
                    
                except json.JSONDecodeError as e:
                    print(f"\n[ERROR] Could not parse JSON: {e}")
                    print(f"Raw response (first 500 chars): {full_response[:500]}...")
                    if total_questions == 1:
                        sys.exit(1)
                    else:
                        print(f"[WARNING] Continuing with next question...")
                        continue
        else:
            print(f"\n[ERROR] HTTP {response.status_code} returned:")
            print(response.text)
            if total_questions == 1:
                sys.exit(1)
            else:
                print(f"[WARNING] Continuing with next question...")
                continue
        
    except requests.exceptions.Timeout:
        print(f"\n[ERROR] Request timed out after 60 seconds.")
        if total_questions == 1:
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next question...")
            continue
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {str(e)}")
        if total_questions == 1:
            import traceback
            traceback.print_exc()
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next question...")
            continue

print("\n" + "=" * 80)
print(f"[INFO] All Tests Complete - Tested {total_questions} question(s)")
print("=" * 80)
