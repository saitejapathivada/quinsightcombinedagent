#!/usr/bin/env python3
"""
Test FAQ Path via HTTP POST endpoint
Uses AWS SigV4 authentication
"""
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
from urllib.parse import quote

print("=" * 80)
print("Testing FAQ Path via HTTP POST")
print("=" * 80)

# Get AWS credentials
session = boto3.Session()
credentials = session.get_credentials()

# AWS SigV4 Auth
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    'us-west-2',
    'bedrock-agentcore',
    session_token=credentials.token
)

# Runtime ARN (URL encoded)
runtime_arn = 'arn:aws:bedrock-agentcore:us-west-2:651706758254:runtime/quinstreet_supervisor-Oj1amQ252F'
encoded_arn = quote(runtime_arn, safe='')

# Correct URL format from AWS sample repo
url = f'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

# Generate session ID (33+ chars)
session_id = f'test-session-{uuid.uuid4().hex}'

# Test FAQ request
payload = {
    'question_id': 'faq_006',
    'question': None
}

headers = {
    'Content-Type': 'application/json',
    'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
}

print(f"\nEndpoint: {url}")
print(f"Session ID: {session_id}")
print(f"Payload: {json.dumps(payload, indent=2)}")
print("\nSending request...\n")

try:
    response = requests.post(
        url,
        auth=auth,
        headers=headers,
        json=payload,
        timeout=30,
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
        
        # Parse and display JSON (double-encoded, need to parse twice)
        if full_response:
            try:
                parsed = json.loads(full_response)
                
                # Check if it's still a string (double-encoded)
                if isinstance(parsed, str):
                    parsed = json.loads(parsed)
                
                print("\n" + "=" * 80)
                print("Parsed Response:")
                print("=" * 80)
                
                if 'query' in parsed:
                    print(f"\nSQL Query:")
                    query = parsed['query']
                    print(f"{query[:200]}..." if len(query) > 200 else query)
                
                if 'data' in parsed:
                    print(f"\nData Rows: {len(parsed['data'])}")
                    if parsed['data']:
                        print(f"First row sample: {json.dumps(parsed['data'][0], indent=2)}")
                
                if 'error' in parsed:
                    print(f"\nError: {parsed['error']}")
                    
            except json.JSONDecodeError as e:
                print(f"\nCouldn't parse JSON: {e}")
                print(f"Raw response: {full_response[:200]}...")
    else:
        print(f"\nError Response:")
        print(response.text)
        
except Exception as e:
    print(f"\nError: {type(e).__name__}: {str(e)}")

print("\n" + "=" * 80)
print("Test Complete")
print("=" * 80)
