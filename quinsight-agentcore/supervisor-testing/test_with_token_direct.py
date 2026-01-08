#!/usr/bin/env python3
"""
Direct test of Supervisor Agent with provided token and endpoint
"""

import requests
import json
import sys
import time
import uuid
import base64

# Color codes
class Colors:
    OKGREEN = '\033[92m'
    FAIL = '\033[91m'
    OKCYAN = '\033[96m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def extract_user_id_from_token(token):
    """Extract user ID (oid) from JWT token"""
    try:
        parts = token.split('.')
        if len(parts) < 2:
            return None
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + '==').decode('utf-8'))
        return payload.get('oid')
    except Exception:
        return None

def test_endpoint(url, token, test_name, payload, expected_keys=None, verbose=False):
    """Test a single endpoint request"""
    print(f"\n{Colors.BOLD}Testing: {test_name}{Colors.ENDC}")
    
    try:
        # AWS Bedrock AgentCore requires session ID to be at least 33 characters
        session_id = f"test-session-{uuid.uuid4().hex}"
        trace_id = uuid.uuid4().hex
        
        # Extract user ID from JWT token
        user_id = extract_user_id_from_token(token)
        if not user_id:
            user_id = 'test-user-id'  # Fallback
        if verbose:
            print_info(f"Using user ID from token: {user_id}")
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {token}',
            'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': user_id,
            'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
            'X-Amzn-Trace-Id': trace_id,
            'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id
        }
        
        print_info(f"Sending request to: {url}")
        print_info(f"Payload: {json.dumps(payload, indent=2)}")
        
        start_time = time.time()
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            stream=True,
            timeout=300
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code != 200:
            print_error(f"Request failed with status {response.status_code}")
            print_error(f"Response: {response.text[:500]}")
            return False
        
        # Parse streaming response - collect all events
        events = []
        final_response = None
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        data = json.loads(line_str[6:])
                        events.append(data)
                        if data.get("type") == "final_response":
                            final_response = data
                    except json.JSONDecodeError:
                        continue
        
        # If no final_response found, use the last event
        if not final_response and events:
            final_response = events[-1]
        
        if not final_response:
            print_error("No final response received")
            print_error(f"Events received: {len(events)}")
            return False
        
        print_success(f"Response received in {elapsed:.2f}s")
        print_success(f"Total events: {len(events)}")
        
        # Check for expected keys
        if expected_keys:
            missing = [key for key in expected_keys if key not in final_response]
            if missing:
                print_error(f"Missing keys in response: {missing}")
                return False
            print_success(f"Response contains all expected keys: {expected_keys}")
        
        # Print response summary
        print_info("Response Summary:")
        print(f"  Type: {final_response.get('type')}")
        query = final_response.get('query')
        if query is not None:
            query_len = len(str(query))
            print(f"  Query: {query_len} chars")
            if verbose:
                print(f"  Query preview: {str(query)[:100]}...")
        if 'data' in final_response:
            data = final_response.get('data', [])
            if data:
                row_count = len(data)
                print(f"  Data: {row_count} rows")
        if 'error' in final_response:
            print_error(f"  Error: {final_response.get('error')}")
        if 'visualization' in final_response:
            print_success(f"  Visualization: present")
        
        # Print full response if verbose
        if verbose:
            print_info("Full Response:")
            print(json.dumps(final_response, indent=2))
        
        # Print pipeline progress
        progress_events = [e for e in events if e.get("type") == "pipeline_progress"]
        if progress_events:
            print_info("Pipeline Progress:")
            for event in progress_events:
                stage = event.get("stage", "unknown")
                status = event.get("status", "unknown")
                print(f"  {stage}: {status}")
        
        return True
        
    except Exception as e:
        print_error(f"Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 3:
        print("Usage: python test_with_token_direct.py <endpoint_url> <token>")
        print("\nExample:")
        print("  python test_with_token_direct.py 'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/...' 'eyJ...'")
        sys.exit(1)
    
    endpoint_url = sys.argv[1]
    token = sys.argv[2]
    
    print("="*80)
    print("SUPERVISOR AGENT DIRECT TEST")
    print("="*80)
    print_info(f"Endpoint: {endpoint_url}")
    print()
    
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    results = []
    
    # Test 1: FAQ Path
    print("\n" + "="*80)
    faq_payload = {
        "question_id": "faq_001",
        "question": None
    }
    results.append(("FAQ Path", test_endpoint(endpoint_url, token, "FAQ Path (question_id)", 
                                               faq_payload, ["type", "query", "data"], verbose)))
    
    # Test 2: Non-FAQ Path
    print("\n" + "="*80)
    non_faq_payload = {
        "question": "Show me top 5 vendors by revenue",
        "question_id": None
    }
    results.append(("Non-FAQ Path", test_endpoint(endpoint_url, token, "Non-FAQ Path (question)", 
                                                   non_faq_payload, ["type"], verbose)))
    
    # Test 3: Invalid Request
    print("\n" + "="*80)
    invalid_payload = {}
    results.append(("Invalid Request", test_endpoint(endpoint_url, token, "Invalid Request (no params)", 
                                                      invalid_payload, ["type", "error"], verbose)))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        color = Colors.OKGREEN if result else Colors.FAIL
        print(f"{color}{status}{Colors.ENDC}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    sys.exit(0 if passed == total else 1)

if __name__ == "__main__":
    main()

