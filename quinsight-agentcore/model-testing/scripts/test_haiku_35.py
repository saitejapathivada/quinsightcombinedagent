#!/usr/bin/env python3
"""
Quick test script for Claude Haiku 3.5 model
Tests if the model is accessible and working with a dummy prompt.
"""

import boto3
import json
import time
import sys
from botocore.exceptions import ClientError

# Haiku 3.5 model ID
MODEL_ID = "anthropic.claude-3-5-haiku-20241022-v1:0"

# Dummy test prompt
TEST_PROMPT = "Hello! This is a test. Please respond with a brief greeting and confirm you are working correctly. Just say 'Haiku 3.5 is working!' if you can read this."


def test_haiku_35(region: str = "us-west-2"):
    """Test Haiku 3.5 model invocation."""
    print("="*80)
    print("TESTING CLAUDE HAIKU 3.5 MODEL")
    print("="*80)
    print(f"Model ID: {MODEL_ID}")
    print(f"Region: {region}")
    print(f"Test Prompt: {TEST_PROMPT}")
    print()
    
    try:
        # Initialize Bedrock Runtime client
        print("Initializing Bedrock Runtime client...")
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        print("✓ Client initialized")
        print()
        
        # Create payload for Anthropic model
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 200,
            "messages": [
                {
                    "role": "user",
                    "content": TEST_PROMPT
                }
            ]
        }
        
        print("Invoking model...")
        start_time = time.time()
        
        # Invoke the model
        response = bedrock_runtime.invoke_model(
            modelId=MODEL_ID,
            body=json.dumps(payload),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        elapsed_time = time.time() - start_time
        
        # Extract text from response
        if 'content' in response_body and len(response_body['content']) > 0:
            text = response_body['content'][0].get('text', '')
            usage = response_body.get('usage', {})
            
            print("="*80)
            print("✓ SUCCESS - Model responded!")
            print("="*80)
            print(f"Response time: {elapsed_time:.2f} seconds")
            print()
            print("MODEL RESPONSE:")
            print("-" * 80)
            print(text)
            print("-" * 80)
            print()
            
            if usage:
                print("TOKEN USAGE:")
                print(f"  Input tokens: {usage.get('input_tokens', 'N/A')}")
                print(f"  Output tokens: {usage.get('output_tokens', 'N/A')}")
                print()
            
            print("="*80)
            print("✓ TEST PASSED - Haiku 3.5 is working correctly!")
            print("="*80)
            return True
            
        else:
            print("="*80)
            print("✗ FAILED - No content in response")
            print("="*80)
            print(f"Response body: {json.dumps(response_body, indent=2)}")
            return False
            
    except ClientError as e:
        elapsed_time = time.time() - start_time if 'start_time' in locals() else 0
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        
        print("="*80)
        print("✗ FAILED - AWS Client Error")
        print("="*80)
        print(f"Error Code: {error_code}")
        print(f"Error Message: {error_message}")
        print(f"Time elapsed: {elapsed_time:.2f} seconds")
        print()
        
        if 'AccessDenied' in error_code or 'not authorized' in error_message.lower():
            print("This looks like a permissions issue.")
            print(f"Make sure your IAM role has permission to invoke: {MODEL_ID}")
        elif 'ValidationException' in error_code:
            print("This looks like a model availability issue.")
            print("Possible causes:")
            print("  - Model not available in this region")
            print("  - Model requires AWS Marketplace subscription")
            print("  - Model ID is incorrect")
        
        return False
        
    except Exception as e:
        elapsed_time = time.time() - start_time if 'start_time' in locals() else 0
        print("="*80)
        print("✗ FAILED - Unexpected Error")
        print("="*80)
        print(f"Error: {str(e)}")
        print(f"Type: {type(e).__name__}")
        print(f"Time elapsed: {elapsed_time:.2f} seconds")
        return False


if __name__ == "__main__":
    region = sys.argv[1] if len(sys.argv) > 1 else "us-west-2"
    success = test_haiku_35(region)
    sys.exit(0 if success else 1)


