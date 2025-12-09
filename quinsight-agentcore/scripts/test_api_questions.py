#!/usr/bin/env python3
"""
Simple test script for API Gateway /questions endpoint with Azure AD authorization

Usage:
    python scripts/test_api_questions.py
    python scripts/test_api_questions.py <api-endpoint-url>
    python scripts/test_api_questions.py <api-endpoint-url> <access-token> <activeRole>
"""

import requests
import json
import sys
import urllib.parse
from pathlib import Path

# Default values (can be overridden via command line)
DEFAULT_API_ENDPOINT = "https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod"
DEFAULT_TOKEN = None  # Must be provided via command line
DEFAULT_ACTIVE_ROLE = "Personal Loans"  # Default role to test


def test_with_token(api_endpoint, token, active_role):
    """Test API endpoint WITH authorization token"""
    encoded_role = urllib.parse.quote(active_role)
    url = f"{api_endpoint}/questions?activeRole={encoded_role}"
    
    print("\n" + "=" * 80)
    print("TEST 1: Request WITH Authorization Token")
    print("=" * 80)
    print(f"URL: {url}")
    print(f"Active Role: {active_role}")
    
    try:
        response = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ SUCCESS - Request authorized and processed")
            try:
                data = response.json()
                print(f"\nResponse:")
                print(json.dumps(data, indent=2))
                
                if "queries" in data:
                    print(f"\n✓ Retrieved {len(data['queries'])} questions")
                if "activeRole" in data:
                    print(f"✓ Active Role: {data['activeRole']}")
                return True
            except json.JSONDecodeError:
                print(f"\nResponse (non-JSON): {response.text}")
                return False
        elif response.status_code == 401:
            print("✗ FAILED - UNAUTHORIZED")
            print("Token validation failed. Possible reasons:")
            print("  - Token expired")
            print("  - Invalid token signature")
            print("  - Token audience mismatch")
            print(f"\nResponse: {response.text}")
            return False
        elif response.status_code == 403:
            print("✗ FAILED - FORBIDDEN")
            print("Token valid but insufficient permissions")
            print(f"\nResponse: {response.text}")
            return False
        else:
            print(f"✗ FAILED - Unexpected status code")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ FAILED - Request error: {e}")
        return False


def test_without_token(api_endpoint, active_role):
    """Test API endpoint WITHOUT authorization token (should fail)"""
    url = f"{api_endpoint}/questions?activeRole={active_role}"
    
    print("\n" + "=" * 80)
    print("TEST 2: Request WITHOUT Authorization Token (should fail)")
    print("=" * 80)
    print(f"URL: {url}")
    
    try:
        response = requests.get(
            url,
            headers={
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 401 or response.status_code == 403:
            print("✓ EXPECTED - Request rejected (authorization required)")
            print(f"Response: {response.text}")
            return True
        elif response.status_code == 200:
            print("✗ UNEXPECTED - Request succeeded without token!")
            print("⚠️  WARNING: Your API is NOT protected!")
            print(f"\nResponse: {response.text}")
            return False
        else:
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ FAILED - Request error: {e}")
        return False


def main():
    # Parse command line arguments
    api_endpoint = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_API_ENDPOINT
    token = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_TOKEN
    active_role = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_ACTIVE_ROLE
    
    # Validate token is provided
    if not token:
        print("=" * 80)
        print("ERROR: Token is required")
        print("=" * 80)
        print("\nUsage:")
        print("  python scripts/test_api_questions.py <api-endpoint> <token> <activeRole>")
        print("\nExample:")
        print("  python scripts/test_api_questions.py https://api.example.com/prod <token> 'Personal Loans'")
        return 1
    
    # Remove trailing slash from endpoint
    api_endpoint = api_endpoint.rstrip('/')
    
    print("=" * 80)
    print("API GATEWAY AUTHORIZATION TEST")
    print("=" * 80)
    print(f"\nAPI Endpoint: {api_endpoint}")
    print(f"Active Role: {active_role}")
    print(f"Token: {'*' * 20}...{token[-20:] if len(token) > 20 else token}")
    
    # Run tests
    test1_passed = test_with_token(api_endpoint, token, active_role)
    test2_passed = test_without_token(api_endpoint, active_role)
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Test 1 (WITH token):   {'✓ PASSED' if test1_passed else '✗ FAILED'}")
    print(f"Test 2 (WITHOUT token): {'✓ PASSED' if test2_passed else '✗ FAILED'}")
    
    if test1_passed and test2_passed:
        print("\n✓ ALL TESTS PASSED - Authorization is working correctly!")
        return 0
    else:
        print("\n✗ SOME TESTS FAILED - Check the errors above")
        return 1


if __name__ == "__main__":
    sys.exit(main())

