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
from pathlib import Path

# Default values (can be overridden via command line)
DEFAULT_API_ENDPOINT = "https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod"
DEFAULT_TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiIsIng1dCI6InJ0c0ZULWItN0x1WTdEVlllU05LY0lKN1ZuYyIsImtpZCI6InJ0c0ZULWItN0x1WTdEVlllU05LY0lKN1ZuYyJ9.eyJhdWQiOiJhcGk6Ly9lYzc0NjU1ZC0xOTcxLTQ1MmQtOTcyZi01MWMyN2E5YzFkMGMiLCJpc3MiOiJodHRwczovL3N0cy53aW5kb3dzLm5ldC8zMTM4NmFlNC1lNWM1LTQ5NTYtODBiOS0zODY4NTk3NzIxYjMvIiwiaWF0IjoxNzY0OTgwMTk1LCJuYmYiOjE3NjQ5ODAxOTUsImV4cCI6MTc2NDk4NTU3NSwiYWNyIjoiMSIsImFpbyI6IkFVUUF1LzhhQUFBQVpBeEVOa2JHNUZ3QkxSZzBCUEFyMGNQYTA2TG5VcmpNaXZ6cWpRMzAxaW8wZjhPR0JkY1JRYWlYd0ZQLzJpUW9wZm1hdkRENkp4SUR4WVZHNVp5d3dRPT0iLCJhbXIiOlsicHdkIl0sImFwcGlkIjoiZWM3NDY1NWQtMTk3MS00NTJkLTk3MmYtNTFjMjdhOWMxZDBjIiwiYXBwaWRhY3IiOiIwIiwiZmFtaWx5X25hbWUiOiJQZXJsYSIsImdpdmVuX25hbWUiOiJWZW5rYXRhIFNyaSBIYXJzaGEiLCJncm91cHMiOlsiNTIzZWI5NWQtOWQwYi00NTgwLTg1ZWItYTU3ZTZmMjBhMTljIiwiNTQ4OTQyNzYtYjY3ZC00N2Q3LWIwNGQtZmQwODQ3YzFiMTViIiwiNTAwODczODItOWJlZS00MWQ5LThkYzYtZGYyZDY3ZGQzYWRlIiwiYWFmMWZiOTEtMmVjNy00ODZhLWIxYzktN2Q4Nzg0MGM5MDhiIiwiZDg4MzRhYjAtNjc2NC00MDE2LTk3ZDEtZTZkYzc1YzdlZjI1IiwiZjI2YTJjMTktNDk0OC00MTZjLWJkMjQtOTg3MWVhOWI0YzI2IiwiMDAyZTdjZjgtYTZhNS00NzMyLWEwOTEtZjQ1NDM2YzBmMjBmIiwiNWUzMGMzZDEtOWJiMy00OTFlLWI3YmEtYTFhN2JhMDZkM2IwIiwiMGJkYTVmNDItNzkzNC00NzBkLTk5NTItZjc3MTU5NjJiOWE0IiwiMjUwYzYzZmYtMDQ2NC00OTFlLWFiY2MtYjlmZmIxNDhlZDVkIiwiYjZiYTE5ZmQtZDEyOC00NjUzLTkxZjMtOTJjMjhmNTkwNzZjIiwiMjU1MTJkZGUtNmFlOC00NTI0LTgxY2MtYTM1YWQ2ZGZlNGUyIiwiZjBiNTQyMjItYmE4ZC00MzRjLWJmOGMtOGNkYzVjYTYwNTg2Il0sImlwYWRkciI6IjUwLjU0LjI0My4yNTAiLCJuYW1lIjoiVmVua2F0YSBTcmkgSGFyc2hhIFBlcmxhIiwib2lkIjoiN2NmOGJhMjUtNDg3OC00M2Q4LTljOGMtOThiZWRjODJkZjJjIiwicHdkX2V4cCI6Ijc3NTEzIiwicHdkX3VybCI6Imh0dHBzOi8vZ28ubWljcm9zb2Z0LmNvbS9md2xpbmsvP2xpbmtpZD0yMjI0MTk4IiwicmgiOiIxLkFUY0E1R280TWNYbFZrbUF1VGhvV1hjaHMxMWxkT3h4R1MxRmx5OVJ3bnFjSFF6MUFMazNBQS4iLCJyb2xlcyI6WyJSRUFELldSSVRFIl0sInNjcCI6IlF1aW5zdHJlZXQuUmVhZCIsInNpZCI6IjAwYjgwZDQ5LTcwNjctZDI5YS01MjVkLTYwM2QyNTQzYTgyOCIsInN1YiI6Imk4TlFjRUtkdGt2QjN4SHYtaGpQc2poVXhzMV95MjVQYnFYZ21HNmRHVmciLCJ0aWQiOiIzMTM4NmFlNC1lNWM1LTQ5NTYtODBiOS0zODY4NTk3NzIxYjMiLCJ1bmlxdWVfbmFtZSI6ImhhcnNoYS5wZXJsYUBwZW9wbGV0ZWNoLmNvbSIsInVwbiI6ImhhcnNoYS5wZXJsYUBwZW9wbGV0ZWNoLmNvbSIsInV0aSI6InlHd2s1V1QwSVVxY3pRTzAzUmd6QUEiLCJ2ZXIiOiIxLjAiLCJ3aWRzIjpbIjliODk1ZDkyLTJjZDMtNDRjNy05ZDAyLWE2YWMyZDVlYTVjMyIsImI3OWZiZjRkLTNlZjktNDY4OS04MTQzLTc2YjE5NGU4NTUwOSJdLCJ4bXNfZnRkIjoidmUtNDlJUWdZY3hXc2RJcWRUc0UzaGJxc1NoTm9vYmU5dEVmRlJXaEtMb0JkWE4zWlhOME15MWtjMjF6In0.g1VGyXEu-5sZqEWfS6ztioW-HmCDlNrGM1jeIb-RkoolxZ1c_fVT2fpQ-aRrBFMqxLElDio-mg6-8mu5551U3jj0UkM0Ek1RmUrRts1HdPlqm6xnscgAqEVBAimDarxvIHLGmZRXAUQyI5WUbXC9MNR-oq2zOLQbor9-5Ls-dTa3qWsRqIXTDdgxlI3JRbKGL5WXRRLFzDUW7tW6zENGjqwppaHfVw8FQcZubq_iKtFv_ws1zzZ3SBBVz-espXLib3VKLE28FKDjPAd7fbOIybtit8d8sFkkGw55k2P8nst_O-MPr8tzow4CvHwgE79L16PtvOgF4cxTGBsQY1YR_A"
DEFAULT_ACTIVE_ROLE = "Credit"


def test_with_token(api_endpoint, token, active_role):
    """Test API endpoint WITH authorization token"""
    url = f"{api_endpoint}/questions?activeRole={active_role}"
    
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

